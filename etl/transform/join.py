"""조인·커버리지 검증.

여러 상권 데이터셋이 공통 키(ta_cd)로 정합하는지, 매출 상권 중 좌표/인구/점포가
누락된 곳이 얼마나 되는지 리포트한다. (Phase 0 데이터 신뢰성 게이트)
"""
from __future__ import annotations


def distinct(rows, key: str = "ta_cd") -> set[str]:
    return {r[key] for r in rows}


def coverage(base: set[str], other: set[str]) -> dict:
    """base 기준으로 other와의 교집합·차집합·커버리지(%)."""
    both = base & other
    base_only = base - other
    other_only = other - base
    pct = round(len(both) / len(base) * 100, 1) if base else 0.0
    return {
        "both": len(both),
        "base_only": sorted(base_only),      # base엔 있으나 other엔 없음(= other 누락)
        "other_only": sorted(other_only),    # other엔 있으나 base엔 없음
        "base_cov_pct": pct,
    }


def join_report(base: set[str], datasets: dict[str, set[str]]) -> dict:
    """매출(base) 상권 기준으로 각 보조 데이터셋의 커버리지 요약."""
    return {
        "base_count": len(base),
        "datasets": {name: coverage(base, tas) for name, tas in datasets.items()},
    }
