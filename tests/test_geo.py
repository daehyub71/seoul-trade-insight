"""지오 TDD — 좌표 재투영, 상권 SHP 읽기."""
from __future__ import annotations
import pytest
from etl.geo import area as G
from etl import config as C

_zip = C.BASE_DATA_DIR / C.AREA_SHP_ZIP


def test_geo_reproject_5181_to_wgs84():
    """알려진 상권 중심(황학동벼룩시장) TM 좌표 → 서울 중구 위경도."""
    lon, lat = G.reproject(201642, 452260)
    assert 126.9 < lon < 127.1
    assert 37.5 < lat < 37.6
    # 정밀도: 중구 황학동 ≈ (127.019, 37.570)
    assert abs(lon - 127.019) < 0.005
    assert abs(lat - 37.570) < 0.005


@pytest.mark.skipif(not _zip.exists(), reason="영역-상권 SHP zip 없음")
def test_geo_read_area_features_realdata():
    feats = G.read_area_features(_zip)
    assert len(feats) > 1_000
    f0 = feats[0]
    assert f0["geometry"]["type"] == "Polygon"
    p = f0["properties"]
    assert p["ta_cd"].isdigit()
    assert p["ta_name"]  # 한글 상권명 보존
    # 중심점이 서울 대략 bbox 안
    lon, lat = p["center"]
    assert 126.7 < lon < 127.3 and 37.4 < lat < 37.75


@pytest.mark.skipif(not _zip.exists(), reason="영역-상권 SHP zip 없음")
def test_geo_all_centers_within_seoul():
    feats = G.read_area_features(_zip)
    bad = [f["properties"]["ta_cd"] for f in feats
           if not (126.6 < f["properties"]["center"][0] < 127.35
                   and 37.38 < f["properties"]["center"][1] < 37.75)]
    # 서울 bbox 밖 중심점은 거의 없어야 함 (재투영 오류 탐지)
    assert len(bad) < len(feats) * 0.02, f"bbox 밖 상권 과다: {bad[:10]}"


def test_geo_rdp_reduces_points():
    """RDP 단순화가 점 수를 줄이고 폐곡선을 유지한다."""
    from etl.geo.area import _simplify_ring
    # 지그재그가 거의 직선인 링
    # 사각형 각 변에 거의 직선상의 여분 점 → 단순화되어야 함
    ring = [(0,0),(0.5,0.00001),(1,0),(1,1),(0,1),(0,0)]
    out = _simplify_ring(ring, 0.001)
    assert len(out) < len(ring)
    assert out[0] == out[-1]  # 닫힘 유지
