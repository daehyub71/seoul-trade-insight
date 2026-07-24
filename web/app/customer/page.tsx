"use client";
import { Fragment, Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { fetchMetrics, fetchBizSimilar } from "@/lib/data";
import { getLastTa, setLastTa } from "@/lib/lastArea";
import { scoreVar } from "@/lib/color";
import { AGE_LABELS, DAY_LABELS, TIME_LABELS, type AreaMetrics, type CustomerProfile, type SimilarArea } from "@/lib/types";

function pct(v: number, total: number) { return total > 0 ? Math.round((v / total) * 100) : 0; }

function Heatmap({ weekday, time }: { weekday: number[]; time: number[] }) {
  const wSum = weekday.reduce((a, b) => a + b, 0) || 1;
  const tSum = time.reduce((a, b) => a + b, 0) || 1;
  // 추정: 요일비중 × 시간대비중 (원자료는 교차표가 없어 주변합 결합)
  const cells = time.map((t) => weekday.map((w) => (w / wSum) * (t / tSum)));
  const max = Math.max(...cells.flat()) || 1;
  return (
    <div>
      <div className="heat">
        <div className="hax" />
        {DAY_LABELS.map((d) => <div key={d} className="hax">{d}</div>)}
        {TIME_LABELS.map((tl, ti) => (
          <Fragment key={ti}>
            <div className="hax col">{tl}</div>
            {DAY_LABELS.map((_, di) => {
              const v = Math.round((cells[ti][di] / max) * 100);
              return <div key={`${ti}-${di}`} className="hcell"
                style={{ background: scoreVar(v), color: v > 55 ? "#fff" : "var(--ink-2)" }}
                title={`${DAY_LABELS[di]} ${tl} · 상대강도 ${v}`}>{v >= 30 ? v : ""}</div>;
            })}
          </Fragment>
        ))}
      </div>
      <p className="est">추정 히트맵 — 원자료는 요일·시간대 교차표를 제공하지 않아 각 비중을 결합했습니다.</p>
    </div>
  );
}

function Bars({ labels, values, unit = "%" }: { labels: string[]; values: number[]; unit?: string }) {
  const sum = values.reduce((a, b) => a + b, 0) || 1;
  const max = Math.max(...values) || 1;
  return (
    <div className="agebars">
      {labels.map((l, i) => (
        <div className="abrow" key={l}>
          <span className="al">{l}</span>
          <span className="at"><i style={{ width: `${(values[i] / max) * 100}%` }} /></span>
          <span className="av tnum">{unit === "%" ? pct(values[i], sum) + "%" : values[i]}</span>
        </div>
      ))}
    </div>
  );
}

function PopulationPanel({ pop }: { pop: AreaMetrics["population"] }) {
  const items = [
    { key: "floating", label: "유동인구", icon: "🚶", data: pop.floating },
    { key: "resident", label: "거주민", icon: "🏠", data: pop.resident },
    { key: "worker", label: "직장인", icon: "💼", data: pop.worker },
  ].filter((x) => x.data);
  const fmt = (n: number) => n >= 10000 ? `${(n / 10000).toFixed(1)}만` : n.toLocaleString();
  return (
    <div className="card pad">
      <div className="cardhd"><h3>배후 인구</h3><span className="mono-label">이 상권 주변 · 분기 기준</span></div>
      <div className="popgrid">
        {items.map((it) => {
          const d = it.data!;
          const g = d.gender[0] + d.gender[1] || 1;
          const mp = Math.round((d.gender[0] / g) * 100);
          const topAge = d.age.indexOf(Math.max(...d.age));
          return (
            <div className="poptile" key={it.key}>
              <div className="pthead"><span className="pticon">{it.icon}</span>{it.label}</div>
              <div className="ptbig tnum">{fmt(d.total)}<span className="ptunit">명</span></div>
              <div className="ptbar"><i style={{ width: `${mp}%`, background: "var(--male)" }} /><i style={{ width: `${100 - mp}%`, background: "var(--female)" }} /></div>
              <div className="ptmeta">남 {mp}% · 여 {100 - mp}% · 주 {AGE_LABELS[topAge]}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function Detail() {
  const sp = useSearchParams();
  const router = useRouter();
  const paramTa = sp.get("ta");
  // URL에 ta 없으면 마지막으로 본 상권으로 폴백 (렌즈 간 컨텍스트 유지)
  const [ta, setTa] = useState<string | null>(paramTa);
  const [resolved, setResolved] = useState(false);
  const [m, setM] = useState<AreaMetrics | null>(null);
  const [err, setErr] = useState(false);
  const [bizSel, setBizSel] = useState<string>("전체");   // "전체" | biz_cd
  const [bizSims, setBizSims] = useState<Record<string, SimilarArea[]> | null>(null);

  useEffect(() => {
    const t = paramTa || getLastTa();
    setTa(t);
    setResolved(true);
  }, [paramTa]);

  useEffect(() => {
    if (!ta) return;
    setLastTa(ta);
    setM(null); setErr(false);
    fetchMetrics(ta).then((data) => {
      setM(data);
      const pb = sp.get("biz");
      setBizSel(pb && data.by_biz[pb] ? pb : "전체");   // 입지에서 넘어온 업종 반영
    }).catch(() => setErr(true));
  }, [ta]);

  useEffect(() => {
    if (bizSel === "전체") { setBizSims(null); return; }
    fetchBizSimilar(bizSel).then(setBizSims).catch(() => setBizSims(null));
  }, [bizSel]);

  if (resolved && !ta) return (
    <div className="loading">상권을 선택하세요. <Link href="/" style={{ color: "var(--accent)", fontWeight: 600 }}>입지 지도에서 고르기 →</Link></div>
  );
  if (!ta) return <div className="loading">불러오는 중…</div>;
  if (err) return <div className="loading">데이터를 불러오지 못했습니다.</div>;
  if (!m) return <div className="loading">불러오는 중…</div>;

  // 활성 프로파일: 전체(상권 합산) 또는 선택 업종
  const perBiz = bizSel !== "전체";
  const prof = perBiz && m.by_biz[bizSel] ? m.by_biz[bizSel] : m;
  const similar = perBiz && bizSims ? (bizSims[ta] ?? []) : m.similar;
  const gSum = prof.gender[0] + prof.gender[1] || 1;
  const malePct = Math.round((prof.gender[0] / gSum) * 100);
  const bizName = bizSel !== "전체" ? m.by_biz[bizSel]?.biz_name : null;

  return (
    <div className="gap12">
      <div className="pagehead" style={{ marginBottom: 4 }}>
        <Link href="/" className="backlink">← 입지 지도로</Link>
        <h2>{m.ta_name} <span style={{ color: "var(--muted)", fontWeight: 500, fontSize: 15 }}>· {m.gu} · {m.ta_type}</span></h2>
        <p>이 상권 손님은 누구·언제 지갑을 여는지 — 분기 {m.latest_quarter} 추정매출 기준
          {bizName ? <> · <b style={{ color: "var(--accent)" }}>{bizName}</b> 고객</> : " · 전 업종 합산"}.</p>
      </div>

      <div className="toolrow" style={{ marginBottom: 0 }}>
        <label className="select">
          <span className="lab">업종</span>
          <select value={bizSel} onChange={(e) => setBizSel(e.target.value)} aria-label="업종별 고객">
            <option value="전체">전체 (전 업종 합산)</option>
            {m.biz_list.map((b) => (
              <option key={b.biz_cd} value={b.biz_cd}>
                {b.biz_name} · {(b.total_sales / 1e8).toFixed(1)}억
              </option>
            ))}
          </select>
        </label>
        <span className="mono-label" style={{ color: "var(--muted)" }}>이 상권 {m.biz_list.length}개 업종</span>
      </div>

      <div className="grid2">
        <div className="card pad">
          <div className="cardhd"><h3>언제 지갑을 여나</h3><span className="mono-label">실측 주변분포</span></div>
          <div className="mono-label" style={{ marginBottom: 8 }}>시간대별 매출 (실측)</div>
          <Bars labels={TIME_LABELS} values={prof.time} />
          <div className="mono-label" style={{ margin: "16px 0 8px" }}>요일별 매출 (실측)</div>
          <Bars labels={DAY_LABELS} values={prof.weekday} />
          <details className="estbox">
            <summary>추정 요일×시간 히트맵 보기</summary>
            <Heatmap weekday={prof.weekday} time={prof.time} />
          </details>
        </div>
        <div className="card pad">
          <div className="cardhd"><h3>성별 · 연령 구성</h3><span className="mono-label">{bizName ?? "전 업종"} · 매출 기준</span></div>
          <div className="gender">
            <div className="gseg" style={{ flex: malePct, background: "var(--male)" }}>남 {malePct}%</div>
            <div className="gseg" style={{ flex: 100 - malePct, background: "var(--female)" }}>여 {100 - malePct}%</div>
          </div>
          <Bars labels={AGE_LABELS} values={prof.age} />
          {m.population.floating && (
            <p className="est">유동인구 성비 남 {pct(m.population.floating.gender[0], m.population.floating.gender[0] + m.population.floating.gender[1])}% · 여 {pct(m.population.floating.gender[1], m.population.floating.gender[0] + m.population.floating.gender[1])}% (상권 방문객 전체)</p>
          )}
        </div>
      </div>

      <PopulationPanel pop={m.population} />
      <p className="est" style={{ marginTop: -6 }}>배후 인구 = 이 상권을 오가는 <b className="male-sw">유동인구</b> · 주변 <b>거주민</b>(상주) · <b>직장인</b>. 매출 데이터가 아니라 상권 배후 인구 통계(상권 단위)입니다.</p>

      <div className="grid2">
        <div className="card pad">
          <div className="cardhd"><h3>닮은 상권</h3>
            <span className="mono-label">{bizName ? `${bizName} 고객구성` : "고객구성"} 유사도</span></div>
          <div>
            {similar.length === 0 ? (
              <div className="est" style={{ padding: "8px 0" }}>
                {perBiz ? "이 업종을 가진 다른 상권이 없습니다." : "유사 상권 데이터가 없습니다."}
              </div>
            ) : similar.map((s) => (
              <button key={s.ta_cd} className="simrow"
                onClick={() => router.push(`/customer/?ta=${s.ta_cd}${perBiz ? `&biz=${bizSel}` : ""}`)}>
                <span className="sri">↗</span>
                <span className="nm"><b>{s.ta_name}</b> <small>{s.ta_type}</small></span>
                <span className="simscore">{Math.round(s.sim * 100)}% 유사</span>
              </button>
            ))}
          </div>
        </div>
        <div className="card pad">
          <div className="cardhd"><h3>추천 액션</h3><span className="mono-label">{bizName ?? "전 업종"} · 규칙 기반</span></div>
          <Actions p={prof} />
        </div>
      </div>
    </div>
  );
}

function Actions({ p }: { p: CustomerProfile }) {
  const tSum = p.time.reduce((a, b) => a + b, 0) || 1;
  const peakT = p.time.indexOf(Math.max(...p.time));
  const peakAge = p.age.indexOf(Math.max(...p.age));
  const femaleLead = p.gender[1] > p.gender[0];
  return (
    <>
      <div className="action"><span className="ai">🕐</span>
        <p><b>{TIME_LABELS[peakT]}시 집중.</b> 이 시간대가 매출의 {pct(p.time[peakT], tSum)}%로 가장 큽니다 — 이 시간 프로모션·인력 배치를 강화하세요.</p></div>
      <div className="action"><span className="ai">🎯</span>
        <p><b>{AGE_LABELS[peakAge]} {femaleLead ? "여성" : "남성"}이 핵심.</b> 매출 비중이 가장 높은 층입니다. 이 타깃에 맞춘 메뉴·채널을 우선하세요.</p></div>
    </>
  );
}

export default function CustomerPage() {
  return (
    <main>
      <Suspense fallback={<div className="loading">불러오는 중…</div>}>
        <Detail />
      </Suspense>
    </main>
  );
}
