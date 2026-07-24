"""지표 정의·데이터 한계 — meta.json 의 원천.

Phase 0 데이터 검증 결과를 반영한다. web/public/data/meta.json 으로 산출되어
UI 고지·방법론 페이지의 진실의 원천이 된다.
"""
from __future__ import annotations

# Phase 0 검증으로 확정된 지표 정의
METRIC_DEFS = {
    "period_unit": {
        "field": "당월_매출_금액",
        "정의": "해당 분기(기준_년분기_코드) 행의 추정 매출 총액",
        "검증": "주중+주말·요일합·시간대합이 당월매출과 0.000% 일치 → 행 기간 전체의 총액임을 확인. 행=1개 분기이므로 분기 단위로 취급.",
        "단위": "원(KRW)",
    },
    "demographic_gap": {
        "정의": "성별·연령대 분해축은 총매출과 약 5.75% 차이(미귀속분)",
        "검증": "남+여 합, 연령대 합이 당월매출 대비 평균 5.75% 낮음(동일 비율) → 인구통계 미상 거래 존재.",
        "적용": "성·연령 구성은 '구성비'로만 사용하고 절대액 합산에 쓰지 않는다.",
    },
    "quarter_code": {
        "field": "기준_년분기_코드",
        "형식": "YYYYQ 5자리 (예: 20261 = 2026년 1분기). 월(YYYYMM) 아님.",
    },
}

# 스코어 원칙
SCORE_PRINCIPLES = {
    "정규화": "절대 매출 랭킹 금지. 건당매출·성장률·분위수 정규화로 상대 비교.",
    "근거_병기": "모든 스코어에 구성요소 값을 노출한다.",
    "가중치": "growth 0.30 / market 0.25 / competition 0.20 / fit 0.25 (조정 가능).",
}

# 데이터 한계 (UI 상시 고지)
LIMITATIONS = [
    "추정치이며 신용/체크카드 매출 기반 — 현금·비카드 비중이 높은 업종은 과소 추정될 수 있습니다.",
    "분기 단위 데이터로 실시간성이 없습니다(최신 분기까지 약 1분기 지연 발행).",
    "성별·연령 구성에는 인구통계 미상 거래(약 6%)가 제외돼 있어 구성비로만 해석해야 합니다.",
    "매출 절대액은 상권·업종 규모에 좌우되므로 순위는 정규화 지표로만 비교합니다.",
    "요일·시간대는 각각의 주변합만 제공되어 요일×시간 결합분포(교차표)는 원자료에 없습니다. "
    "고객 렌즈의 히트맵은 두 주변분포의 곱으로 만든 '추정'이며, 실측은 시간대별·요일별 막대(주변분포)입니다.",
    "임대료·수익성 지표는 상권코드로 조인 가능한 무료 데이터가 없어 미포함입니다(입지 스코어는 매출·성장·경쟁·적합 기반).",
]

DATA_SOURCE = {
    "name": "서울 열린데이터광장 상권분석서비스",
    "url": "https://data.seoul.go.kr",
    "crs_source": "EPSG:5181 (Korea 2000 Central Belt)",
    "crs_web": "EPSG:4326 (WGS84)",
}


def build_meta(stats: dict) -> dict:
    """계산된 통계(stats)를 저작 메타와 병합해 meta.json 딕셔너리 생성."""
    return {
        "generated_quarter_range": stats.get("quarter_range"),
        "latest_quarter": stats.get("latest_quarter"),
        "counts": stats.get("counts"),
        "coverage": stats.get("coverage"),
        "metric_defs": METRIC_DEFS,
        "score_principles": SCORE_PRINCIPLES,
        "limitations": LIMITATIONS,
        "data_source": DATA_SOURCE,
    }
