"""조인 검증 TDD — 상권_코드 정합성·커버리지 리포트."""
from __future__ import annotations
from etl.loaders import csv_loader as L
from etl.transform import join as J


def test_join_distinct_ta(sales_files):
    rows = L.load_sales(sales_files)
    assert J.distinct(rows) == {"3110001", "3110002"}


def test_join_coverage_symmetric_diff():
    base = {"3110001", "3110002"}      # 매출
    other = {"3110001", "3110099"}     # 영역(좌표)
    cov = J.coverage(base, other)
    assert cov["both"] == 1
    assert cov["base_only"] == ["3110002"]   # 좌표 없는 상권
    assert cov["other_only"] == ["3110099"]  # 매출 없는 상권
    assert cov["base_cov_pct"] == 50.0


def test_join_report_relative_to_sales(sales_files, resident_file):
    sales = L.load_sales(sales_files)
    resident = L.load_population(resident_file)
    report = J.join_report(base=J.distinct(sales),
                           datasets={"resident": J.distinct(resident)})
    assert report["base_count"] == 2
    assert report["datasets"]["resident"]["both"] == 2
    assert report["datasets"]["resident"]["base_cov_pct"] == 100.0


# --- 실데이터 커버리지 게이트 (파일 존재 시) ---
import pytest
from etl.geo import area as G
from etl import config as C

_sales = C.BASE_DATA_DIR / "서울시 상권분석서비스(추정매출-상권)_2024년.csv"
_areazip = C.BASE_DATA_DIR / C.AREA_SHP_ZIP


@pytest.mark.skipif(not (_sales.exists() and _areazip.exists()), reason="원본 없음")
def test_join_realdata_area_full_coverage():
    """매출 상권 전부가 좌표(영역)를 가진다 — 지도의 전제."""
    sales_ta = J.distinct(L.read_dim_csv(_sales))
    area_ta = {f["properties"]["ta_cd"] for f in G.read_area_features(_areazip)}
    cov = J.coverage(sales_ta, area_ta)
    assert cov["base_cov_pct"] == 100.0, f"좌표 없는 매출 상권: {cov['base_only'][:10]}"
