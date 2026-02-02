#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
대규모 시계열 리뷰 데이터 수집

목표: 27개 게임 × 6개월 × 500개/월 = 81,000 리뷰
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests
import time
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd

from config_games import GAMES, COLLECTION_CONFIG

# =============================================================================
# 설정
# =============================================================================
DATA_DIR = Path("data")
RAW_DIR = DATA_DIR / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# =============================================================================
# 수집 함수
# =============================================================================
def get_month_range(months_ago):
    """
    N개월 전의 시작/끝 timestamp 반환
    """
    today = datetime.now()

    # N개월 전 첫날
    target_month = today.month - months_ago
    target_year = today.year

    while target_month <= 0:
        target_month += 12
        target_year -= 1

    start_date = datetime(target_year, target_month, 1)

    # 다음 달 첫날 - 1초 = 해당 월 마지막
    if target_month == 12:
        end_date = datetime(target_year + 1, 1, 1) - timedelta(seconds=1)
    else:
        end_date = datetime(target_year, target_month + 1, 1) - timedelta(seconds=1)

    return {
        'start': int(start_date.timestamp()),
        'end': int(end_date.timestamp()),
        'label': f"{target_year}-{target_month:02d}"
    }


def collect_reviews_for_period(app_id, game_name, start_ts, end_ts, target_count=500):
    """
    특정 기간의 리뷰 수집
    """
    base_url = "https://store.steampowered.com/appreviews/"
    reviews = []
    cursor = "*"
    attempts = 0
    max_attempts = 50

    while len(reviews) < target_count and attempts < max_attempts:
        params = {
            'json': 1,
            'filter': 'recent',
            'language': COLLECTION_CONFIG['language'],
            'cursor': cursor,
            'review_type': 'all',
            'purchase_type': 'all',
            'num_per_page': 100,
            'filter_offtopic_activity': 0  # 모든 리뷰 포함
        }

        try:
            response = requests.get(
                f"{base_url}{app_id}",
                params=params,
                timeout=15
            )
            data = response.json()

            if not data.get('success') or not data.get('reviews'):
                break

            for r in data['reviews']:
                ts = r.get('timestamp_created', 0)

                # 기간 필터링
                if start_ts <= ts <= end_ts:
                    author = r.get('author', {})
                    playtime_hours = author.get('playtime_forever', 0) / 60

                    # 최소 플레이시간 필터
                    if playtime_hours >= COLLECTION_CONFIG['min_playtime_hours']:
                        reviews.append({
                            'game': game_name,
                            'app_id': app_id,
                            'review': str(r.get('review', '')),
                            'voted_up': r.get('voted_up', False),
                            'timestamp': ts,
                            'date': datetime.fromtimestamp(ts).strftime('%Y-%m-%d'),
                            'playtime_hours': playtime_hours,
                            'playtime_at_review': author.get('playtime_at_review', 0) / 60,
                            'votes_up': r.get('votes_up', 0),
                            'votes_funny': r.get('votes_funny', 0),
                            'weighted_vote_score': r.get('weighted_vote_score', 0),
                            'steam_purchase': r.get('steam_purchase', False),
                            'received_for_free': r.get('received_for_free', False),
                        })

                # 기간 지남 (너무 오래된 리뷰)
                elif ts < start_ts:
                    # 이미 원하는 기간 지남, 중단
                    return reviews

            cursor = data.get('cursor')
            attempts += 1

            # Rate limiting
            time.sleep(1.5)

        except Exception as e:
            print(f"      Error: {e}")
            attempts += 1
            time.sleep(3)

    return reviews


