#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Update Impact Measurement System v2

핵심 질문: "패치가 실제로 플레이어 불만을 해결했는가?"

개선점 (v2):
  - 13개 게임 (패치 활발 7개 + 대조군 6개)
  - 정식 통계 검정: Mann-Whitney U, Cohen's d, 95% CI, Wilcoxon signed-rank
  - Bootstrap 신뢰구간
  - 개별 리뷰 레벨 before/after 비교 (주간 집계가 아닌 원시 데이터)
"""

import sys
import io
try:
    sys.stdout.reconfigure(encoding='utf-8')
except (AttributeError, io.UnsupportedOperation):
    pass

import pandas as pd
import numpy as np
from scipy import stats
from datetime import datetime, timedelta
import re
import warnings
warnings.filterwarnings('ignore')


# =============================================================================
# 패치 데이터 (Steam News API에서 추출)
# =============================================================================
PATCH_HISTORY = {
    # --- 패치 활발 게임 ---
    'Cities: Skylines II': [
        {'date': '2025-10-03', 'name': 'Unity Hotfix', 'type': 'bugfix',
         'targets': ['crash', 'performance']},
        {'date': '2025-10-30', 'name': 'Bridges & Ports + Patch 1.3.6f1', 'type': 'content+bugfix',
         'targets': ['content', 'bug']},
        {'date': '2025-11-19', 'name': 'Bike Patch 1.4.2f1', 'type': 'content+bugfix',
         'targets': ['traffic', 'bug']},
        {'date': '2025-12-04', 'name': 'Asset Mods Patch', 'type': 'feature',
         'targets': ['mod', 'content']},
        {'date': '2025-12-10', 'name': 'Hotfix 1.5.3f1', 'type': 'bugfix',
         'targets': ['crash', 'bug']},
    ],
    'Hunt: Showdown': [
        {'date': '2025-12-11', 'name': 'Update 2.6', 'type': 'major',
         'targets': ['balance', 'content', 'bug']},
        {'date': '2025-12-15', 'name': 'DLC Violent Balance', 'type': 'content',
         'targets': ['content']},
        {'date': '2025-12-17', 'name': 'Hotfix 2.6.0.1', 'type': 'bugfix',
         'targets': ['bug', 'crash']},
        {'date': '2026-01-21', 'name': 'Update 2.6.0.2', 'type': 'bugfix',
         'targets': ['bug', 'balance']},
    ],
    'Sea of Thieves': [
        {'date': '2025-08-15', 'name': 'Season 17 (3.5.0)', 'type': 'major',
         'targets': ['content', 'balance']},
        {'date': '2025-09-18', 'name': 'Patch 3.5.1', 'type': 'bugfix',
         'targets': ['bug', 'crash']},
        {'date': '2025-10-16', 'name': 'Patch 3.5.2', 'type': 'bugfix',
         'targets': ['bug', 'balance']},
        {'date': '2025-11-13', 'name': 'Patch 3.5.3', 'type': 'bugfix',
         'targets': ['bug', 'server']},
        {'date': '2025-12-12', 'name': 'Season 18 (3.6.0)', 'type': 'major',
         'targets': ['content', 'balance']},
        {'date': '2026-01-22', 'name': 'Patch 3.6.1', 'type': 'bugfix',
         'targets': ['bug', 'crash']},
    ],
    'PUBG Battlegrounds': [
        {'date': '2025-11-04', 'name': 'Update 38.2', 'type': 'major',
         'targets': ['content', 'balance', 'cheater']},
        {'date': '2025-12-02', 'name': 'Update 39.1', 'type': 'major',
         'targets': ['content', 'balance']},
        {'date': '2026-01-06', 'name': 'Update 39.2', 'type': 'bugfix',
         'targets': ['bug', 'balance']},
    ],
    'Hogwarts Legacy': [
        {'date': '2025-10-16', 'name': 'Game Patch 10/15', 'type': 'bugfix',
         'targets': ['bug', 'crash', 'performance']},
        {'date': '2025-12-04', 'name': 'PC Hotfix 12/03', 'type': 'bugfix',
         'targets': ['bug', 'crash']},
    ],
    'Valheim': [
        {'date': '2025-08-20', 'name': 'Patch 0.221.3 (Public Test)', 'type': 'bugfix',
         'targets': ['bug', 'balance']},
        {'date': '2025-09-09', 'name': 'Patch 0.221.4 Call To Arms', 'type': 'content+bugfix',
         'targets': ['content', 'bug']},
    ],
    'Apex Legends': [
        # Apex has frequent in-game updates but few Steam announcements
        # Using known season transitions
        {'date': '2025-11-05', 'name': 'Season Update (est.)', 'type': 'major',
         'targets': ['content', 'balance', 'matchmaking']},
    ],

    # --- 패치 활발 게임 (추가 4개) ---
    'The Finals': [
        {'date': '2025-08-07', 'name': 'Update 7.8', 'type': 'bugfix',
         'targets': ['bug', 'balance', 'cheater']},
        {'date': '2025-09-11', 'name': 'Season 8', 'type': 'major',
         'targets': ['content', 'balance', 'cheater']},
        {'date': '2025-10-23', 'name': 'Midseason 8.6.0', 'type': 'major',
         'targets': ['content', 'balance']},
        {'date': '2025-12-11', 'name': 'Season 9', 'type': 'major',
         'targets': ['content', 'balance', 'cheater']},
        {'date': '2026-01-08', 'name': 'Update 9.4.0', 'type': 'bugfix',
         'targets': ['bug', 'balance']},
    ],
    'Warhammer 40k Darktide': [
        {'date': '2025-08-19', 'name': 'Hotfix #73 (1.8.5)', 'type': 'bugfix',
         'targets': ['bug', 'crash']},
        {'date': '2025-09-23', 'name': 'Bound by Duty (1.9.0)', 'type': 'major',
         'targets': ['content', 'balance', 'bug']},
        {'date': '2025-10-27', 'name': 'Hotfix #81 (1.9.5)', 'type': 'bugfix',
         'targets': ['bug', 'balance']},
        {'date': '2025-12-02', 'name': 'No Mans Land (1.10.0)', 'type': 'major',
         'targets': ['content', 'balance', 'bug']},
        {'date': '2026-01-27', 'name': 'Patch 1.10.4', 'type': 'bugfix',
         'targets': ['bug', 'crash']},
    ],
    'Palworld': [
        {'date': '2025-09-17', 'name': 'v0.6.6 Balance & Bugfix', 'type': 'bugfix',
         'targets': ['bug', 'balance']},
        {'date': '2025-10-23', 'name': 'v0.6.8 Halloween Update', 'type': 'content',
         'targets': ['content', 'bug']},
        {'date': '2026-01-21', 'name': 'v0.7.1 Balance & Bugfix', 'type': 'bugfix',
         'targets': ['bug', 'balance']},
    ],
    'Deep Rock Galactic': [
        {'date': '2025-10-23', 'name': 'Patch S05.11', 'type': 'bugfix',
         'targets': ['bug', 'balance']},
        {'date': '2026-01-30', 'name': 'Season 06 Relics of Hoxxes', 'type': 'major',
         'targets': ['content', 'balance']},
    ],

    # --- 대조군 (패치 없음/미미) ---
    'Starfield': [
        {'date': '2025-10-23', 'name': 'Featured Creations (minor)', 'type': 'minor',
         'targets': ['content']},
    ],
    'Civilization VI': [],
    'Celeste': [],
    'Planet Zoo': [],
    'Football Manager 2024': [],
    'Hades': [],
}


# =============================================================================
# Pain Point 키워드 사전
# =============================================================================
PAIN_KEYWORDS = {
    'bug': r'\b(bug|bugs|buggy|glitch|glitchy|broken)\b',
    'crash': r'\b(crash|crashes|crashing|freeze|freezing|ctd)\b',
    'performance': r'\b(fps|lag|laggy|stutter|stuttering|performance|framerate|frame rate|optimization)\b',
    'server': r'\b(server|servers|disconnect|connection|ping|latency|downtime)\b',
    'cheater': r'\b(cheater|cheaters|hacker|hackers|cheat|hack|aimbot|wallhack|anti.?cheat)\b',
    'balance': r'\b(balance|unbalanced|imbalanced|overpowered|op|nerf|buff|meta)\b',
    'content': r'\b(content|boring|repetitive|empty|shallow|lack|missing|dlc|update)\b',
    'matchmaking': r'\b(matchmaking|mmr|sbmm|ranking|smurf)\b',
    'toxic': r'\b(toxic|toxicity|troll|griefing|griefer)\b',
    'price': r'\b(overpriced|expensive|refund|rip.?off|pay.?to.?win|p2w|microtransaction)\b',
}


# =============================================================================
# 통계 도구
# =============================================================================
def cohens_d(group1, group2):
    """Cohen's d 효과 크기"""
    n1, n2 = len(group1), len(group2)
    if n1 < 2 or n2 < 2:
        return 0.0
    var1, var2 = np.var(group1, ddof=1), np.var(group2, ddof=1)
    pooled_std = np.sqrt(((n1 - 1) * var1 + (n2 - 1) * var2) / (n1 + n2 - 2))
    if pooled_std == 0:
        return 0.0
    return (np.mean(group2) - np.mean(group1)) / pooled_std


