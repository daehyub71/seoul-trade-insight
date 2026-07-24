"""고객 프로파일·유사상권 → metrics/{상권}.json + area_index.json.

상권 단위로 (전 업종 합산) 성별·연령·요일·시간대 매출 구성을 만들고,
유동인구 인구통계와 유사상권 Top-N을 붙인다.
"""
from __future__ import annotations
import json

from etl import config as C
from etl.transform import metrics as MX

AGE = ["10", "20", "30", "40", "50", "60_이상"]
DAYS = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
TIMES = ["00~06", "06~11", "11~14", "14~17", "17~21", "21~24"]

_AGE_S = [f"연령대_{b}_매출_금액" for b in AGE]
_DAY_S = [f"{d}_매출_금액" for d in DAYS]
_TIME_S = [f"시간대_{t}_매출_금액" for t in TIMES]
_AGE_F = [f"연령대_{b}_유동인구_수" for b in AGE]


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _blank() -> dict:
    return {"total_sales": 0.0, "gender": [0.0, 0.0], "age": [0.0]*6,
            "weekday": [0.0]*7, "time": [0.0]*6}


def _acc(a: dict, r: dict) -> None:
    a["total_sales"] += _num(r["당월_매출_금액"])
    a["gender"][0] += _num(r.get("남성_매출_금액"))
    a["gender"][1] += _num(r.get("여성_매출_금액"))
    for i, c in enumerate(_AGE_S):
        a["age"][i] += _num(r.get(c))
    for i, c in enumerate(_DAY_S):
        a["weekday"][i] += _num(r.get(c))
    for i, c in enumerate(_TIME_S):
        a["time"][i] += _num(r.get(c))


def _intify(a: dict) -> dict:
    return {"total_sales": int(a["total_sales"]),
            "gender": [int(x) for x in a["gender"]],
            "age": [int(x) for x in a["age"]],
            "weekday": [int(x) for x in a["weekday"]],
            "time": [int(x) for x in a["time"]]}


def build_profiles(sales, flpop_map: dict, latest_q: str | None = None) -> dict:
    """상권 → 고객 프로파일(전 업종 합산). flpop_map: {ta: {gender:[m,f], age:[6]}}."""
    if latest_q is None:
        latest_q = max((r["quarter"] for r in sales), default="")
    agg: dict[str, dict] = {}
    for r in sales:
        if r["quarter"] != latest_q:
            continue
        ta = r["ta_cd"]
        a = agg.get(ta)
        if a is None:
            a = agg[ta] = {"ta_cd": ta, "ta_name": r["ta_name"],
                           "ta_type": r.get("ta_type", ""), **_blank()}
        _acc(a, r)
    for ta, a in agg.items():
        a.update(_intify(a))
        a["flpop"] = flpop_map.get(ta)
    return agg


def build_biz_profiles(sales, latest_q: str | None = None) -> dict:
    """(상권,업종) → 고객 프로파일. 반환 {ta: {biz_cd: {biz_name, ...profile}}}."""
    if latest_q is None:
        latest_q = max((r["quarter"] for r in sales), default="")
    out: dict[str, dict] = {}
    for r in sales:
        if r["quarter"] != latest_q:
            continue
        ta, biz = r["ta_cd"], r["biz_cd"]
        b = out.setdefault(ta, {}).get(biz)
        if b is None:
            b = out[ta][biz] = {"biz_name": r["biz_name"], **_blank()}
        _acc(b, r)
    for ta, bm in out.items():
        for biz, b in bm.items():
            name = b["biz_name"]
            bm[biz] = {"biz_name": name, **_intify(b)}
    return out


def _fingerprint(p: dict) -> list[float]:
    """유사도용 고객 지문: 성비(2)+연령(6)+시간(6)+요일(7) 각각 합=1 정규화."""
    def norm(v):
        s = sum(v) or 1.0
        return [x / s for x in v]
    return norm(p["gender"]) + norm(p["age"]) + norm(p["time"]) + norm(p["weekday"])


def _unit(vec: list[float]) -> list[float]:
    """L2 정규화(코사인=내적이 되도록)."""
    n = sum(x * x for x in vec) ** 0.5 or 1.0
    return [x / n for x in vec]


def similar_areas(profiles: dict, ta: str, top: int = 6, same_type: bool = False,
                  fps: dict | None = None) -> list[dict]:
    """유사상권 Top-N. fps(사전계산 단위지문) 주면 O(n)로 빠르게."""
    base = profiles.get(ta)
    if not base:
        return []
    if fps is None:
        fps = {k: _unit(_fingerprint(p)) for k, p in profiles.items()}
    bvec = fps[ta]
    scored = []
    for other, p in profiles.items():
        if other == ta or (same_type and p["ta_type"] != base["ta_type"]):
            continue
        sim = sum(a * b for a, b in zip(bvec, fps[other]))  # 단위벡터 내적=코사인
        scored.append({"ta_cd": other, "ta_name": p["ta_name"], "ta_type": p["ta_type"],
                       "sim": round(sim, 4)})
    scored.sort(key=lambda x: x["sim"], reverse=True)
    return scored[:top]