def collect_game_timeseries(game_name, game_info, months=6):
    """
    한 게임의 시계열 데이터 수집 (월별)
    """
    app_id = game_info['app_id']
    all_reviews = []

    print(f"\n{'='*60}")
    print(f"  {game_name}")
    print(f"  App ID: {app_id} | Genre: {game_info['genre']}")
    print(f"{'='*60}")

    for m in range(months):
        period = get_month_range(m)
        print(f"  [{period['label']}] 수집 중...", end=" ")

        reviews = collect_reviews_for_period(
            app_id=app_id,
            game_name=game_name,
            start_ts=period['start'],
            end_ts=period['end'],
            target_count=COLLECTION_CONFIG['reviews_per_month']
        )

        # 월 정보 추가
        for r in reviews:
            r['month'] = period['label']

        all_reviews.extend(reviews)
        print(f"{len(reviews)}개")

        time.sleep(2)

    return all_reviews


# =============================================================================
# 메인 실행
# =============================================================================
def main():
    print("="*70)
    print("  MASSIVE REVIEW DATA COLLECTION")
    print(f"  Target: {len(GAMES)} games × {COLLECTION_CONFIG['months_to_collect']} months")
    print(f"  Expected: ~{len(GAMES) * COLLECTION_CONFIG['reviews_per_month'] * COLLECTION_CONFIG['months_to_collect']:,} reviews")
    print("="*70)

    all_data = []
    game_stats = []

    for idx, (game_name, game_info) in enumerate(GAMES.items(), 1):
        print(f"\n[{idx}/{len(GAMES)}] ", end="")

        try:
            reviews = collect_game_timeseries(
                game_name=game_name,
                game_info=game_info,
                months=COLLECTION_CONFIG['months_to_collect']
            )

            # 게임별 통계
            stats = {
                'game': game_name,
                'genre': game_info['genre'],
                'status': game_info['status'],
                'total_reviews': len(reviews),
                'positive_rate': sum(1 for r in reviews if r['voted_up']) / len(reviews) * 100 if reviews else 0,
                'avg_playtime': sum(r['playtime_hours'] for r in reviews) / len(reviews) if reviews else 0
            }
            game_stats.append(stats)

            print(f"  → Total: {len(reviews)} reviews | Positive: {stats['positive_rate']:.1f}%")

            all_data.extend(reviews)

            # 중간 저장 (게임별)
            game_file = RAW_DIR / f"{game_name.replace(' ', '_').replace(':', '')}.json"
            with open(game_file, 'w', encoding='utf-8') as f:
                json.dump(reviews, f, ensure_ascii=False, indent=2)

        except Exception as e:
            print(f"  → FAILED: {e}")
            continue

        # 게임 간 대기
        time.sleep(5)

    # ==========================================================================
    # 최종 저장
    # ==========================================================================
    print("\n" + "="*70)
    print("  SAVING DATA")
    print("="*70)

    # 전체 데이터 CSV
    df = pd.DataFrame(all_data)
    csv_path = DATA_DIR / "all_reviews_timeseries.csv"
    df.to_csv(csv_path, index=False, encoding='utf-8-sig')
    print(f"  → {csv_path}: {len(df):,} reviews")

    # 게임별 통계
    df_stats = pd.DataFrame(game_stats)
    stats_path = DATA_DIR / "game_stats.csv"
    df_stats.to_csv(stats_path, index=False, encoding='utf-8-sig')
    print(f"  → {stats_path}: {len(df_stats)} games")

    # ==========================================================================
    # 요약
    # ==========================================================================
    print("\n" + "="*70)
    print("  COLLECTION SUMMARY")
    print("="*70)
    print(f"\n  Total Reviews: {len(all_data):,}")
    print(f"  Total Games: {len(game_stats)}")
    print(f"\n  By Genre:")

    genre_counts = {}
    for s in game_stats:
        genre = s['genre'].split('_')[0]
        genre_counts[genre] = genre_counts.get(genre, 0) + s['total_reviews']

    for genre, count in sorted(genre_counts.items(), key=lambda x: -x[1]):
        print(f"    {genre}: {count:,}")

    print("\n  By Month:")
    month_counts = df['month'].value_counts().sort_index()
    for month, count in month_counts.items():
        print(f"    {month}: {count:,}")

    print("\n" + "="*70)
    print("  DONE!")
    print("="*70)


if __name__ == "__main__":
    main()
