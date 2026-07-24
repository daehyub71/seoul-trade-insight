"""트렌드 지표·시계열 → timeseries/{상권}.json.

(상권,업종)별 분기 매출·점포·폐업률 시계열과 성장·변동성·조기경보 플래그.
"""
from __future__ import annotations
import json

from etl import config as C

PPY = 4  # 분기/년


def growth_yoy(series: list[float], ppy: int = PPY) -> float | None:
    """전년 동기 대비 성장률 (최신 vs ppy분기 전). 기준 0/짧으면 None."""
    if len(series) <= ppy:
        return None
    base = series[-1 - ppy]
    if base == 0:
        return None
    return (series[-1] - base) / base


def consecutive_decline(series: list[float]) -> int:
    """마지막부터 연속 하락한 분기 수."""
    cnt = 0
    for i in range(len(series) - 1, 0, -1):
        if series[i] < series[i - 1]:
            cnt += 1
        else:
            break
    return cnt


def volatility_cv(series: list[float], window: int = 8) -> float | None:
    """최근 window분기 변동계수(표준편차/평균)."""
    s = series[-window:]
    if len(s) < 2:
        return None
    mean = sum(s) / len(s)
    if mean == 0:
        return None
    var = sum((x - mean) ** 2 for x in s) / len(s)
    return (var ** 0.5) / mean


def trend_flags(sales: list[float], store: list[float], closure: list[float]) -> list[dict]:
    """조기경보/성장 플래그. sev: good|info|warning|serious."""
    flags = []
    yoy = growth_yoy(sales)
    cd = consecutive_decline(sales)
    cv = volatility_cv(sales)
    if yoy is not None and yoy <= -0.10:
        flags.append({"type": "decline", "sev": "warning",
                      "label": f"전년比 매출 {yoy * 100:.0f}%"})
    if cd >= 3:
        flags.append({"type": "consec_decline", "sev": "serious",
                      "label": f"{cd}분기 연속 하락"})
    if closure and closure[-1] >= 15 and len(closure) >= 2 and closure[-1] > closure[-2]:
        flags.append({"type": "closure", "sev": "warning",
                      "label": f"폐업률 {closure[-1]:.0f}% 상승"})
    if cv is not None and cv >= 0.35:
        flags.append({"type": "volatile", "sev": "info",
                      "label": f"변동성 큼"})
    if yoy is not None and yoy >= 0.10 and cd == 0:
        flags.append({"type": "growth", "sev": "good",
                      "label": f"성장세 +{yoy * 100:.0f}%"})
    return flags


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def build_timeseries(sales, store, ta_meta: dict, out_dir=None) -> dict:
    """timeseries/{상권}.json 생성 — (상권,업종) 분기 시계열 + 지표·플래그."""
    out_dir = out_dir or C.OUT_DIR
    quarters = sorted({r["quarter"] for r in sales})
    qidx = {q: i for i, q in enumerate(quarters)}
    n = len(quarters)

    # (ta,biz) → 분기별 매출
    sales_ts: dict[tuple, list] = {}
    names: dict[str, str] = {}
    ta_info: dict[str, dict] = {}
    for r in sales:
        key = (r["ta_cd"], r["biz_cd"])
        arr = sales_ts.get(key)
        if arr is None:
            arr = sales_ts[key] = [0.0] * n
            names[r["biz_cd"]] = r["biz_name"]
            ta_info.setdefault(r["ta_cd"], {"ta_name": r["ta_name"], "ta_type": r.get("ta_type", "")})
        arr[qidx[r["quarter"]]] += _num(r["당월_매출_금액"])

    # (ta,biz) → 분기별 점포수·폐업률
    store_ts: dict[tuple, list] = {}
    clos_ts: dict[tuple, list] = {}
    for r in store:
        q = r["quarter"]
        if q not in qidx:
            continue
        key = (r["ta_cd"], r["biz_cd"])
        st = store_ts.setdefault(key, [0.0] * n)
        cl = clos_ts.setdefault(key, [0.0] * n)
        st[qidx[q]] += _num(r.get("전체_점포_수"))
        cl[qidx[q]] = _num(r.get("폐업_률"))

    # 상권별로 묶어 파일 작성
    by_ta: dict[str, dict] = {}
    for (ta, biz), s in sales_ts.items():
        store_arr = store_ts.get((ta, biz), [0.0] * n)
        clos_arr = clos_ts.get((ta, biz), [0.0] * n)
        rec = {
            "biz_name": names[biz],
            "sales": [int(x) for x in s],
            "store": [int(x) for x in store_arr],
            "closure": [round(x, 1) for x in clos_arr],
            "metrics": {
                "yoy": (lambda g: round(g, 4) if g is not None else None)(growth_yoy(s)),
                "cv": (lambda c: round(c, 3) if c is not None else None)(volatility_cv(s)),
                "store_delta_1y": int(store_arr[-1] - store_arr[-1 - PPY]) if n > PPY else 0,
                "flags": trend_flags(s, store_arr, clos_arr),
            },
            "total_latest": int(s[-1]),
        }
        by_ta.setdefault(ta, {})[biz] = rec

    (out_dir / "timeseries").mkdir(parents=True, exist_ok=True)
    for ta, bm in by_ta.items():
        info = ta_info.get(ta, {})
        meta = ta_meta.get(ta, {})
        biz_list = sorted(
            ({"biz_cd": b, "biz_name": v["biz_name"], "total_latest": v["total_latest"]}
             for b, v in bm.items()),
            key=lambda x: x["total_latest"], reverse=True)
        rec = {
            "ta_cd": ta, "ta_name": info.get("ta_name", ""),
            "ta_type": info.get("ta_type", ""), "gu": meta.get("gu", ""),
            "quarters": quarters, "by_biz": bm, "biz_list": biz_list,
        }
        (out_dir / "timeseries" / f"{ta}.json").write_text(
            json.dumps(rec, ensure_ascii=False), encoding="utf-8")

    return {"timeseries_files": len(by_ta), "quarters": n}
