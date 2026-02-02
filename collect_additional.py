#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""추가 게임 리뷰 수집 - filter=all로 최대한 확보"""

import sys
import io
try:
    sys.stdout.reconfigure(encoding='utf-8')
except (AttributeError, io.UnsupportedOperation):
    pass

import requests
import time
import pandas as pd
from datetime import datetime

GAMES = {
    'The Finals': 2073850,
    'Warhammer 40k Darktide': 1361210,
    'Palworld': 1623730,
    'Deep Rock Galactic': 548430,
}

START_TS = int(datetime(2025, 8, 1).timestamp())
END_TS = int(datetime(2026, 2, 1).timestamp())


def collect_game(name, appid, max_pages=80):
    """filter=all로 최대한 많이 가져와서 날짜 필터링"""
    all_reviews = []
    cursor = '*'
    seen_ids = set()

    for page in range(max_pages):
        params = {
            'json': 1,
            'filter': 'all',  # helpfulness 순
            'language': 'english',
            'num_per_page': 100,
            'purchase_type': 'all',
            'cursor': cursor,
            'day_range': 185,  # ~6개월
        }

        try:
            r = requests.get(f'https://store.steampowered.com/appreviews/{appid}',
                             params=params, timeout=15)
            data = r.json()
        except Exception as e:
            print(f'    Error page {page}: {e}')
            break

        reviews = data.get('reviews', [])
        if not reviews:
            break

        new_count = 0
        for rv in reviews:
            rid = rv.get('recommendationid', '')
            if rid in seen_ids:
                continue
            seen_ids.add(rid)

            ts = rv.get('timestamp_created', 0)
            if START_TS <= ts < END_TS:
                playtime = rv.get('author', {}).get('playtime_forever', 0) / 60
                all_reviews.append({
                    'game': name,
                    'app_id': appid,
                    'review': rv.get('review', ''),
                    'voted_up': rv.get('voted_up', True),
                    'timestamp': ts,
                    'date': datetime.fromtimestamp(ts).strftime('%Y-%m-%d'),
                    'playtime_hours': round(playtime, 1),
                    'playtime_at_review': round(rv.get('author', {}).get('playtime_at_review', 0) / 60, 1),
                    'votes_up': rv.get('votes_up', 0),
                    'votes_funny': rv.get('votes_funny', 0),
                    'weighted_vote_score': rv.get('weighted_vote_score', 0),
                    'steam_purchase': rv.get('steam_purchase', True),
                    'received_for_free': rv.get('received_for_free', False),
                    'month': datetime.fromtimestamp(ts).strftime('%Y-%m'),
                })
                new_count += 1

        new_cursor = data.get('cursor', '')
        if new_cursor == cursor or not new_cursor:
            break
        cursor = new_cursor

        if page % 10 == 0:
            print(f'    page {page}: {len(all_reviews)} total ({new_count} new this batch)')

        time.sleep(0.3)

    return all_reviews


def main():
    print("=" * 60)
    print("  ADDITIONAL GAME COLLECTION (filter=all)")
    print("=" * 60)

    all_data = []

    for name, appid in GAMES.items():
        print(f'\n  Collecting: {name} ({appid})')
        reviews = collect_game(name, appid)
        all_data.extend(reviews)
        print(f'  -> Total: {len(reviews)}')

    df = pd.DataFrame(all_data)
    output = 'data/additional_reviews.csv'
    df.to_csv(output, index=False, encoding='utf-8-sig')
    print(f'\n  Saved: {output} ({len(df):,} reviews)')

    for game in df['game'].unique():
        dg = df[df['game'] == game]
        months = sorted(dg['month'].unique())
        pos = dg['voted_up'].mean() * 100
        print(f'  {game:<30} {len(dg):>5} reviews | {len(months)} months | {months[0]}~{months[-1]} | {pos:.1f}%')


if __name__ == '__main__':
    main()
