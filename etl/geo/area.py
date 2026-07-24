"""상권 영역(SHP) → 재투영 → GeoJSON.

원본: base_data/서울시 상권분석서비스(영역-상권).zip (EPSG:5181, cp949 DBF).
pyshp(순수 파이썬)로 zip 내부 SHP를 읽고 pyproj로 WGS84 재투영한다.
"""
from __future__ import annotations
import io
import json
import zipfile
from pathlib import Path

import shapefile  # pyshp
from pyproj import Transformer

from etl import config as C

_transformer = Transformer.from_crs(C.CRS_SOURCE, C.CRS_WGS84, always_xy=True)

# DBF 필드명 — dBASE 10자 제한으로 잘려 있음에 유의 (영역-상권 = TbgisTrdarRelm)
F_TA_CD = "TRDAR_CD"
F_TA_NM = "TRDAR_CD_N"    # TRDAR_CD_NM 잘림
F_GU = "SIGNGU_CD_"      # SIGNGU_CD_NM 잘림
F_DONG = "ADSTRD_CD_"    # ADSTRD_CD_NM 잘림
F_AREA = "RELM_AR"
F_X = "XCNTS_VALU"       # 중심 X (EPSG:5181)
F_Y = "YDNTS_VALU"       # 중심 Y


def reproject(x: float, y: float) -> tuple[float, float]:
    """EPSG:5181(TM) → WGS84 (lon, lat)."""
    lon, lat = _transformer.transform(x, y)
    return round(lon, 6), round(lat, 6)


def _open_reader(zip_path: Path) -> shapefile.Reader:
    """zip 내부의 .shp/.dbf/.shx를 찾아 pyshp Reader 생성 (DBF는 cp949)."""
    zf = zipfile.ZipFile(zip_path)
    members = {Path(n).suffix.lower(): n for n in zf.namelist()}
    shp = io.BytesIO(zf.read(members[".shp"]))
    dbf = io.BytesIO(zf.read(members[".dbf"]))
    shx = io.BytesIO(zf.read(members[".shx"])) if ".shx" in members else None
    # 영역-상권 SHP의 DBF는 UTF-8 (.cpg = "UTF-8"). 매출 CSV(cp949)와 다름에 유의.
    return shapefile.Reader(shp=shp, dbf=dbf, shx=shx, encoding="utf-8")


def _rdp(points: list[tuple[float, float]], eps: float) -> list[tuple[float, float]]:
    """Ramer–Douglas–Peucker 폴리라인 단순화 (경위도 근사, eps=도 단위)."""
    if len(points) < 3:
        return points
    # 시작~끝 직선에서 가장 먼 점
    x1, y1 = points[0]
    x2, y2 = points[-1]
    dx, dy = x2 - x1, y2 - y1
    norm = (dx * dx + dy * dy) ** 0.5 or 1e-12
    dmax, idx = 0.0, 0
    for i in range(1, len(points) - 1):
        px, py = points[i]
        d = abs(dy * px - dx * py + x2 * y1 - y2 * x1) / norm
        if d > dmax:
            dmax, idx = d, i
    if dmax > eps:
        left = _rdp(points[:idx + 1], eps)
        right = _rdp(points[idx:], eps)
        return left[:-1] + right
    return [points[0], points[-1]]


def _simplify_ring(ring: list[tuple[float, float]], eps: float) -> list[tuple[float, float]]:
    """폐곡선 단순화 후 5자리 반올림. 닫힘 유지, 형태 보존.

    닫힌 링(첫=끝)은 RDP가 퇴화하므로 닫는 점을 떼고 열린 경로로 단순화 후 재닫음.
    """
    if len(ring) <= 4:
        core = ring
    else:
        core = ring[:-1] if ring[0] == ring[-1] else ring[:]
        core = _rdp(core, eps)
        if len(core) < 3:  # 과단순화 방지 폴백
            src = ring[:-1] if ring[0] == ring[-1] else ring
            core = src[:: max(1, len(src) // 8)]
    out = [(round(x, 5), round(y, 5)) for x, y in core]
    if out[0] != out[-1]:
        out.append(out[0])
    return out


def _centroid(rings_wgs: list[list[tuple[float, float]]]) -> tuple[float, float]:
    """외곽 링 정점 평균 (지도 마커용 근사 중심점)."""
    pts = rings_wgs[0]
    n = len(pts)
    return round(sum(p[0] for p in pts) / n, 6), round(sum(p[1] for p in pts) / n, 6)


def read_area_features(zip_path: Path | None = None, simplify_eps: float = 0.0) -> list[dict]:
    """상권 영역을 재투영된 GeoJSON Feature 리스트로 반환.

    simplify_eps>0 이면 폴리곤을 RDP로 단순화(도 단위, ~0.0001≈11m).
    """
    zip_path = zip_path or (C.BASE_DATA_DIR / C.AREA_SHP_ZIP)
    r = _open_reader(zip_path)
    fields = [f[0] for f in r.fields[1:]]  # skip DeletionFlag
    feats = []
    for sr in r.iterShapeRecords():
        rec = dict(zip(fields, sr.record))
        shape = sr.shape
        # 폴리곤 파트 분해 → 각 링 재투영
        pts = shape.points
        parts = list(shape.parts) + [len(pts)]
        rings = []
        for i in range(len(parts) - 1):
            ring = [reproject(x, y) for x, y in pts[parts[i]:parts[i + 1]]]
            if simplify_eps > 0:
                ring = _simplify_ring(ring, simplify_eps)
            rings.append(ring)
        if not rings:
            continue
        # 중심점: SHP 제공 좌표(XCNTS/YDNTS) 우선, 없으면 폴리곤 정점 평균
        if rec.get(F_X) and rec.get(F_Y):
            lon, lat = reproject(rec[F_X], rec[F_Y])
        else:
            lon, lat = _centroid(rings)
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": rings},
            "properties": {
                "ta_cd": str(rec.get(F_TA_CD, "")).strip(),
                "ta_name": str(rec.get(F_TA_NM, "")).strip(),
                "gu": str(rec.get(F_GU, "")).strip(),
                "dong": str(rec.get(F_DONG, "")).strip(),
                "area_m2": rec.get(F_AREA),
                "center": [lon, lat],
            },
        })
    return feats


def build_geojson(zip_path: Path | None = None, out_path: Path | None = None,
                  simplify_eps: float = 0.00012) -> dict:
    feats = read_area_features(zip_path, simplify_eps=simplify_eps)
    fc = {"type": "FeatureCollection", "features": feats}
    if out_path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(fc, ensure_ascii=False), encoding="utf-8")
    return fc
