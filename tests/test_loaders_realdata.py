"""실제 base_data 파일에 대한 스모크 테스트 (로컬 파일 존재 시에만).

외부 호출은 없으나 대용량 원본에 의존하므로, 파일이 없으면 skip.
"""
from __future__ import annotations
import pytest
from etl.loaders import csv_loader as L
from etl import config as C

_sales = C.BASE_DATA_DIR / "서울시 상권분석서비스(추정매출-상권)_2024년.csv"
_resident = C.BASE_DATA_DIR / "서울시 상권분석서비스(상주인구-상권).csv"


@pytest.mark.skipif(not _sales.exists(), reason="원본 매출 파일 없음")
def test_realdata_sales_2024_schema():
    rows = L.read_dim_csv(_sales)
    assert len(rows) > 50_000
    cols = rows[0].keys()
    for c in ["quarter", "ta_cd", "ta_name", "biz_cd", "biz_name", "당월_매출_금액"]:
        assert c in cols
    # 2024 파일은 4분기 모두 포함
    assert {r["quarter"] for r in rows} == {"20241", "20242", "20243", "20244"}
    # 알려진 상권/업종 존재
    assert "한식음식점" in {r["biz_name"] for r in rows}


@pytest.mark.skipif(not _resident.exists(), reason="원본 상주인구 파일 없음")
def test_realdata_resident_schema():
    rows = L.load_population(_resident)
    assert len(rows) > 1_000
    assert "총_상주인구_수" in rows[0].keys()
    assert "biz_cd" not in rows[0].keys()
