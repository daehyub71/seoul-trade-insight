"""순수 파이썬 CSV 로더 (stdlib only).

이 호스트는 앱 제어 정책이 pandas 네이티브 DLL을 차단하므로 pandas를 쓰지 않는다.
데이터 규모(분기당 ~2만 행, 파일 ~49MB)는 스트리밍 파싱으로 충분하다.

반환 타입: list[dict] — 각 행이 canonical 차원 키 + 원본 지표 컬럼(한글)을 가진다.
"""
from __future__ import annotations
import csv
import glob
from pathlib import Path

from etl import config as C

# 정규화할 차원 컬럼 — 한글(대부분 CSV)과 영문 소문자(zip 추출 점포 파일) 관례 모두 매핑
_ENGLISH_DIM = {
    "stdr_yyqu_cd": "quarter",
    "trdar_se_cd": "ta_type_cd",
    "trdar_se_cd_nm": "ta_type",
    "trdar_cd": "ta_cd",
    "trdar_cd_nm": "ta_name",
    "svc_induty_cd": "biz_cd",
    "svc_induty_cd_nm": "biz_name",
}
_RENAME = {**C.DIM, **C.BIZ, **_ENGLISH_DIM}
# rename 이후 canonical 이름으로 필수 차원 검사
_REQUIRED_CANON = ["quarter", "ta_cd", "ta_name"]

Row = dict
Table = list  # list[Row]

# 원본은 cp949가 기본이나, zip에서 추출한 일부 파일은 UTF-8(BOM) 이다. 자동 감지.
_ENCODINGS = (C.RAW_ENCODING, "utf-8-sig")


def _pick_encoding(path: Path) -> str:
    """필수 차원 컬럼(canonical)이 온전히 읽히는 인코딩을 고른다."""
    for enc in _ENCODINGS:
        try:
            with open(path, encoding=enc, newline="") as fh:
                header = next(csv.reader(fh))
        except (UnicodeDecodeError, StopIteration):
            continue
        canon = {_RENAME.get(c, c) for c in header}
        if all(c in canon for c in _REQUIRED_CANON):
            return enc
    raise ValueError(f"{path.name}: 필수 차원 컬럼 누락(인코딩 {_ENCODINGS} 모두 시도)")


def read_dim_csv(path: str | Path) -> Table:
    """CSV를 읽어 차원 컬럼을 canonical 이름으로 매핑한 list[dict] 반환.

    인코딩(cp949/utf-8-sig)을 자동 감지한다. 필수 차원 컬럼이 없으면 ValueError.
    """
    path = Path(path)
    enc = _pick_encoding(path)
    with open(path, encoding=enc, newline="") as fh:
        reader = csv.DictReader(fh)
        rows: Table = []
        for raw in reader:
            row: Row = {}
            for k, v in raw.items():
                row[_RENAME.get(k, k)] = v
            rows.append(row)
    return rows


def _dedup_keep_last(rows: Table, keys: list[str]) -> Table:
    """(keys) 조합 중복 시 뒤에 오는 행이 이긴다 (통합/최신본 우선)."""
    out: dict[tuple, Row] = {}
    for r in rows:
        out[tuple(r[k] for k in keys)] = r
    return list(out.values())


def _merge(paths, dedup_keys: list[str]) -> Table:
    rows: Table = []
    for p in paths:
        rows.extend(read_dim_csv(p))
    rows = _dedup_keep_last(rows, dedup_keys)
    rows.sort(key=lambda r: r["quarter"])
    return rows


def _discover(pattern: str) -> list[Path]:
    return sorted(C.BASE_DATA_DIR.glob(pattern))


def load_sales(paths=None) -> Table:
    """추정매출-상권: 여러 파일 병합, (분기,상권,업종) dedup keep-last, 분기순."""
    if paths is None:
        paths = _discover(C.DATASETS["sales"])
    return _merge(paths, ["quarter", "ta_cd", "biz_cd"])


def load_store(paths=None) -> Table:
    """점포-상권: (분기,상권,업종) 단위."""
    if paths is None:
        paths = _discover(C.DATASETS["store"])
    return _merge(paths, ["quarter", "ta_cd", "biz_cd"])


def load_population(path) -> Table:
    """단일 파일 인구/소비 데이터셋: (분기,상권) 단위, 업종 차원 없음."""
    return _merge([path], ["quarter", "ta_cd"])
