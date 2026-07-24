"""정규화·유사도 유틸 TDD."""
from __future__ import annotations
import math
from etl.transform import metrics as MX


def test_metrics_percentile_rank_endpoints():
    """최솟값은 낮게, 최댓값은 100에 매핑."""
    out = MX.percentile_rank([10, 20, 30, 40])
    assert out[-1] == 100.0
    assert out[0] < out[1] < out[2] < out[3]


def test_metrics_percentile_rank_monotonic():
    vals = [5, 1, 9, 3, 7]
    out = MX.percentile_rank(vals)
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    ranked = [out[i] for i in order]
    assert ranked == sorted(ranked)  # 값 오름차순 = 점수 오름차순


def test_metrics_percentile_rank_edgecases():
    assert MX.percentile_rank([]) == []
    assert MX.percentile_rank([42]) == [100.0]      # 단일 → 최고
    assert MX.percentile_rank([5, 5, 5]) == [100.0, 100.0, 100.0]  # 동률


def test_metrics_minmax_scale():
    out = MX.minmax_scale([0, 5, 10])
    assert out == [0.0, 50.0, 100.0]
    assert MX.minmax_scale([7, 7]) == [50.0, 50.0]  # 상수 → 중앙


def test_metrics_cosine_identical():
    assert MX.cosine([1, 2, 3], [2, 4, 6]) == 1.0  # 방향 동일


def test_metrics_cosine_orthogonal():
    assert MX.cosine([1, 0], [0, 1]) == 0.0


def test_metrics_cosine_zero_vector():
    assert MX.cosine([0, 0], [1, 2]) == 0.0  # 0벡터 안전


def test_metrics_cosine_similar_profiles():
    """비슷한 인구 프로파일은 높은 유사도."""
    a = [10, 40, 30, 20]
    b = [12, 38, 32, 18]
    c = [40, 10, 5, 45]
    assert MX.cosine(a, b) > MX.cosine(a, c)


def test_metrics_safe_div():
    assert MX.safe_div(10, 2) == 5.0
    assert MX.safe_div(10, 0) == 0.0
    assert MX.safe_div(0, 0, default=1.0) == 1.0
