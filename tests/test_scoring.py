"""스코어 엔진 TDD — 구성요소별·종합. 절대값 아닌 상대 정규화."""
from __future__ import annotations
from etl.transform import scoring as S
from etl import config as C


def test_scoring_market_is_percentile():
    """시장규모 = 최신매출 분위수. 큰 매출일수록 높음."""
    out = S.market_score([100, 300, 200])
    assert out[1] == max(out)      # 300이 최고
    assert out[0] == min(out)


def test_scoring_growth_up_beats_down():
    """상승 시계열이 하락 시계열보다 높은 성장 점수."""
    histories = [
        [100, 110, 120, 130],   # 상승
        [100, 100, 100, 100],   # 평탄
        [130, 120, 110, 100],   # 하락
    ]
    out = S.growth_score(histories)
    assert out[0] > out[1] > out[2]


def test_scoring_growth_handles_short_and_zero():
    out = S.growth_score([[], [0, 0], [50]])
    assert len(out) == 3
    assert all(0 <= x <= 100 for x in out)


def test_scoring_competition_fewer_is_higher():
    """점포 적을수록 경쟁강도 점수 높음(=진입 우호)."""
    out = S.competition_score([1, 5, 10])
    assert out[0] > out[1] > out[2]


def test_scoring_competition_closure_penalty():
    """폐업률 높으면 경쟁 점수 하락."""
    base = S.competition_score([5, 5, 5])
    risky = S.competition_score([5, 5, 5], closure_rates=[0, 0, 40])
    assert risky[2] < base[2]


def test_scoring_fit_matches_typical():
    """상권 인구 프로파일이 업종 전형 고객과 닮을수록 적합도 높음."""
    typical = [10, 45, 30, 15]          # 업종 전형(연령대 구성)
    area_vecs = [
        [11, 44, 31, 14],               # 닮음
        [45, 10, 10, 35],               # 다름
    ]
    out = S.fit_score(area_vecs, typical)
    assert out[0] > out[1]
    assert all(0 <= x <= 100 for x in out)


def test_scoring_composite_weighted():
    """종합 = 가중합, 0~100."""
    comps = {
        "growth": [100.0, 0.0],
        "market": [100.0, 0.0],
        "competition": [100.0, 0.0],
        "fit": [100.0, 0.0],
    }
    out = S.composite(comps, C.SCORE_WEIGHTS)
    assert out[0] == 100.0     # 전 구성요소 만점 → 100
    assert out[1] == 0.0
    assert all(0 <= x <= 100 for x in out)


def test_scoring_composite_respects_weights():
    """한 구성요소만 만점일 때 그 가중치만큼 반영."""
    comps = {"growth": [100.0], "market": [0.0], "competition": [0.0], "fit": [0.0]}
    out = S.composite(comps, C.SCORE_WEIGHTS)
    assert abs(out[0] - C.SCORE_WEIGHTS["growth"] * 100) < 0.01
