#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BERT 기반 감성 분석 파이프라인

목표: 55% → 85%+ 정확도
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import pandas as pd
import numpy as np
from pathlib import Path
from tqdm import tqdm
import torch

# Transformers
try:
    from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    print("⚠️ transformers 미설치. pip install transformers torch")

# =============================================================================
# 감성 분석기 클래스
# =============================================================================
class SentimentAnalyzer:
    """
    BERT 기반 감성 분석기

    모델 옵션:
    1. nlptown/bert-base-multilingual-uncased-sentiment (5점 척도)
    2. cardiffnlp/twitter-roberta-base-sentiment (3점 척도)
    3. distilbert-base-uncased-finetuned-sst-2-english (2점 척도)
    """

    def __init__(self, model_name="nlptown/bert-base-multilingual-uncased-sentiment", device=None):
        """
        Parameters:
            model_name: HuggingFace 모델명
            device: "cuda" or "cpu" (None이면 자동 감지)
        """
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError("transformers 라이브러리 필요")

        # 디바이스 설정
        if device is None:
            device = 0 if torch.cuda.is_available() else -1

        print(f"Loading model: {model_name}")
        print(f"Device: {'GPU' if device >= 0 else 'CPU'}")

        self.model_name = model_name
        self.classifier = pipeline(
            "sentiment-analysis",
            model=model_name,
            device=device,
            truncation=True,
            max_length=512
        )

        # 모델별 레이블 매핑
        if "nlptown" in model_name:
            # 5점 척도: "1 star" ~ "5 stars"
            self.label_map = {
                "1 star": "NEGATIVE",
                "2 stars": "NEGATIVE",
                "3 stars": "NEUTRAL",
                "4 stars": "POSITIVE",
                "5 stars": "POSITIVE"
            }
        elif "twitter-roberta" in model_name:
            # 3점 척도
            self.label_map = {
                "LABEL_0": "NEGATIVE",
                "LABEL_1": "NEUTRAL",
                "LABEL_2": "POSITIVE"
            }
        else:
            # 기본 2점 척도
            self.label_map = {
                "NEGATIVE": "NEGATIVE",
                "POSITIVE": "POSITIVE"
            }

        print(f"Model loaded successfully!")

    def analyze(self, text):
        """
        단일 텍스트 감성 분석

        Returns:
            dict: {'sentiment': 'POSITIVE'|'NEGATIVE'|'NEUTRAL', 'confidence': 0.0-1.0}
        """
        if not text or not isinstance(text, str):
            return {'sentiment': 'NEUTRAL', 'confidence': 0.0}

        try:
            # 512자로 제한 (토큰 아님, 문자)
            text = text[:2000]  # 넉넉하게 자르고 토크나이저가 처리

            result = self.classifier(text)[0]

            sentiment = self.label_map.get(result['label'], 'NEUTRAL')
            confidence = result['score']

            return {
                'sentiment': sentiment,
                'confidence': confidence,
                'raw_label': result['label']
            }

        except Exception as e:
            print(f"Error analyzing text: {e}")
            return {'sentiment': 'NEUTRAL', 'confidence': 0.0}

    def analyze_batch(self, texts, batch_size=32, show_progress=True):
        """
        배치 감성 분석

        Parameters:
            texts: 텍스트 리스트
            batch_size: 배치 크기
            show_progress: tqdm 표시 여부

        Returns:
            list: 분석 결과 리스트
        """
        results = []

        iterator = range(0, len(texts), batch_size)
        if show_progress:
            iterator = tqdm(iterator, desc="Analyzing sentiment")

        for i in iterator:
            batch = texts[i:i+batch_size]

            # 빈 텍스트 처리
            batch = [str(t)[:2000] if t else "" for t in batch]

            try:
                batch_results = self.classifier(batch)

                for r in batch_results:
                    sentiment = self.label_map.get(r['label'], 'NEUTRAL')
                    results.append({
                        'sentiment': sentiment,
                        'confidence': r['score'],
                        'raw_label': r['label']
                    })

            except Exception as e:
                print(f"Batch error: {e}")
                # 실패 시 개별 처리
                for t in batch:
                    results.append(self.analyze(t))

        return results


