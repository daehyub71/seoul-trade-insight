// 스코어(0~100) → 클레이 순차 램프. UI_GUIDE 색상 스케일과 동기화.
const STEPS = ["--s1", "--s2", "--s3", "--s4", "--s5", "--s6", "--s7"];

export function scoreVar(score: number): string {
  const i = Math.min(6, Math.max(0, Math.floor((score / 100) * 7)));
  return `var(${STEPS[i]})`;
}

// maplibre expression 용 실제 hex (CSS 변수 못 씀). 라이트/다크 각각.
export const RAMP_LIGHT = ["#F6E8DF", "#ECCFBB", "#E0AC8B", "#D2865E", "#C15F3C", "#9E4A2C", "#7A3720"];
export const RAMP_DARK = ["#3a2a22", "#5a3a2a", "#7a4a30", "#a15a38", "#C67150", "#DB8062", "#EBA588"];

export function scoreHex(score: number, dark: boolean): string {
  const ramp = dark ? RAMP_DARK : RAMP_LIGHT;
  const i = Math.min(6, Math.max(0, Math.floor((score / 100) * 7)));
  return ramp[i];
}
