"use client";
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { fetchTimeseries } from "@/lib/data";
import { getLastTa, setLastTa } from "@/lib/lastArea";
import type { Timeseries, BizTrend } from "@/lib/types";

const PPY = 4;
const yoyOf = (s: number[]) => (s.length <= PPY || !s[s.length - 1 - PPY]) ? null : (s[s.length - 1] - s[s.length - 1 - PPY]) / s[s.length - 1 - PPY];
const cvOf = (s: number[], w = 8) => {
  const a = s.slice(-w); if (a.length < 2) return null;
  const m = a.reduce((x, y) => x + y, 0) / a.length; if (!m) return null;
  return Math.sqrt(a.reduce((x, y) => x + (y - m) ** 2, 0) / a.length) / m;
};
const consecDecline = (s: number[]) => { let c = 0; for (let i = s.length - 1; i > 0; i--) { if (s[i] < s[i - 1]) c++; else break; } return c; };
const won = (v: number) => v >= 1e12 ? `${(v / 1e12).toFixed(1)}조` : v >= 1e8 ? `${(v / 1e8).toFixed(0)}억` : `${Math.round(v / 1e4)}만`;

function LineChart({ series, quarters }: { series: number[]; quarters: string[] }) {
  const W = 720, H = 240, pl = 8, pr = 8, pt = 14, pb = 26;
  const min = Math.min(...series), max = Math.max(...series);
  const span = max - min || 1;
  const x = (i: number) => pl + i * (W - pl - pr) / (series.length - 1);
  const y = (v: number) => pt + (1 - (v - min) / span) * (H - pt - pb);
  const pts = series.map((v, i) => [x(i), y(v)] as const);
  const line = pts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(" ");
  const area = `${line} L ${x(series.length - 1)} ${H - pb} L ${pl} ${H - pb} Z`;
  const ma = series.map((_, i) => { const a = series.slice(Math.max(0, i - 2), i + 1); return a.reduce((p, q) => p + q, 0) / a.length; });
  const maLine = ma.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(" ");
  const years = Array.from(new Set(quarters.map((q) => q.slice(0, 4))));
  const last = pts[pts.length - 1];
  return (
    <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="tsvg" aria-label="분기 매출 추이">
      <defs><linearGradient id="ag" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="var(--accent)" stopOpacity="0.20" /><stop offset="1" stopColor="var(--accent)" stopOpacity="0" />
      </linearGradient></defs>
      {[0, 1, 2, 3, 4].map((i) => <line key={i} x1={pl} x2={W - pr} y1={pt + i * (H - pt - pb) / 4} y2={pt + i * (H - pt - pb) / 4} stroke="var(--line)" strokeWidth="1" />)}
      {years.map((yr, i) => { const xx = pl + i * (W - pl - pr) / (years.length - 1); return <text key={yr} x={xx} y={H - 6} fill="var(--muted)" fontSize="11" textAnchor={i === 0 ? "start" : i === years.length - 1 ? "end" : "middle"}>{yr}</text>; })}
      <path d={area} fill="url(#ag)" />
      <path d={maLine} fill="none" stroke="var(--muted)" strokeWidth="1.5" strokeDasharray="4 4" opacity="0.7" />
      <path d={line} fill="none" stroke="var(--accent)" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
      <circle cx={last[0]} cy={last[1]} r="4.5" fill="var(--accent)" stroke="var(--surface)" strokeWidth="2" />
    </svg>
  );
}

function volLabel(cv: number | null) {
  if (cv == null) return "—";
  return cv < 0.15 ? "안정" : cv < 0.35 ? "보통" : "큼";
}

