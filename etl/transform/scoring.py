"""입지 스코어 엔진 (순수 파이썬).

구성요소(각 0~100, 상권 리스트 단위 정규화):
  growth      성장성 — (상권,업종) 매출 시계열의 상대 추세 → 분위수
  market      시장규모 — 최신 분기 매출 → 분위수
  competition 경쟁강도 — 동일업종 점포수(적을수록↑) + 폐업률 페널티
  fit         고객적합도 — 상권 인구 프로파일 vs 업종 전형 고객(코사인)

종합 = Σ(구성요소 × 가중치), 0~100. 절대 매출 랭킹을 피하고 분위수로 상대화한다.
"""
from __future__ import annotations
from etl.transform import metrics as MX


def _clamp(x: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, x))


def _growth_relative(history: list[float]) -> float:
    """시계열의 평균 대비 선형 추세 기울기 (per-period 상대 성장)."""
    n = len(history)
    if n < 2:
        return 0.0
    mean = sum(history) / n
    if mean == 0:
        return 0.0
    xbar = (n - 1) / 2
    cov = sum((i - xbar) * (history[i] - mean) for i in range(n))
    var = sum((i - xbar) ** 2 for i in range(n))
    slope = MX.safe_div(cov, var)
    return slope / mean


def market_score(sales_latest: list[float]) -> list[float]:
    return MX.percentile_rank(sales_latest)


def growth_score(histories: list[list[float]]) -> list[float]:
    return MX.percentile_rank([_growth_relative(h) for h in histories])


def competition_score(store_counts: list[float],
                      closure_rates: list[float] | None = None) -> list[float]:
    """점포 적을수록 높음. 폐업률(위험)만큼 감점.

    pressure = 점포수 분위수(혼잡도), risk = 폐업률 정규화.
    score = 100 - (0.7·pressure + 0.3·risk).
    """
    pressure = MX.percentile_rank(store_counts)
    if closure_rates:
        risk = MX.minmax_scale(closure_rates)
    else:
        risk = [0.0] * len(store_counts)
    return [round(_clamp(100 - (0.7 * p + 0.3 * r)), 2)
            for p, r in zip(pressure, risk)]


def fit_score(area_vecs: list[list[float]], typical_vec: list[float]) -> list[float]:
    """상권 인구 프로파일과 업종 전형 고객의 코사인 유사도 ×100."""
    return [round(MX.cosine(v, typical_vec) * 100, 2) for v in area_vecs]


def composite(components: dict[str, list[float]], weights: dict[str, float]) -> list[float]:
    """구성요소별 점수 리스트를 가중합해 종합 스코어(0~100)."""
    keys = list(components)
    n = len(components[keys[0]])
    out = []
    wsum = sum(weights[k] for k in keys)
    for i in range(n):
        s = sum(components[k][i] * weights[k] for k in keys) / wsum
        out.append(round(_clamp(s), 2))
    return out
