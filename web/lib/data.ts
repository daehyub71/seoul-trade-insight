import type { BizIndex, ScoreFile, Meta, AreaIndex, AreaMetrics, SimilarArea, Timeseries } from "./types";

// 정적 아티팩트는 public/data 에서 클라이언트가 fetch. (Next basePath 대응)
const BASE = process.env.NEXT_PUBLIC_BASE_PATH ?? "";
const url = (p: string) => `${BASE}/data/${p}`;
export const geojsonUrl = () => url("trade_areas.geojson");

export async function fetchBizIndex(): Promise<BizIndex> {
  const r = await fetch(url("biz_index.json"));
  if (!r.ok) throw new Error("biz_index 로드 실패");
  return r.json();
}

export async function fetchScores(bizCd: string): Promise<ScoreFile> {
  const r = await fetch(url(`scores/${bizCd}.json`));
  if (!r.ok) throw new Error(`${bizCd} 스코어 로드 실패`);
  return r.json();
}

export async function fetchMeta(): Promise<Meta> {
  const r = await fetch(url("meta.json"));
  if (!r.ok) throw new Error("meta 로드 실패");
  return r.json();
}

export async function fetchAreaIndex(): Promise<AreaIndex> {
  const r = await fetch(url("area_index.json"));
  if (!r.ok) throw new Error("area_index 로드 실패");
  return r.json();
}

export async function fetchMetrics(taCd: string): Promise<AreaMetrics> {
  const r = await fetch(url(`metrics/${taCd}.json`));
  if (!r.ok) throw new Error(`${taCd} 프로파일 로드 실패`);
  return r.json();
}

export async function fetchTimeseries(taCd: string): Promise<Timeseries> {
  const r = await fetch(url(`timeseries/${taCd}.json`));
  if (!r.ok) throw new Error(`${taCd} 시계열 로드 실패`);
  return r.json();
}

// 업종별 유사상권 (업종 파일 1개 로드, 메모리 캐시)
const _bizSimCache: Record<string, Record<string, SimilarArea[]>> = {};
export async function fetchBizSimilar(bizCd: string): Promise<Record<string, SimilarArea[]>> {
  if (_bizSimCache[bizCd]) return _bizSimCache[bizCd];
  const r = await fetch(url(`similar_biz/${bizCd}.json`));
  if (!r.ok) throw new Error(`${bizCd} 업종 유사상권 로드 실패`);
  const data = await r.json();
  _bizSimCache[bizCd] = data.sims ?? {};
  return _bizSimCache[bizCd];
}
