"""ETL 전역 설정 — 경로·정규 컬럼·지표 정의·좌표계.

문서 진실의 원천: docs/SPEC.md, docs/PLAN.md.
지표 가중치는 여기서 외부화하며 최종적으로 meta.json 으로 산출된다.
"""
from __future__ import annotations
from pathlib import Path

# ---- 경로 ----------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BASE_DATA_DIR = PROJECT_ROOT.parent / "base_data"      # c:/src/base_data (프로젝트 밖 공유 원본)
OUT_DIR = PROJECT_ROOT / "web" / "public" / "data"     # 산출 아티팩트
FIXTURE_DIR = PROJECT_ROOT / "tests" / "fixtures"

RAW_ENCODING = "cp949"   # 원본 CSV 인코딩

# ---- 정규 차원 컬럼 (한글 원본 → canonical) ------------------------------
# 모든 상권 데이터셋이 공유하는 조인 키. 지표 컬럼은 한글 원본명을 유지한다.
DIM = {
    "기준_년분기_코드": "quarter",
    "상권_구분_코드": "ta_type_cd",
    "상권_구분_코드_명": "ta_type",
    "상권_코드": "ta_cd",
    "상권_코드_명": "ta_name",
}
KEY_QUARTER = "quarter"
KEY_TA = "ta_cd"

# 업종 차원(매출·점포 데이터셋 전용)
BIZ = {
    "서비스_업종_코드": "biz_cd",
    "서비스_업종_코드_명": "biz_name",
}

# ---- 데이터셋 파일명(글롭) ----------------------------------------------
# base_data/ 내 실제 파일명. 연도별 CSV는 이력, 통합 CSV는 최신 5분기.
DATASETS = {
    "sales":   "서울시*상권분석서비스(추정매출-상권)*.csv",   # 통합 + 연도별
    "store":   "서울시*상권분석서비스(점포-상권)*.csv",
    "flpop":   "서울시 상권분석서비스(길단위인구-상권).csv",  # 유동인구
    "expense": "서울시 상권분석서비스(소비-상권).csv",
    "resident":"서울시 상권분석서비스(상주인구-상권).csv",
    "worker":  "서울시 상권분석서비스(직장인구-상권).csv",
}
# 영역(좌표) SHP zip
AREA_SHP_ZIP = "서울시 상권분석서비스(영역-상권).zip"

# ---- 좌표계 -------------------------------------------------------------
CRS_SOURCE = "EPSG:5181"   # Korea 2000 / Central Belt (원본 SHP)
CRS_WGS84 = "EPSG:4326"    # 웹 지도용 위경도

# ---- 지표 스코어 가중치 (Phase 0 검증 후 조정) --------------------------
# 종합 스코어 = Σ(구성요소 × 가중치), 0~100 정규화.
SCORE_WEIGHTS = {
    "growth": 0.30,        # 성장성
    "market": 0.25,        # 시장규모(정규화)
    "competition": 0.20,   # 경쟁강도(역: 낮을수록 높은 점수)
    "fit": 0.25,           # 고객적합도
}

# ---- 상권 구분 ----------------------------------------------------------
TA_TYPES = ["골목상권", "발달상권", "전통시장", "관광특구"]
