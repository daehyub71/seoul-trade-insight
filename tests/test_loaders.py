"""로더 TDD — cp949 디코드, 정규 컬럼 매핑, 분기 병합·dedup (순수 파이썬)."""
from __future__ import annotations
from etl.loaders import csv_loader as L


def _cols(rows):
    return list(rows[0].keys())


def test_loaders_cp949_decode(sales_files):
    """cp949 CSV를 깨짐 없이 읽고 한글 값이 보존된다."""
    rows = L.read_dim_csv(sales_files[0])
    assert "이북5도청사" in {r["ta_name"] for r in rows}
    assert "커피-음료" in {r["biz_name"] for r in rows}


def test_loaders_dim_rename(sales_files):
    """핵심 차원 컬럼이 canonical 이름으로 매핑된다."""
    rows = L.read_dim_csv(sales_files[0])
    cols = _cols(rows)
    for col in ["quarter", "ta_type_cd", "ta_type", "ta_cd", "ta_name", "biz_cd", "biz_name"]:
        assert col in cols, f"missing canonical column: {col}"
    assert "당월_매출_금액" in cols  # 지표 컬럼은 한글 원본명 유지


def test_loaders_missing_dim_raises(tmp_path):
    """필수 차원 컬럼이 없으면 명확히 실패한다."""
    from tests.conftest import write_cp949_csv
    bad = write_cp949_csv(tmp_path / "bad.csv", ["엉뚱_컬럼"], [["x"]])
    try:
        L.read_dim_csv(bad)
    except (KeyError, ValueError):
        return
    raise AssertionError("필수 차원 컬럼 누락 시 예외가 발생해야 한다")


def test_loaders_sales_merge_quarters(sales_files):
    """여러 파일을 병합해 전 분기가 나오고, 분기순 정렬된다."""
    rows = L.load_sales(sales_files)
    quarters = sorted({r["quarter"] for r in rows})
    assert quarters == ["20241", "20242", "20251"]


def test_loaders_sales_dedup_keep_last(sales_files):
    """(분기,상권,업종) 중복 시 통합본(최신)이 이긴다 — keep last."""
    rows = L.load_sales(sales_files)
    dup = [r for r in rows if r["quarter"] == "20242" and r["ta_cd"] == "3110001"
           and r["biz_cd"] == "CS100001"]
    assert len(dup) == 1
    assert int(dup[0]["당월_매출_금액"]) == 9999  # 통합본 값


def test_loaders_sales_quarter_is_str(sales_files):
    """분기 코드는 문자열(선행 0/코드 성격 보존)."""
    rows = L.load_sales(sales_files)
    assert all(isinstance(r["quarter"], str) for r in rows)


def test_loaders_sales_sorted_by_quarter(sales_files):
    """분기 오름차순 정렬 보장."""
    rows = L.load_sales(sales_files)
    qs = [r["quarter"] for r in rows]
    assert qs == sorted(qs)


def test_loaders_population_single_file(resident_file):
    """단일 파일 인구 데이터셋: (분기,상권) 단위, 업종 차원 없음."""
    rows = L.load_population(resident_file)
    assert {r["ta_cd"] for r in rows} == {"3110001", "3110002"}
    assert "총_상주인구_수" in _cols(rows)
    assert "biz_cd" not in _cols(rows)


def test_loaders_utf8_encoding(tmp_path):
    """zip 추출 파일 등 UTF-8(BOM) CSV도 자동 감지해 읽는다."""
    import csv
    p = tmp_path / "점포_utf8.csv"
    with open(p, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["기준_년분기_코드", "상권_구분_코드", "상권_구분_코드_명",
                    "상권_코드", "상권_코드_명", "서비스_업종_코드", "서비스_업종_코드_명", "전체_점포_수"])
        w.writerow(["20261", "A", "골목상권", "3110001", "이북5도청사", "CS100001", "한식음식점", "12"])
    rows = L.read_dim_csv(p)
    assert rows[0]["ta_name"] == "이북5도청사"
    assert rows[0]["전체_점포_수"] == "12"


def test_loaders_english_header(tmp_path):
    """zip 추출 점포 파일의 영문 소문자 헤더도 canonical로 매핑된다."""
    from tests.conftest import write_cp949_csv
    p = write_cp949_csv(tmp_path / "점포_en.csv",
        ["stdr_yyqu_cd", "trdar_se_cd", "trdar_se_cd_nm", "trdar_cd", "trdar_cd_nm",
         "svc_induty_cd", "svc_induty_cd_nm", "stor_co"],
        [["20261", "A", "골목상권", "3110001", "이북5도청사", "CS100001", "한식음식점", "12"]])
    rows = L.read_dim_csv(p)
    assert rows[0]["ta_cd"] == "3110001"
    assert rows[0]["ta_name"] == "이북5도청사"
    assert rows[0]["biz_cd"] == "CS100001"