# =============================================================================
# 4-Cluster 분류기
# =============================================================================
class ClusterClassifier:
    """
    감성(Sentiment) + 행동(Voted_up) → 4-Cluster
    """

    @staticmethod
    def classify(voted_up, sentiment):
        """
        4-Cluster 분류

        Parameters:
            voted_up: bool - 추천 여부
            sentiment: str - 'POSITIVE', 'NEGATIVE', 'NEUTRAL'

        Returns:
            str: 'Devoted', 'Concerned', 'Betrayed', 'Churned', 'Neutral'
        """
        if sentiment == 'NEUTRAL':
            # NEUTRAL은 별도 처리 또는 추천 여부로 결정
            return 'Devoted' if voted_up else 'Churned'

        if voted_up and sentiment == 'POSITIVE':
            return 'Devoted'      # 추천 + 긍정 = 만족
        elif voted_up and sentiment == 'NEGATIVE':
            return 'Concerned'    # 추천 + 부정 = 우려 (핵심!)
        elif not voted_up and sentiment == 'POSITIVE':
            return 'Betrayed'     # 비추천 + 긍정 = 배신감
        else:  # not voted_up and sentiment == 'NEGATIVE'
            return 'Churned'      # 비추천 + 부정 = 이탈


# =============================================================================
# 메인 처리 함수
# =============================================================================
def process_reviews(input_path, output_path, model_name="nlptown/bert-base-multilingual-uncased-sentiment"):
    """
    리뷰 데이터 전체 처리

    1. CSV 로드
    2. BERT 감성 분석
    3. 4-Cluster 분류
    4. 저장
    """
    print("="*70)
    print("  SENTIMENT ANALYSIS PIPELINE")
    print("="*70)

    # 데이터 로드
    print(f"\n[1] Loading data: {input_path}")
    df = pd.read_csv(input_path, encoding='utf-8-sig')
    print(f"    → {len(df):,} reviews loaded")

    # 감성 분석기 초기화
    print(f"\n[2] Initializing BERT model")
    analyzer = SentimentAnalyzer(model_name=model_name)

    # 감성 분석
    print(f"\n[3] Analyzing sentiment")
    results = analyzer.analyze_batch(
        df['review'].tolist(),
        batch_size=32,
        show_progress=True
    )

    # 결과 추가
    df['sentiment'] = [r['sentiment'] for r in results]
    df['sentiment_confidence'] = [r['confidence'] for r in results]

    # 4-Cluster 분류
    print(f"\n[4] Classifying into 4 clusters")
    df['cluster'] = df.apply(
        lambda row: ClusterClassifier.classify(row['voted_up'], row['sentiment']),
        axis=1
    )

    # 저장
    print(f"\n[5] Saving results: {output_path}")
    df.to_csv(output_path, index=False, encoding='utf-8-sig')

    # 통계
    print(f"\n" + "="*70)
    print("  RESULTS SUMMARY")
    print("="*70)

    print(f"\n  Sentiment Distribution:")
    for sent, count in df['sentiment'].value_counts().items():
        pct = count / len(df) * 100
        print(f"    {sent}: {count:,} ({pct:.1f}%)")

    print(f"\n  Cluster Distribution:")
    for cluster, count in df['cluster'].value_counts().items():
        pct = count / len(df) * 100
        print(f"    {cluster}: {count:,} ({pct:.1f}%)")

    # 정확도 추정 (voted_up과 sentiment 일치율)
    agreement = (
        ((df['voted_up'] == True) & (df['sentiment'] == 'POSITIVE')).sum() +
        ((df['voted_up'] == False) & (df['sentiment'] == 'NEGATIVE')).sum()
    ) / len(df) * 100
    print(f"\n  Accuracy Estimate (vs voted_up): {agreement:.1f}%")

    return df


# =============================================================================
# 실행
# =============================================================================
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/all_reviews_timeseries.csv")
    parser.add_argument("--output", default="data/all_reviews_with_sentiment.csv")
    parser.add_argument("--model", default="nlptown/bert-base-multilingual-uncased-sentiment")
    args = parser.parse_args()

    process_reviews(args.input, args.output, args.model)
