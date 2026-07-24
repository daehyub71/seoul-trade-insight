"""고객 프로파일·유사상권 TDD."""
from __future__ import annotations
from etl.transform import customer as CU


def _sales_row(ta, biz, amt, m, f, ages, days, times):
    r = {"quarter": "20261", "ta_cd": ta, "ta_name": ta, "ta_type": "골목상권",
         "biz_cd": biz, "biz_name": biz, "당월_매출_금액": str(amt),
         "남성_매출_금액": str(m), "여성_매출_금액": str(f)}
    for b, v in zip(["10", "20", "30", "40", "50", "60_이상"], ages):
        r[f"연령대_{b}_매출_금액"] = str(v)
    for d, v in zip(["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"], days):
        r[f"{d}_매출_금액"] = str(v)
    for t, v in zip(["00~06", "06~11", "11~14", "14~17", "17~21", "21~24"], times):
        r[f"시간대_{t}_매출_금액"] = str(v)
    return r


def test_customer_aggregates_across_biz():
    """한 상권의 여러 업종 매출이 성·연령·요일·시간대별로 합산된다."""
    rows = [
        _sales_row("A1", "b1", 100, 60, 40, [1, 2, 3, 4, 5, 6], [1]*7, [1]*6),
        _sales_row("A1", "b2", 100, 40, 60, [1, 2, 3, 4, 5, 6], [1]*7, [1]*6),
    ]
    prof = CU.build_profiles(rows, {})
    p = prof["A1"]
    assert p["gender"] == [100, 100]          # 남 60+40, 여 40+60
    assert p["age"][0] == 2                    # 10대 1+1
    assert p["total_sales"] == 200


def test_customer_similarity_identical_and_diff():
    rows = [
        _sales_row("A1", "b", 100, 50, 50, [10, 20, 30, 20, 10, 10], [1]*7, [1]*6),
        _sales_row("A2", "b", 100, 50, 50, [10, 20, 30, 20, 10, 10], [1]*7, [1]*6),  # A1과 동일
        _sales_row("A3", "b", 100, 90, 10, [50, 5, 5, 5, 5, 30], [1]*7, [1]*6),      # 매우 다름
    ]
    prof = CU.build_profiles(rows, {})
    sim = CU.similar_areas(prof, "A1", top=2)
    assert sim[0]["ta_cd"] == "A2"             # 가장 닮은 곳
    assert sim[0]["sim"] > sim[-1]["sim"]


def test_customer_biz_profiles():
    """업종별 고객 프로파일이 (상권,업종) 단위로 분리된다."""
    rows = [
        _sales_row("A1", "카페", 100, 30, 70, [1]*6, [1]*7, [0, 0, 5, 0, 0, 0]),   # 낮 카페
        _sales_row("A1", "주점", 200, 60, 40, [1]*6, [1]*7, [0, 0, 0, 0, 5, 5]),   # 밤 주점
    ]
    bp = CU.build_biz_profiles(rows)
    assert set(bp["A1"].keys()) == {"카페", "주점"}
    assert bp["A1"]["카페"]["total_sales"] == 100
    assert bp["A1"]["주점"]["gender"] == [60, 40]
    # 카페는 낮(11-14), 주점은 밤(17-24) 시간대에 매출 집중
    assert bp["A1"]["카페"]["time"][2] > bp["A1"]["카페"]["time"][4]
    assert bp["A1"]["주점"]["time"][4] > bp["A1"]["주점"]["time"][2]


def test_customer_biz_similar():
    """업종별 유사상권 — 같은 업종 내에서 고객구성 유사도 순위."""
    rows = [
        _sales_row("A1", "카페", 100, 50, 50, [10, 20, 30, 20, 10, 10], [1]*7, [1]*6),
        _sales_row("A2", "카페", 100, 50, 50, [10, 20, 30, 20, 10, 10], [1]*7, [1]*6),  # A1 동일
        _sales_row("A3", "카페", 100, 95, 5, [60, 5, 5, 5, 5, 20], [1]*7, [1]*6),        # 다름
        _sales_row("A1", "주점", 100, 50, 50, [1]*6, [1]*7, [1]*6),                       # 다른 업종
    ]
    bp = CU.build_biz_profiles(rows)
    prof = CU.build_profiles(rows, {})
    bsim = CU.biz_similar_map(bp, prof, top=2)
    # 카페 업종에서 A1의 가장 닮은 곳은 A2
    assert bsim["카페"]["A1"][0]["ta_cd"] == "A2"
    # 주점은 A1만 있어 유사 상권 없음
    assert bsim["주점"]["A1"] == []
