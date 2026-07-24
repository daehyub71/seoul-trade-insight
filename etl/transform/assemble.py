"""실데이터 집계 → 입지 스코어 아티팩트.

산출:
  scores/{업종코드}.json  업종별 전 상권 랭킹(구성요소 포함)
  biz_index.json          업종 목록(코드·명·상권수)
"""
from __future__ import annotations
import json

from etl import config as C
from etl.transform import scoring as S

AGE = ["10", "20", "30", "40", "50", "60_이상"]
_SALES_AGE = [f"연령대_{b}_매출_금액" for b in AGE]
_FLPOP_AGE = [f"연령대_{b}_유동인구_수" for b in AGE]


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _vec(row, cols):
    return [_num(row.get(c)) for c in cols]


def build_scores(sales, store, flpop, ta_meta: dict, out_dir=None) -> dict:
    """sales/store/flpop(list[dict])와 상권메타로 업종별 스코어 파일 생성.

    ta_meta: {ta_cd: {"name":.., "gu":.., "center":[lon,lat]}}
    """
    out_dir = out_dir or C.OUT_DIR
    latest_q = max(r["quarter"] for r in sales)

    # 상권 → 상권구분(골목/발달/전통시장/관광특구)
    ta_type: dict[str, str] = {}

    # 업종별 (상권 → 이력·최신·연령벡터)
    biz_area: dict[str, dict[str, dict]] = {}
    biz_name: dict[str, str] = {}
    for r in sales:
        b, ta, q = r["biz_cd"], r["ta_cd"], r["quarter"]
        biz_name.setdefault(b, r["biz_name"])
        ta_type.setdefault(ta, r["ta_type"])
        a = biz_area.setdefault(b, {}).setdefault(ta, {"hist": {}, "age": [0.0] * 6})
        a["hist"][q] = _num(r["당월_매출_금액"])
        if q == latest_q:
            a["age"] = _vec(r, _SALES_AGE)

    # 점포(최신 분기): (업종,상권) → 점포수·폐업률
    store_map: dict[tuple, dict] = {}
    for r in store:
        if r["quarter"] != latest_q:
            continue
        store_map[(r["biz_cd"], r["ta_cd"])] = {
            "count": _num(r.get("전체_점포_수")),
            "closure": _num(r.get("폐업_률")),
        }

    # 유동인구(최신): 상권 → 연령 프로파일
    flpop_age: dict[str, list] = {}
    for r in flpop:
        if r["quarter"] == latest_q:
            flpop_age[r["ta_cd"]] = _vec(r, _FLPOP_AGE)

    (out_dir / "scores").mkdir(parents=True, exist_ok=True)
    index = []

    for b, areas_map in biz_area.items():
        areas = [ta for ta, a in areas_map.items() if latest_q in a["hist"]]
        if not areas:
            continue
        latest_amt, histories, store_counts, closures, area_vecs = [], [], [], [], []
        typical = [0.0] * 6
        for ta in areas:
            a = areas_map[ta]
            latest_amt.append(a["hist"][latest_q])
            histories.append([a["hist"][q] for q in sorted(a["hist"])])
            sm = store_map.get((b, ta), {})
            store_counts.append(sm.get("count", 0.0))
            closures.append(sm.get("closure", 0.0))
            area_vecs.append(flpop_age.get(ta, [0.0] * 6))
            typical = [t + x for t, x in zip(typical, a["age"])]

        comps = {
            "growth": S.growth_score(histories),
            "market": S.market_score(latest_amt),
            "competition": S.competition_score(store_counts, closures),
            "fit": S.fit_score(area_vecs, typical),
        }
        total = S.composite(comps, C.SCORE_WEIGHTS)

        ranked = sorted((
            {
                "ta_cd": ta,
                "ta_name": ta_meta.get(ta, {}).get("name", ""),
                "gu": ta_meta.get(ta, {}).get("gu", ""),
                "ta_type": ta_type.get(ta, ""),
                "center": ta_meta.get(ta, {}).get("center"),
                "score": total[i],
                "components": {k: comps[k][i] for k in comps},
                "sales_amt": int(latest_amt[i]),
                "store_count": int(store_counts[i]),
            }
            for i, ta in enumerate(areas)
        ), key=lambda x: x["score"], reverse=True)

        (out_dir / "scores" / f"{b}.json").write_text(
            json.dumps({"biz_cd": b, "biz_name": biz_name[b],
                        "latest_quarter": latest_q, "count": len(ranked),
                        "areas": ranked}, ensure_ascii=False), encoding="utf-8")
        index.append({"biz_cd": b, "biz_name": biz_name[b], "area_count": len(ranked)})

    index.sort(key=lambda x: x["biz_name"])
    (out_dir / "biz_index.json").write_text(
        json.dumps({"latest_quarter": latest_q, "biz": index}, ensure_ascii=False),
        encoding="utf-8")
    return {"biz_files": len(index), "latest_quarter": latest_q}
