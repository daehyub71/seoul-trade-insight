export type Components = {
  growth: number; market: number; competition: number; fit: number;
};

export type AreaScore = {
  ta_cd: string;
  ta_name: string;
  gu: string;
  ta_type: string;
  center: [number, number] | null;
  score: number;
  components: Components;
  sales_amt: number;
  store_count: number;
};

export type ScoreFile = {
  biz_cd: string;
  biz_name: string;
  latest_quarter: string;
  count: number;
  areas: AreaScore[];
};

export type BizIndexItem = { biz_cd: string; biz_name: string; area_count: number };
export type BizIndex = { latest_quarter: string; biz: BizIndexItem[] };

export type Meta = {
  latest_quarter: string;
  generated_quarter_range: [string, string];
  counts: Record<string, number>;
  coverage: Record<string, number>;
  limitations: string[];
  data_source: { name: string; url: string };
};

export const COMPONENT_LABELS: Record<keyof Components, string> = {
  growth: "성장성", market: "시장규모", competition: "경쟁강도", fit: "고객적합도",
};

export type SimilarArea = { ta_cd: string; ta_name: string; ta_type: string; sim: number };

export type CustomerProfile = {
  gender: [number, number];         // [남, 여] 매출
  age: number[];                    // 10~60+ 매출 (6)
  weekday: number[];                // 월~일 매출 (7)
  time: number[];                   // 6 시간대 매출
  total_sales: number;
};

export type BizProfile = CustomerProfile & { biz_name: string };

export type Population = { total: number; gender: [number, number]; age: number[] };

export type AreaMetrics = CustomerProfile & {
  ta_cd: string; ta_name: string; gu: string; ta_type: string;
  latest_quarter: string;
  population: { floating: Population | null; resident: Population | null; worker: Population | null };
  similar: SimilarArea[];
  by_biz: Record<string, BizProfile>;
  biz_list: { biz_cd: string; biz_name: string; total_sales: number }[];
};

export type AreaIndexItem = {
  ta_cd: string; ta_name: string; gu: string; ta_type: string; center: [number, number] | null;
};
export type AreaIndex = { latest_quarter: string; areas: AreaIndexItem[] };

export type TrendFlag = { type: string; sev: "good" | "info" | "warning" | "serious"; label: string };
export type TrendMetrics = { yoy: number | null; cv: number | null; store_delta_1y: number; flags: TrendFlag[] };
export type BizTrend = {
  biz_name: string; sales: number[]; store: number[]; closure: number[];
  metrics: TrendMetrics; total_latest: number;
};
export type Timeseries = {
  ta_cd: string; ta_name: string; ta_type: string; gu: string;
  quarters: string[];
  by_biz: Record<string, BizTrend>;
  biz_list: { biz_cd: string; biz_name: string; total_latest: number }[];
};

export const AGE_LABELS = ["10대", "20대", "30대", "40대", "50대", "60대+"];
export const DAY_LABELS = ["월", "화", "수", "목", "금", "토", "일"];
export const TIME_LABELS = ["00–06", "06–11", "11–14", "14–17", "17–21", "21–24"];
