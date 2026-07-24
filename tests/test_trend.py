"""트렌드 지표·플래그 TDD."""
from __future__ import annotations
from etl.transform import trend as T


def test_trend_growth_yoy():
    s = [100, 105, 110, 120, 130]  # 5분기: 최신 130 vs 4분기전 100
    assert abs(T.growth_yoy(s) - 0.30) < 1e-9
    assert T.growth_yoy([100]) is None            # 너무 짧음
    assert T.growth_yoy([0, 1, 2, 3, 4]) is None  # 기준 0


def test_trend_consecutive_decline():
    assert T.consecutive_decline([1, 2, 3, 2, 1]) == 2   # 마지막 2분기 하락
    assert T.consecutive_decline([1, 2, 3, 4]) == 0
    assert T.consecutive_decline([5, 4, 3, 2, 1]) == 4


def test_trend_volatility_cv():
    flat = T.volatility_cv([100, 100, 100, 100])
    wild = T.volatility_cv([10, 200, 5, 300])
    assert flat == 0.0
    assert wild > flat


def test_trend_flags_growth_and_decline():
    grow = T.trend_flags([100, 110, 120, 130, 145], [10]*5, [5.0]*5)
    assert any(f["type"] == "growth" for f in grow)

    drop = T.trend_flags([200, 180, 160, 140, 120], [10]*5, [5.0]*5)
    assert any(f["type"] in ("decline", "consec_decline") for f in drop)


def test_trend_flags_closure_warning():
    # 폐업률이 20%로 상승
    flags = T.trend_flags([100]*5, [10]*5, [8.0, 10.0, 12.0, 16.0, 20.0])
    assert any(f["type"] == "closure" for f in flags)