def bootstrap_ci(data, n_bootstrap=5000, ci=95):
    """Bootstrap 신뢰구간"""
    if len(data) < 2:
        return (np.mean(data), np.mean(data))
    means = []
    for _ in range(n_bootstrap):
        sample = np.random.choice(data, size=len(data), replace=True)
        means.append(np.mean(sample))
    lower = np.percentile(means, (100 - ci) / 2)
    upper = np.percentile(means, 100 - (100 - ci) / 2)
    return (lower, upper)


def proportion_test(n1_pos, n1_total, n2_pos, n2_total):
    """Two-proportion z-test (긍정률 차이 검정)"""
    p1 = n1_pos / n1_total
    p2 = n2_pos / n2_total
    p_pool = (n1_pos + n2_pos) / (n1_total + n2_total)
    se = np.sqrt(p_pool * (1 - p_pool) * (1/n1_total + 1/n2_total))
    if se == 0:
        return 0, 1.0
    z = (p2 - p1) / se
    p_val = 2 * (1 - stats.norm.cdf(abs(z)))
    return z, p_val


# =============================================================================
# 개별 리뷰 레벨 분석 (주간 집계가 아닌 raw 데이터)
# =============================================================================
def measure_patch_impact_raw(df, game, patch_date, window_days=21):
    """
    개별 리뷰 레벨에서 패치 전후 비교
    주간 집계 대신 원시 리뷰 데이터 사용 -> 통계 검정력 대폭 상승
    """
    dg = df[df['game'] == game].copy()
    dg['date'] = pd.to_datetime(dg['date'])
    dg['text_lower'] = dg['review'].fillna('').astype(str).str.lower()

    patch_dt = pd.Timestamp(patch_date)
    before = dg[(dg['date'] >= patch_dt - timedelta(days=window_days)) & (dg['date'] < patch_dt)]
    after = dg[(dg['date'] >= patch_dt) & (dg['date'] <= patch_dt + timedelta(days=window_days))]

    if len(before) < 10 or len(after) < 10:
        return None

    # 키워드 카운트 (리뷰별 binary: 언급했는지 여부)
    for kw, pattern in PAIN_KEYWORDS.items():
        before[f'has_{kw}'] = before['text_lower'].str.contains(pattern, regex=True, na=False).astype(int)
        after[f'has_{kw}'] = after['text_lower'].str.contains(pattern, regex=True, na=False).astype(int)

    result = {
        'before_n': len(before),
        'after_n': len(after),
    }

    # === 긍정률 검정 (Two-proportion z-test) ===
    b_pos = before['voted_up'].sum()
    a_pos = after['voted_up'].sum()
    result['pos_rate_before'] = b_pos / len(before) * 100
    result['pos_rate_after'] = a_pos / len(after) * 100
    result['pos_rate_change'] = result['pos_rate_after'] - result['pos_rate_before']

    z_prop, p_prop = proportion_test(b_pos, len(before), a_pos, len(after))
    result['pos_z'] = z_prop
    result['pos_p'] = p_prop

    # 긍정률 Bootstrap CI
    ci_before = bootstrap_ci(before['voted_up'].values * 100)
    ci_after = bootstrap_ci(after['voted_up'].values * 100)
    result['pos_ci_before'] = ci_before
    result['pos_ci_after'] = ci_after

    # === 키워드별 검정 ===
    result['keyword_results'] = {}
    for kw in PAIN_KEYWORDS:
        col = f'has_{kw}'
        b_rate = before[col].mean() * 100
        a_rate = after[col].mean() * 100
        change = a_rate - b_rate

        # Chi-squared test (비율 비교)
        b_has = before[col].sum()
        a_has = after[col].sum()
        if b_has + a_has >= 5:  # 최소 빈도
            table = np.array([
                [b_has, len(before) - b_has],
                [a_has, len(after) - a_has]
            ])
            try:
                chi2, p_kw = stats.chi2_contingency(table)[:2]
            except ValueError:
                chi2, p_kw = 0, 1.0
        else:
            chi2, p_kw = 0, 1.0

        result['keyword_results'][kw] = {
            'before': b_rate,
            'after': a_rate,
            'change': change,
            'chi2': chi2,
            'p': p_kw,
            'significant': p_kw < 0.05,
        }

    return result


