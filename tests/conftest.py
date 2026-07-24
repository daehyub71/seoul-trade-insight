"""테스트 하네스 — cp949 소형 fixture를 tmp_path에 생성.

원본 대용량 파일에 의존하지 않는 결정론적 단위 테스트를 위해,
실제 컬럼명(한글)을 그대로 쓰는 소형 CSV를 즉석 생성한다.
"""
from __future__ import annotations
import csv
from pathlib import Path
import pytest


def write_cp949_csv(path: Path, header: list[str], rows: list[list]) -> Path:
    """cp949 인코딩 CSV 작성 (원본과 동일 인코딩)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="cp949", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    return path


# 매출 데이터셋의 축약 헤더 (실제 컬럼명 사용, 지표는 일부만)
SALES_HEADER = [
    "기준_년분기_코드", "상권_구분_코드", "상권_구분_코드_명", "상권_코드", "상권_코드_명",
    "서비스_업종_코드", "서비스_업종_코드_명",
    "당월_매출_금액", "당월_매출_건수", "남성_매출_금액", "여성_매출_금액",
]

STORE_HEADER = [
    "기준_년분기_코드", "상권_구분_코드", "상권_구분_코드_명", "상권_코드", "상권_코드_명",
    "서비스_업종_코드", "서비스_업종_코드_명",
    "전체_점포_수", "개업_점포_수", "폐업_점포_수",
]

RESIDENT_HEADER = [
    "기준_년분기_코드", "상권_구분_코드", "상권_구분_코드_명", "상권_코드", "상권_코드_명",
    "총_상주인구_수", "남성_상주인구_수", "여성_상주인구_수",
]


def _sales_row(q, tacd, taname, bizcd, bizname, amt, cnt):
    return [q, "A", "골목상권", tacd, taname, bizcd, bizname, amt, cnt,
            int(amt * 0.55), int(amt * 0.45)]


@pytest.fixture
def sales_files(tmp_path):
    """2개 파일(연도별 이력 + 통합). 한 분기(20251)가 겹쳐 dedup 검증 가능."""
    f2024 = write_cp949_csv(
        tmp_path / "매출_2024.csv", SALES_HEADER,
        [
            _sales_row("20241", "3110001", "이북5도청사", "CS100001", "한식음식점", 1000, 10),
            _sales_row("20242", "3110001", "이북5도청사", "CS100001", "한식음식점", 1100, 11),
            _sales_row("20241", "3110002", "연남동", "CS100010", "커피-음료", 2000, 40),
        ],
    )
    f_recent = write_cp949_csv(
        tmp_path / "매출_통합.csv", SALES_HEADER,
        [
            # 20251 신규
            _sales_row("20251", "3110001", "이북5도청사", "CS100001", "한식음식점", 1200, 12),
            # 20242 중복(값이 다른 갱신본) — dedup 시 이 행이 이겨야 함(keep last)
            _sales_row("20242", "3110001", "이북5도청사", "CS100001", "한식음식점", 9999, 99),
        ],
    )
    return [f2024, f_recent]


@pytest.fixture
def resident_file(tmp_path):
    return write_cp949_csv(
        tmp_path / "상주인구.csv", RESIDENT_HEADER,
        [
            ["20261", "A", "골목상권", "3110001", "이북5도청사", 500, 240, 260],
            ["20261", "A", "골목상권", "3110002", "연남동", 800, 380, 420],
        ],
    )
