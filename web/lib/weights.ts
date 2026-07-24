import type { AreaScore, Components } from "./types";

export type Weights = Record<keyof Components, number>;

export const DEFAULT_WEIGHTS: Weights = {
  growth: 0.30, market: 0.25, competition: 0.20, fit: 0.25,
};

// 저장된 구성요소로 사용자 가중치 종합 재계산 (0~100)
export function recompute(a: AreaScore, w: Weights): number {
  const keys = Object.keys(w) as (keyof Components)[];
  const wsum = keys.reduce((s, k) => s + w[k], 0) || 1;
  const v = keys.reduce((s, k) => s + a.components[k] * w[k], 0) / wsum;
  return Math.round(Math.max(0, Math.min(100, v)) * 100) / 100;
}

// 필터 + 가중치 적용 후 재정렬된 배열
export function rankAreas(
  areas: AreaScore[], w: Weights,
  filters: { taType: string; gu: string },
): AreaScore[] {
  const out = areas
    .filter((a) => filters.taType === "전체" || a.ta_type === filters.taType)
    .filter((a) => filters.gu === "전체" || a.gu === filters.gu)
    .map((a) => ({ ...a, score: recompute(a, w) }));
  out.sort((x, y) => y.score - x.score);
  return out;
}
