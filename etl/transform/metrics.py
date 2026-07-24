"""정규화·유사도 유틸 (순수 파이썬).

스코어 엔진의 기반. 절대값 비교를 피하고 분위수/코사인으로 상대 비교한다.
"""
from __future__ import annotations
import bisect
import math


def safe_div(a: float, b: float, default: float = 0.0) -> float:
    return a / b if b else default


def percentile_rank(values: list[float]) -> list[float]:
    """각 값의 백분위(0~100). 동률·엣지 안전. O(n log n).

    점수 = (자신 이하 값의 수 / 전체) × 100 → 최댓값은 100.
    """
    n = len(values)
    if n == 0:
        return []
    if n == 1:
        return [100.0]
    s = sorted(values)
    return [round(bisect.bisect_right(s, v) / n * 100, 2) for v in values]


def minmax_scale(values: list[float], lo: float = 0.0, hi: float = 100.0) -> list[float]:
    """[min,max] → [lo,hi] 선형 스케일. 상수 벡터는 중앙값."""
    if not values:
        return []
    vmin, vmax = min(values), max(values)
    if vmax == vmin:
        return [(lo + hi) / 2 for _ in values]
    span = vmax - vmin
    return [round(lo + (v - vmin) / span * (hi - lo), 2) for v in values]


def cosine(a: list[float], b: list[float]) -> float:
    """코사인 유사도 [0,1] (비음수 벡터 가정). 0벡터는 0."""
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return round(dot / (na * nb), 6)