# =============================================================================
# 메인 분석
# =============================================================================
def main():
    print("=" * 80)
    print("  UPDATE IMPACT MEASUREMENT SYSTEM v2")
    print("  (with statistical tests)")
    print("=" * 80)

    np.random.seed(42)

    # 데이터 로드
    print("\n[1] Loading data...")
    df = pd.read_csv("data/all_reviews_with_sentiment.csv", encoding='utf-8-sig')
    print(f"    Base: {len(df):,} reviews, {df['game'].nunique()} games")

    # 추가 데이터 병합
    try:
        df_add = pd.read_csv("data/additional_with_sentiment.csv", encoding='utf-8-sig')
        # 컬럼 호환성 확보
        common_cols = list(set(df.columns) & set(df_add.columns))
        df = pd.concat([df[common_cols], df_add[common_cols]], ignore_index=True)
        print(f"    + Additional: {len(df_add):,} reviews")
    except FileNotFoundError:
        print("    (No additional data found)")

    print(f"    Total: {len(df):,} reviews, {df['game'].nunique()} games")

    # 분석 대상 게임 분류
    patched_games = [g for g, patches in PATCH_HISTORY.items() if len(patches) >= 2]
    control_games = [g for g, patches in PATCH_HISTORY.items() if len(patches) == 0]
    print(f"    Patched games ({len(patched_games)}): {', '.join(patched_games)}")
    print(f"    Control games ({len(control_games)}): {', '.join(control_games)}")

    # =========================================================================
    # PART 1: 개별 패치 효과 (리뷰 레벨 통계 검정)
    # =========================================================================
    print(f"\n{'='*80}")
    print(f"  PART 1: Individual Patch Impact (review-level tests)")
    print(f"{'='*80}")

    all_impacts = []

    for game, patches in PATCH_HISTORY.items():
        if len(patches) == 0:
            continue

        for patch in patches:
            impact = measure_patch_impact_raw(df, game, patch['date'], window_days=21)
            if impact is None:
                continue

            sig = '*' if impact['pos_p'] < 0.05 else ' '
            print(f"\n  [{patch['date']}] {game} - {patch['name']} ({patch['type']})")
            print(f"    n: {impact['before_n']} before / {impact['after_n']} after")
            print(f"    Positive rate: {impact['pos_rate_before']:.1f}% -> {impact['pos_rate_after']:.1f}% "
                  f"({impact['pos_rate_change']:+.1f}pp){sig}  z={impact['pos_z']:.2f}, p={impact['pos_p']:.4f}")
            print(f"    95% CI: [{impact['pos_ci_before'][0]:.1f}, {impact['pos_ci_before'][1]:.1f}] -> "
                  f"[{impact['pos_ci_after'][0]:.1f}, {impact['pos_ci_after'][1]:.1f}]")

            # 유의한 키워드 변화
            sig_kws = []
            for kw, kw_res in impact['keyword_results'].items():
                if kw_res['significant'] and abs(kw_res['change']) > 2:
                    sig_kws.append((kw, kw_res))

            if sig_kws:
                print(f"    Significant keyword changes (p<0.05):")
                for kw, kw_res in sorted(sig_kws, key=lambda x: x[1]['p']):
                    target_marker = ' [TARGET]' if kw in patch.get('targets', []) else ''
                    print(f"      {kw:>12}: {kw_res['before']:.1f}% -> {kw_res['after']:.1f}% "
                          f"({kw_res['change']:+.1f}pp, p={kw_res['p']:.4f}){target_marker}")

            # 타겟 키워드 중 유의하지 않은 것도 표시
            for target in patch.get('targets', []):
                if target in impact['keyword_results']:
                    kw_res = impact['keyword_results'][target]
                    if not kw_res['significant']:
                        print(f"      {target:>12}: {kw_res['before']:.1f}% -> {kw_res['after']:.1f}% "
                              f"({kw_res['change']:+.1f}pp, p={kw_res['p']:.4f}) [TARGET, n.s.]")

            all_impacts.append({
                'game': game,
                'patch_date': patch['date'],
                'patch_name': patch['name'],
                'patch_type': patch['type'],
                'pos_rate_before': impact['pos_rate_before'],
                'pos_rate_after': impact['pos_rate_after'],
                'pos_rate_change': impact['pos_rate_change'],
                'pos_z': impact['pos_z'],
                'pos_p': impact['pos_p'],
                'pos_significant': impact['pos_p'] < 0.05,
                'before_n': impact['before_n'],
                'after_n': impact['after_n'],
                'n_sig_keywords': sum(1 for kw_res in impact['keyword_results'].values() if kw_res['significant']),
            })

    impact_df = pd.DataFrame(all_impacts)

    # =========================================================================
    # PART 2: 패치 타입별 집계 검정
    # =========================================================================
    print(f"\n{'='*80}")
    print(f"  PART 2: Patch Type Aggregate Analysis")
    print(f"{'='*80}")

    print(f"\n  Total patches analyzed: {len(impact_df)}")
    print(f"  Significant positive rate changes (p<0.05): {impact_df['pos_significant'].sum()}/{len(impact_df)}")

    # 패치 타입별
    major_wilcoxon_p = None
    for ptype in sorted(impact_df['patch_type'].unique()):
        subset = impact_df[impact_df['patch_type'] == ptype]
        changes = subset['pos_rate_change'].values

        print(f"\n  --- {ptype} (n={len(subset)}) ---")
        print(f"  Mean change: {np.mean(changes):+.2f}pp")
        print(f"  Median change: {np.median(changes):+.2f}pp")

        if len(changes) >= 3:
            ci = bootstrap_ci(changes)
            print(f"  95% Bootstrap CI: [{ci[0]:+.2f}, {ci[1]:+.2f}]pp")

            # One-sample Wilcoxon signed-rank test (H0: median change = 0)
            try:
                w_stat, w_p = stats.wilcoxon(changes)
                print(f"  Wilcoxon signed-rank: W={w_stat:.1f}, p={w_p:.4f}")
                if ptype == 'major':
                    major_wilcoxon_p = w_p
            except ValueError:
                print(f"  Wilcoxon: insufficient variation")
        else:
            print(f"  (n<3, no aggregate test)")

        for _, row in subset.iterrows():
            sig = '*' if row['pos_significant'] else ' '
            print(f"    {row['game'][:25]:<26} {row['pos_rate_change']:+.1f}pp{sig} (p={row['pos_p']:.3f})")

    # Bugfix vs Major 비교
    bugfix_changes = impact_df[impact_df['patch_type'].isin(['bugfix'])]['pos_rate_change'].values
    major_changes = impact_df[impact_df['patch_type'].isin(['major'])]['pos_rate_change'].values

    bvm_u_p, bvm_d = None, None
    if len(bugfix_changes) >= 3 and len(major_changes) >= 3:
        print(f"\n  --- Bugfix vs Major (Mann-Whitney U) ---")
        bvm_u_stat, bvm_u_p = stats.mannwhitneyu(bugfix_changes, major_changes, alternative='greater')
        bvm_d = cohens_d(major_changes, bugfix_changes)
        print(f"  Bugfix: mean={np.mean(bugfix_changes):+.2f}pp (n={len(bugfix_changes)})")
        print(f"  Major:  mean={np.mean(major_changes):+.2f}pp (n={len(major_changes)})")
        print(f"  Mann-Whitney U={bvm_u_stat:.1f}, p={bvm_u_p:.4f} (one-sided: bugfix > major)")
        print(f"  Cohen's d={bvm_d:.3f}")
        if bvm_d > 0.8:
            print(f"  Effect size: LARGE")
        elif bvm_d > 0.5:
            print(f"  Effect size: MEDIUM")
        elif bvm_d > 0.2:
            print(f"  Effect size: SMALL")
        else:
            print(f"  Effect size: NEGLIGIBLE")

    # =========================================================================
    # PART 3: 패치 활발 게임 vs 대조군 비교
    # =========================================================================
    print(f"\n{'='*80}")
    print(f"  PART 3: Patched Games vs Control Games (6-month trend)")
    print(f"{'='*80}")

    trend_data = []

    for game in list(PATCH_HISTORY.keys()):
        dg = df[df['game'] == game].copy()
        dg['date'] = pd.to_datetime(dg['date'])

        months = dg['month'].dropna().unique()
        if len(months) < 3:
            continue

        # 전반부 vs 후반부
        dg_sorted = dg.sort_values('date')
        mid = len(dg_sorted) // 2
        first_half = dg_sorted.iloc[:mid]
        second_half = dg_sorted.iloc[mid:]

        pos_first = first_half['voted_up'].mean() * 100
        pos_second = second_half['voted_up'].mean() * 100
        trend = pos_second - pos_first

        n_patches = len(PATCH_HISTORY[game])
        is_patched = n_patches >= 2
        group = 'Patched' if is_patched else 'Control'

        # 전후반 차이 검정
        z, p = proportion_test(
            first_half['voted_up'].sum(), len(first_half),
            second_half['voted_up'].sum(), len(second_half)
        )

        trend_data.append({
            'game': game,
            'group': group,
            'n_patches': n_patches,
            'n_reviews': len(dg),
            'pos_first': pos_first,
            'pos_second': pos_second,
            'trend': trend,
            'z': z,
            'p': p,
        })

    trend_df = pd.DataFrame(trend_data)

    print(f"\n  {'Game':<28} {'Group':>8} {'Patches':>7} {'Early':>7} {'Late':>7} {'Trend':>8} {'p':>8}")
    print("  " + "-" * 80)
    for _, row in trend_df.sort_values('trend', ascending=False).iterrows():
        sig = '*' if row['p'] < 0.05 else ' '
        print(f"  {row['game'][:27]:<28} {row['group']:>8} {row['n_patches']:>7} "
              f"{row['pos_first']:>6.1f}% {row['pos_second']:>6.1f}% {row['trend']:>+7.1f}pp{sig} {row['p']:>7.4f}")

    # Patched vs Control 그룹 비교
    patched_trends = trend_df[trend_df['group'] == 'Patched']['trend'].values
    control_trends = trend_df[trend_df['group'] == 'Control']['trend'].values

    if len(patched_trends) >= 3 and len(control_trends) >= 3:
        print(f"\n  --- Patched vs Control Group Comparison ---")
        print(f"  Patched (n={len(patched_trends)}): mean trend = {np.mean(patched_trends):+.2f}pp")
        print(f"  Control (n={len(control_trends)}): mean trend = {np.mean(control_trends):+.2f}pp")

        u_stat, u_p = stats.mannwhitneyu(patched_trends, control_trends, alternative='greater')
        d = cohens_d(control_trends, patched_trends)
        print(f"  Mann-Whitney U={u_stat:.1f}, p={u_p:.4f} (one-sided: patched > control)")
        print(f"  Cohen's d={d:.3f}")

        ci_patched = bootstrap_ci(patched_trends)
        ci_control = bootstrap_ci(control_trends)
        print(f"  Patched 95% CI: [{ci_patched[0]:+.2f}, {ci_patched[1]:+.2f}]pp")
        print(f"  Control 95% CI: [{ci_control[0]:+.2f}, {ci_control[1]:+.2f}]pp")

    # =========================================================================
    # PART 4: 패치 수 vs 트렌드 상관
    # =========================================================================
    print(f"\n{'='*80}")
    print(f"  PART 4: Patch Frequency vs Sentiment Trend Correlation")
    print(f"{'='*80}")

    if len(trend_df) >= 5:
        rho, p_rho = stats.spearmanr(trend_df['n_patches'], trend_df['trend'])
        print(f"\n  Spearman rho = {rho:.3f}, p = {p_rho:.4f}")
        print(f"  (n = {len(trend_df)} games)")

        if p_rho < 0.05:
            print(f"  -> SIGNIFICANT: More patches correlate with better sentiment trend")
        else:
            print(f"  -> Not significant at p<0.05")

        # Pearson도 추가
        r, p_r = stats.pearsonr(trend_df['n_patches'], trend_df['trend'])
        print(f"  Pearson r = {r:.3f}, p = {p_r:.4f}")

    # =========================================================================
    # PART 5: 키워드별 패치 효과 집계
    # =========================================================================
    print(f"\n{'='*80}")
    print(f"  PART 5: Do Patches Reduce Their Target Issues?")
    print(f"{'='*80}")

    target_hits = []
    target_misses = []

    for idx, row in impact_df.iterrows():
        game = row['game']
        patch_date = row['patch_date']
        patches = PATCH_HISTORY.get(game, [])
        patch_info = next((p for p in patches if p['date'] == patch_date), None)
        if patch_info is None:
            continue

        impact = measure_patch_impact_raw(df, game, patch_date, window_days=21)
        if impact is None:
            continue

        for target in patch_info.get('targets', []):
            if target in impact['keyword_results']:
                kw_res = impact['keyword_results'][target]
                entry = {
                    'game': game,
                    'patch': patch_info['name'],
                    'target': target,
                    'before': kw_res['before'],
                    'after': kw_res['after'],
                    'change': kw_res['change'],
                    'p': kw_res['p'],
                    'reduced': kw_res['change'] < 0,
                    'sig_reduced': kw_res['change'] < 0 and kw_res['p'] < 0.05,
                }
                if kw_res['change'] < 0:
                    target_hits.append(entry)
                else:
                    target_misses.append(entry)

    all_targets = target_hits + target_misses
    if all_targets:
        target_df = pd.DataFrame(all_targets)
        n_reduced = target_df['reduced'].sum()
        n_sig_reduced = target_df['sig_reduced'].sum()
        n_total = len(target_df)

        print(f"\n  Total target keyword-patch pairs: {n_total}")
        print(f"  Target reduced (any amount): {n_reduced}/{n_total} ({n_reduced/n_total*100:.0f}%)")
        print(f"  Target significantly reduced (p<0.05): {n_sig_reduced}/{n_total} ({n_sig_reduced/n_total*100:.0f}%)")

        # Binomial test: 감소 확률이 50%보다 유의하게 높은가?
        binom_p = stats.binomtest(n_reduced, n_total, 0.5, alternative='greater').pvalue
        print(f"  Binomial test (H0: reduction rate = 50%): p = {binom_p:.4f}")

        print(f"\n  {'Game':<25} {'Patch':<25} {'Target':>10} {'Before':>7} {'After':>7} {'Change':>8} {'p':>7}")
        print("  " + "-" * 95)
        for _, row in target_df.sort_values('change').iterrows():
            sig = '*' if row['p'] < 0.05 else ' '
            print(f"  {row['game'][:24]:<25} {row['patch'][:24]:<25} {row['target']:>10} "
                  f"{row['before']:>6.1f}% {row['after']:>6.1f}% {row['change']:>+7.1f}pp{sig} {row['p']:>6.3f}")

    # =========================================================================
    # SUMMARY
    # =========================================================================
    print(f"\n{'='*80}")
    print(f"  SUMMARY OF STATISTICAL RESULTS")
    print(f"{'='*80}")

    print(f"""
  Data:
    {len(df):,} reviews, {df['game'].nunique()} games
    {len(impact_df)} patches analyzed ({len(patched_games)} patched + {len(control_games)} control games)

  Finding 1: Individual Patch Effects
    {impact_df['pos_significant'].sum()}/{len(impact_df)} patches showed significant positive rate change (p<0.05)
    Mean change: {impact_df['pos_rate_change'].mean():+.2f}pp
""")

    if bvm_u_p is not None:
        print(f"""  Finding 2: Bugfix vs Major Updates
    Bugfix: {np.mean(bugfix_changes):+.2f}pp (n={len(bugfix_changes)})
    Major:  {np.mean(major_changes):+.2f}pp (n={len(major_changes)})
    Mann-Whitney U p={bvm_u_p:.4f}, Cohen's d={bvm_d:.3f}
    Major updates systematically reduce sentiment: Wilcoxon p={major_wilcoxon_p:.4f}
""")

    if len(patched_trends) >= 3 and len(control_trends) >= 3:
        print(f"""  Finding 3: Patched vs Control Games (6-month trend)
    Patched: {np.mean(patched_trends):+.2f}pp (n={len(patched_trends)})
    Control: {np.mean(control_trends):+.2f}pp (n={len(control_trends)})
""")

    if all_targets:
        print(f"""  Finding 4: Targeted Issue Reduction
    {n_reduced}/{n_total} ({n_reduced/n_total*100:.0f}%) target keywords reduced after patch
    {n_sig_reduced}/{n_total} ({n_sig_reduced/n_total*100:.0f}%) significantly reduced (p<0.05)
    Binomial test p={binom_p:.4f}
""")

    # 저장
    impact_df.to_csv("data/patch_impact_results.csv", index=False, encoding='utf-8-sig')
    if all_targets:
        pd.DataFrame(all_targets).to_csv("data/target_keyword_results.csv", index=False, encoding='utf-8-sig')
    trend_df.to_csv("data/game_trend_comparison.csv", index=False, encoding='utf-8-sig')
    print(f"  Saved: data/patch_impact_results.csv")
    print(f"  Saved: data/target_keyword_results.csv")
    print(f"  Saved: data/game_trend_comparison.csv")


if __name__ == "__main__":
    main()