def biz_similar_map(biz_prof: dict, profiles: dict, top: int = 6) -> dict:
    """업종별 유사상권. 반환 {biz_cd: {ta_cd: [ {ta_cd,ta_name,ta_type,sim} ]}}.

    같은 업종을 가진 상권들끼리, 그 업종의 고객구성 지문으로 코사인 유사도.
    """
    by_biz_areas: dict[str, dict[str, list]] = {}
    for ta, bm in biz_prof.items():
        for biz, prof in bm.items():
            by_biz_areas.setdefault(biz, {})[ta] = _unit(_fingerprint(prof))
    out: dict[str, dict] = {}
    for biz, ta_fp in by_biz_areas.items():
        items = list(ta_fp.items())
        sims: dict[str, list] = {}
        for ta, fp in items:
            scored = [(o, sum(a * b for a, b in zip(fp, ofp)))
                      for o, ofp in items if o != ta]
            scored.sort(key=lambda x: x[1], reverse=True)
            sims[ta] = [{"ta_cd": o, "ta_name": profiles[o]["ta_name"],
                         "ta_type": profiles[o]["ta_type"], "sim": round(s, 4)}
                        for o, s in scored[:top]]
        out[biz] = sims
    return out


def _pop_map(rows, latest_q, total_c, male_c, female_c, age_cols) -> dict:
    """인구 데이터셋 → {ta: {total, gender:[m,f], age:[6]}} (최신 분기)."""
    out = {}
    for r in rows:
        if r["quarter"] != latest_q:
            continue
        out[r["ta_cd"]] = {
            "total": int(_num(r.get(total_c))),
            "gender": [int(_num(r.get(male_c))), int(_num(r.get(female_c)))],
            "age": [int(_num(r.get(c))) for c in age_cols],
        }
    return out


def build_customer(sales, flpop, ta_meta: dict, resident=None, worker=None, out_dir=None) -> dict:
    """metrics/{상권}.json (프로파일+배후인구+유사상권) 및 area_index.json 생성."""
    out_dir = out_dir or C.OUT_DIR
    latest_q = max(r["quarter"] for r in sales)

    # 배후 인구 3종: 유동인구·상주인구·직장인구 (상권 단위)
    _res_age = [f"연령대_{b}_상주인구_수" for b in AGE]
    _wrk_age = [f"연령대_{b}_직장_인구_수" for b in AGE]
    floating_map = _pop_map(flpop, latest_q, "총_유동인구_수", "남성_유동인구_수", "여성_유동인구_수", _AGE_F)
    resident_map = _pop_map(resident or [], latest_q, "총_상주인구_수", "남성_상주인구_수", "여성_상주인구_수", _res_age)
    worker_map = _pop_map(worker or [], latest_q, "총_직장_인구_수", "남성_직장_인구_수", "여성_직장_인구_수", _wrk_age)
    flpop_map = {ta: {"gender": v["gender"], "age": v["age"]} for ta, v in floating_map.items()}

    profiles = build_profiles(sales, flpop_map, latest_q)
    biz_prof = build_biz_profiles(sales, latest_q)     # (상권,업종) 프로파일
    fps = {k: _unit(_fingerprint(p)) for k, p in profiles.items()}  # 지문 사전계산

    (out_dir / "metrics").mkdir(parents=True, exist_ok=True)
    index = []
    for ta, p in profiles.items():
        meta = ta_meta.get(ta, {})
        rec = dict(p)
        rec["gu"] = meta.get("gu", "")
        rec["center"] = meta.get("center")
        rec["latest_quarter"] = latest_q
        rec["population"] = {
            "floating": floating_map.get(ta),
            "resident": resident_map.get(ta),
            "worker": worker_map.get(ta),
        }
        rec["similar"] = similar_areas(profiles, ta, top=6, fps=fps)
        # 업종별 프로파일 + 매출순 업종 목록(선택기용)
        by_biz = biz_prof.get(ta, {})
        rec["by_biz"] = by_biz
        rec["biz_list"] = sorted(
            ({"biz_cd": b, "biz_name": v["biz_name"], "total_sales": v["total_sales"]}
             for b, v in by_biz.items()),
            key=lambda x: x["total_sales"], reverse=True)
        (out_dir / "metrics" / f"{ta}.json").write_text(
            json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        index.append({"ta_cd": ta, "ta_name": p["ta_name"], "gu": rec["gu"],
                      "ta_type": p["ta_type"], "center": rec["center"]})

    index.sort(key=lambda x: x["ta_name"])
    (out_dir / "area_index.json").write_text(
        json.dumps({"latest_quarter": latest_q, "areas": index}, ensure_ascii=False),
        encoding="utf-8")

    # 업종별 유사상권 → similar_biz/{업종}.json
    (out_dir / "similar_biz").mkdir(parents=True, exist_ok=True)
    bsim = biz_similar_map(biz_prof, profiles, top=6)
    for biz, sims in bsim.items():
        (out_dir / "similar_biz" / f"{biz}.json").write_text(
            json.dumps({"biz_cd": biz, "latest_quarter": latest_q, "sims": sims},
                       ensure_ascii=False), encoding="utf-8")

    return {"metrics_files": len(index), "biz_similar_files": len(bsim),
            "latest_quarter": latest_q}
