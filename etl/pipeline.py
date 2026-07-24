"""Phase 0 파이프라인 오케스트레이션 → web/public/data 아티팩트.

산출:
  - trade_areas.geojson : 상권 영역(재투영) + 중심점
  - meta.json           : 지표 정의·커버리지·한계 고지

실행:  PYTHONUTF8=1 PYTHONPATH=. .venv/Scripts/python.exe -m etl.pipeline
"""
from __future__ import annotations
import json

from etl import config as C
from etl import meta as M
from etl.loaders import csv_loader as L
from etl.geo import area as G
from etl.transform import join as J
from etl.transform import assemble as A
from etl.transform import customer as CU
from etl.transform import trend as TR


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def run() -> dict:
    C.OUT_DIR.mkdir(parents=True, exist_ok=True)

    # --- 0-D 좌표: trade_areas.geojson ---
    fc = G.build_geojson(out_path=C.OUT_DIR / "trade_areas.geojson")
    area_ta = {f["properties"]["ta_cd"] for f in fc["features"]}
    print(f"[geo] trade_areas.geojson · 상권 {len(fc['features'])}개")

    # --- 매출 전체 병합 (분기 범위·상권/업종 수) ---
    sales = L.load_sales()  # base_data 전체 글롭
    quarters = sorted({r["quarter"] for r in sales})
    sales_ta = J.distinct(sales)
    biz = {r["biz_cd"] for r in sales}
    print(f"[sales] {len(sales):,}행 · 분기 {quarters[0]}~{quarters[-1]} · 상권 {len(sales_ta)} · 업종 {len(biz)}")

    # --- 0-C 커버리지 ---
    store = L.load_store()
    resident = L.load_population(C.BASE_DATA_DIR / C.DATASETS["resident"])
    worker = L.load_population(C.BASE_DATA_DIR / C.DATASETS["worker"])
    flpop = L.load_population(C.BASE_DATA_DIR / C.DATASETS["flpop"])
    expense = L.load_population(C.BASE_DATA_DIR / C.DATASETS["expense"])
    report = J.join_report(sales_ta, {
        "area": area_ta,
        "store": J.distinct(store),
        "resident": J.distinct(resident),
        "worker": J.distinct(worker),
        "flpop": J.distinct(flpop),
        "expense": J.distinct(expense),
    })
    coverage = {k: v["base_cov_pct"] for k, v in report["datasets"].items()}
    print("[coverage] " + " · ".join(f"{k} {p}%" for k, p in coverage.items()))

    # --- 0-E meta.json ---
    stats = {
        "quarter_range": [quarters[0], quarters[-1]],
        "latest_quarter": quarters[-1],
        "counts": {"trade_areas": len(sales_ta), "areas_with_geometry": len(area_ta),
                   "biz_types": len(biz), "quarters": len(quarters), "sales_rows": len(sales)},
        "coverage": coverage,
    }
    meta = M.build_meta(stats)
    (C.OUT_DIR / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[meta] meta.json 저장 · 최신분기 {stats['latest_quarter']}")

    # --- 1-A 입지 스코어: scores/{업종}.json ---
    ta_meta = {f["properties"]["ta_cd"]: {
        "name": f["properties"]["ta_name"],
        "gu": f["properties"]["gu"],
        "center": f["properties"]["center"],
    } for f in fc["features"]}
    res = A.build_scores(sales, store, flpop, ta_meta)
    print(f"[scores] 업종 {res['biz_files']}개 랭킹 파일 · biz_index.json")

    # --- Phase 2 고객 프로파일: metrics/{상권}.json + area_index.json ---
    cres = CU.build_customer(sales, flpop, ta_meta, resident=resident, worker=worker)
    print(f"[customer] 상권 {cres['metrics_files']}개 프로파일(+배후인구) · area_index.json")

    # --- Phase 3 트렌드: timeseries/{상권}.json ---
    tres = TR.build_timeseries(sales, store, ta_meta)
    print(f"[trend] 상권 {tres['timeseries_files']}개 시계열 · {tres['quarters']}분기")
    return meta


if __name__ == "__main__":
    run()