function Detail() {
  const sp = useSearchParams();
  const paramTa = sp.get("ta");
  const [ta, setTa] = useState<string | null>(paramTa);
  const [resolved, setResolved] = useState(false);
  const [t, setT] = useState<Timeseries | null>(null);
  const [err, setErr] = useState(false);
  const [bizSel, setBizSel] = useState<string>("전체");

  useEffect(() => { const x = paramTa || getLastTa(); setTa(x); setResolved(true); }, [paramTa]);
  useEffect(() => {
    if (!ta) return;
    setLastTa(ta); setT(null); setErr(false);
    fetchTimeseries(ta).then((d) => {
      setT(d);
      const pb = sp.get("biz");
      setBizSel(pb && d.by_biz[pb] ? pb : "전체");
    }).catch(() => setErr(true));
  }, [ta]);

  if (resolved && !ta) return <div className="loading">상권을 선택하세요. <Link href="/" style={{ color: "var(--accent)", fontWeight: 600 }}>입지 지도에서 고르기 →</Link></div>;
  if (!ta) return <div className="loading">불러오는 중…</div>;
  if (err) return <div className="loading">데이터를 불러오지 못했습니다.</div>;
  if (!t) return <div className="loading">불러오는 중…</div>;

  const n = t.quarters.length;
  const perBiz = bizSel !== "전체";
  const bizName = perBiz ? t.by_biz[bizSel]?.biz_name : null;
  // 활성 시계열: 특정 업종 또는 전체(합산)
  let sales: number[], store: number[], closure: number[];
  if (perBiz && t.by_biz[bizSel]) {
    const b = t.by_biz[bizSel]; sales = b.sales; store = b.store; closure = b.closure;
  } else {
    sales = Array(n).fill(0); store = Array(n).fill(0); closure = Array(n).fill(0);
    for (const b of Object.values(t.by_biz)) b.sales.forEach((v, i) => { sales[i] += v; store[i] += b.store[i]; });
  }
  const yoy = yoyOf(sales), cv = cvOf(sales), cd = consecDecline(sales);
  const storeDelta = n > PPY ? store[n - 1] - store[n - 1 - PPY] : 0;
  const lastClosure = closure[n - 1];

  // 경보 수집
  const warns: string[] = [];
  if (yoy != null && yoy <= -0.10) warns.push(`전년 대비 매출 ${Math.round(yoy * 100)}%`);
  if (cd >= 3) warns.push(`${cd}분기 연속 하락`);
  if (perBiz && lastClosure >= 15 && closure[n - 2] < lastClosure) warns.push(`폐업률 ${Math.round(lastClosure)}%로 상승`);
  const growing = yoy != null && yoy >= 0.10 && cd === 0;

  return (
    <div className="gap12">
      <div className="pagehead" style={{ marginBottom: 4 }}>
        <Link href="/" className="backlink">← 입지 지도로</Link>
        <h2>{t.ta_name} <span style={{ color: "var(--muted)", fontWeight: 500, fontSize: 15 }}>· {t.gu} · {t.ta_type}</span></h2>
        <p>뜨고 있나 지고 있나 — {t.quarters[0].slice(0, 4)}~{t.quarters[n - 1].slice(0, 4)} 분기 추이
          {bizName ? <> · <b style={{ color: "var(--accent)" }}>{bizName}</b></> : " · 전 업종 합산"}.</p>
      </div>

      <div className="toolrow" style={{ marginBottom: 0 }}>
        <label className="select">
          <span className="lab">업종</span>
          <select value={bizSel} onChange={(e) => setBizSel(e.target.value)} aria-label="업종 선택">
            <option value="전체">전체 (전 업종 합산)</option>
            {t.biz_list.map((b) => <option key={b.biz_cd} value={b.biz_cd}>{b.biz_name}</option>)}
          </select>
        </label>
      </div>

      <div className="statrow">
        <div className="card pad stat">
          <div className="mono-label">최근 1년 성장률</div>
          <div className="big tnum">{yoy == null ? "—" : `${yoy >= 0 ? "+" : ""}${Math.round(yoy * 100)}`}<span className="unit">%</span>
            {yoy != null && <span className={`delta ${yoy >= 0 ? "up" : "dn"}`}>{yoy >= 0 ? "▲" : "▼"} {yoy >= 0 ? "상승" : "하락"}</span>}</div>
          <p>전년 동기 대비</p>
        </div>
        <div className="card pad stat">
          <div className="mono-label">매출 변동성</div>
          <div className="big">{volLabel(cv)}{cv != null && cv >= 0.35 && <span className="delta dn">주의</span>}{cv != null && cv < 0.15 && <span className="delta up">안정</span>}</div>
          <p>최근 8분기 변동계수 {cv == null ? "—" : cv.toFixed(2)}</p>
        </div>
        <div className="card pad stat">
          <div className="mono-label">점포 · 폐업률</div>
          <div className="big tnum">{storeDelta >= 0 ? "+" : ""}{storeDelta}<span className="unit">개</span>
            {storeDelta > 0 && <span className="delta dn">경쟁↑</span>}</div>
          <p>1년 점포 순증 · 폐업률 {perBiz ? `${Math.round(lastClosure)}%` : "—"}</p>
        </div>
      </div>

      <div className="card pad">
        <div className="cardhd"><h3>분기별 매출 추이</h3><span className="mono-label">이동평균 점선 · 최신 {won(sales[n - 1])}원</span></div>
        <div className="chartwrap"><LineChart series={sales} quarters={t.quarters} /></div>
      </div>

      {warns.length > 0 ? (
        <div className="alert">
          <span className="ai">⚠️</span>
          <div><b>{cd >= 3 ? "쇠퇴" : "리스크"} 조기경보</b>
            <p>{warns.join(" · ")}. {perBiz ? "신규 진입·유지 시 주의가 필요합니다." : "업종을 선택해 원인을 확인하세요."}</p></div>
        </div>
      ) : growing ? (
        <div className="alert good">
          <span className="ai">📈</span>
          <div><b>성장 상권</b><p>매출이 전년比 +{Math.round((yoy ?? 0) * 100)}% 성장 중이며 하락 신호가 없습니다.{storeDelta > 0 ? " 다만 점포 순증으로 경쟁은 강화되고 있습니다." : ""}</p></div>
        </div>
      ) : (
        <div className="alert flat"><span className="ai">•</span><div><p>뚜렷한 성장·쇠퇴 신호가 없는 안정 구간입니다.</p></div></div>
      )}
    </div>
  );
}

export default function TrendPage() {
  return (
    <main>
      <Suspense fallback={<div className="loading">불러오는 중…</div>}>
        <Detail />
      </Suspense>
    </main>
  );
}
