#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
전체 파이프라인 실행

1. 데이터 수집 (collect_massive.py)
2. 감성 분석 (sentiment_bert.py)
3. Health Score 계산 (health_score.py)
4. 클러스터 분석 (analyze_clusters.py)
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import subprocess
import argparse
from pathlib import Path

def run_step(name, command):
    """
    파이프라인 단계 실행
    """
    print(f"\n{'='*70}")
    print(f"  STEP: {name}")
    print(f"{'='*70}\n")

    result = subprocess.run(command, shell=True)

    if result.returncode != 0:
        print(f"\n❌ FAILED: {name}")
        return False

    print(f"\n✅ COMPLETED: {name}")
    return True


def main():
    parser = argparse.ArgumentParser(description="Game Health Monitor Pipeline")
    parser.add_argument("--skip-collect", action="store_true", help="데이터 수집 건너뛰기")
    parser.add_argument("--skip-sentiment", action="store_true", help="감성 분석 건너뛰기")
    args = parser.parse_args()

    print("""
    ╔══════════════════════════════════════════════════════════════════════╗
    ║                     GAME HEALTH MONITOR PIPELINE                     ║
    ╠══════════════════════════════════════════════════════════════════════╣
    ║  Step 1: Collect Reviews (27 games × 6 months)                       ║
    ║  Step 2: BERT Sentiment Analysis                                     ║
    ║  Step 3: Health Score Calculation                                    ║
    ║  Step 4: Cluster Analysis & Report                                   ║
    ╚══════════════════════════════════════════════════════════════════════╝
    """)

    # Step 1: 데이터 수집
    if not args.skip_collect:
        if not Path("data/all_reviews_timeseries.csv").exists():
            success = run_step(
                "Data Collection",
                "python collect_massive.py"
            )
            if not success:
                print("Pipeline stopped at data collection.")
                return
        else:
            print("✓ Data already exists. Skipping collection.")
    else:
        print("✓ Skipping data collection (--skip-collect)")

    # Step 2: 감성 분석
    if not args.skip_sentiment:
        if not Path("data/all_reviews_with_sentiment.csv").exists():
            success = run_step(
                "BERT Sentiment Analysis",
                "python sentiment_bert.py --input data/all_reviews_timeseries.csv --output data/all_reviews_with_sentiment.csv"
            )
            if not success:
                print("Pipeline stopped at sentiment analysis.")
                return
        else:
            print("✓ Sentiment data exists. Skipping analysis.")
    else:
        print("✓ Skipping sentiment analysis (--skip-sentiment)")

    # Step 3: Health Score
    success = run_step(
        "Health Score Calculation",
        "python health_score.py --input data/all_reviews_with_sentiment.csv"
    )
    if not success:
        print("Pipeline stopped at health score calculation.")
        return

    # Step 4: 클러스터 분석
    success = run_step(
        "Cluster Analysis",
        "python analyze_clusters.py --input data/all_reviews_with_sentiment.csv"
    )

    print(f"""
    ╔══════════════════════════════════════════════════════════════════════╗
    ║                          PIPELINE COMPLETE                           ║
    ╠══════════════════════════════════════════════════════════════════════╣
    ║  Output Files:                                                       ║
    ║    - data/all_reviews_timeseries.csv      (raw reviews)              ║
    ║    - data/all_reviews_with_sentiment.csv  (with sentiment)           ║
    ║    - data/health_scores_by_game.csv       (game rankings)            ║
    ║    - data/health_scores_timeseries.csv    (monthly trends)           ║
    ╚══════════════════════════════════════════════════════════════════════╝
    """)


if __name__ == "__main__":
    main()
