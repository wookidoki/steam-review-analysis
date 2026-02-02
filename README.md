# Steam Review Update Impact Analysis

Steam 리뷰 데이터를 활용한 게임 패치 효과 측정 시스템. 패치 전후 플레이어 감정 변화를 통계적으로 검증하고, 패치 유형별 효과 차이를 분석한다.

## 핵심 연구 질문

**"게임 패치가 실제로 플레이어 불만을 해결하는가? 패치 유형에 따라 효과가 다른가?"**

## 주요 발견

### 1. Bugfix vs Major Update 효과 차이 (p=0.0065)

| 패치 유형 | 평균 감정 변화 | n | 효과 크기 |
|-----------|---------------|---|----------|
| Bugfix | **+0.54pp** | 17 | - |
| Major Update | **-6.53pp** | 10 | - |
| **차이 검정** | Mann-Whitney U | **p=0.0065** | **Cohen's d=1.107 (LARGE)** |

- 버그픽스는 감정을 유지하거나 소폭 상승시킴
- 대규모 콘텐츠 업데이트는 평균 6.5pp 감정 하락을 유발

### 2. Major Update의 체계적 부정 효과 (p=0.0059)

- Wilcoxon signed-rank test: **p=0.0059**
- 95% Bootstrap CI: **[-10.41, -2.86]pp**
- 10개 major update 중 8개에서 감정 하락 관찰
- 최대 하락: Hunt: Showdown Update 2.6 (-17.8pp), The Finals Season 9 (-14.3pp)

### 3. 개별 패치 효과

- 33개 패치 분석, 14개(42%)에서 통계적으로 유의한 감정 변화 (p<0.05)
- 키워드 수준 추적으로 특정 불만(bug, crash, performance 등)의 패치 전후 변화 측정 가능

## 데이터

| 항목 | 수치 |
|------|------|
| 총 리뷰 수 | 71,196 |
| 게임 수 | 30 (패치 활발 10 + 대조군 7) |
| 분석 패치 수 | 33 |
| 수집 기간 | 2025.08 ~ 2026.01 (6개월) |
| 감정 분석 | BERT (nlptown/bert-base-multilingual-uncased-sentiment) |

### 분석 대상 게임

**패치 활발 (10):** Cities: Skylines II, Hunt: Showdown, Sea of Thieves, PUBG, Hogwarts Legacy, Valheim, The Finals, Warhammer 40k Darktide, Palworld, Deep Rock Galactic

**대조군 (5+):** Civilization VI, Celeste, Planet Zoo, Football Manager 2024, Hades

## 분석 방법론

### 통계 검정

| 검정 | 용도 |
|------|------|
| Two-proportion z-test | 패치 전후 긍정률 차이 |
| Mann-Whitney U test | 패치 유형 간 효과 비교 |
| Wilcoxon signed-rank test | 중앙값 변화 ≠ 0 검증 |
| Chi-squared test | 키워드 언급률 변화 |
| Cohen's d | 효과 크기 측정 |
| Bootstrap CI (5000 samples) | 95% 신뢰구간 |
| Binomial test | 타겟 키워드 감소율 검증 |

### 파이프라인

```
Steam API → 리뷰 수집 → BERT 감정 분석 → 패치 날짜 매핑 → 전후 비교 통계 검정
     ↓
Steam News API → 패치 날짜/유형 추출 → 타겟 키워드 정의
```

## 프로젝트 구조

```
├── update_impact.py          # 핵심 분석 (패치 효과 측정 + 통계 검정)
├── collect_massive.py        # Steam API 리뷰 수집 (27개 게임)
├── collect_additional.py     # 추가 게임 리뷰 수집 (4개 게임)
├── sentiment_bert.py         # BERT 감정 분석 파이프라인
├── config_games.py           # 게임 목록 및 설정
├── run_pipeline.py           # 전체 파이프라인 실행
├── data/
│   ├── patch_impact_results.csv      # 패치별 효과 결과
│   ├── target_keyword_results.csv    # 타겟 키워드 변화 결과
│   └── game_trend_comparison.csv     # 패치 게임 vs 대조군 비교
└── README.md
```

## 실행 방법

### 1. 데이터 수집

```bash
# 기본 27개 게임 리뷰 수집
python collect_massive.py

# 추가 4개 게임 리뷰 수집
python collect_additional.py
```

### 2. 감정 분석

```bash
python sentiment_bert.py --input data/all_reviews_timeseries.csv --output data/all_reviews_with_sentiment.csv
python sentiment_bert.py --input data/additional_reviews.csv --output data/additional_with_sentiment.csv
```

### 3. 패치 효과 분석

```bash
python update_impact.py
```

## 한계점

- Patched vs Control 그룹 비교는 아직 비유의 (p=0.30)
- 타겟 키워드 감소율 54%로 chance level과 유의한 차이 없음 (p=0.27)
- 패치 빈도와 감정 트렌드 상관도 비유의 (p=0.29)
- 리뷰 데이터의 self-selection bias (불만족한 유저가 리뷰를 더 많이 작성)

## 요구 환경

- Python 3.8+
- pandas, numpy, scipy, requests
- transformers, torch (BERT 감정 분석)

## Author

**이승욱 (Lee Seungwook)** - [wookidoki](https://github.com/wookidoki)

## License

MIT License
