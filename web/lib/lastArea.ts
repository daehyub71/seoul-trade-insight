// 렌즈 간 "현재 상권" 컨텍스트 유지 (localStorage).
const KEY = "sti:lastTa";

export function setLastTa(taCd: string) {
  try { localStorage.setItem(KEY, taCd); } catch {}
}

export function getLastTa(): string | null {
  try { return localStorage.getItem(KEY); } catch { return null; }
}
