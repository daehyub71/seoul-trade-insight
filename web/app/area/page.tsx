"use client";
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { fetchScores } from "@/lib/data";
import { setLastTa } from "@/lib/lastArea";
import { scoreVar } from "@/lib/color";
import { COMPONENT_LABELS, type AreaScore, type ScoreFile, type Components } from "@/lib/types";

function grade(score: number) {
  return score >= 80 ? "매우 유망" : score >= 65 ? "유망" : "보통";
}

function whyText(a: AreaScore) {
  const entries = Object.entries(a.components) as [keyof Components, number][];
  const best = entries.reduce((m, e) => (e[1] > m[1] ? e : m));
  const worst = entries.reduce((m, e) => (e[1] < m[1] ? e : m));
  return { best: COMPONENT_LABELS[best[0]], bestV: best[1], worst: COMPONENT_LABELS[worst[0]], worstV: worst[1], comp: a.components.competition };
}

function Detail() {
  const sp = useSearchParams();
  const ta = sp.get("ta") ?? "";
  const biz = sp.get("biz") ?? "";
  const [file, setFile] = useState<ScoreFile | null>(null);
  const [err, setErr] = useState(false);

  useEffect(() => {
    if (!biz) return;
    fetchScores(biz).then(setFile).catch(() => setErr(true));
  }, [biz]);

  useEffect(() => { if (ta) setLastTa(ta); }, [ta]);

  if (err) return <div className="loading">데이터를 불러오지 못했습니다.</div>;
  if (!file) return <div className="loading">불러오는 중…</div>;

  const idx = file.areas.findIndex((a) => a.ta_cd === ta);
  const a = file.areas[idx];
  if (!a) return <div className="loading">해당 상권을 찾을 수 없습니다.</div>;
  const w = whyText(a);

  return (
    <div className="detailwrap">
      <Link href="/" className="backlink">← 순위로 돌아가기</Link>

      <div className="card pad gap12">
        <div className="mono-label">{a.ta_name} · {a.gu} · {a.ta_type}</div>
        <div className="gauge">
          <div className="ring" style={{ background: `conic-gradient(var(--accent) ${a.score}%, var(--surface-3) 0)` }}>
            <b className="tnum">{Math.round(a.score)}</b><i>/100</i>
          </div>
          <div>
            <div style={{ fontSize: 13, color: "var(--ink-2)", fontWeight: 600 }}>{file.biz_name} 종합</div>
            <div style={{ fontSize: 22, fontWeight: 750, color: "var(--accent)", marginTop: 2 }}>{grade(a.score)}</div>
            <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 2 }}>
              서울 {idx + 1}위 · 분기 {file.latest_quarter}
            </div>
          </div>
        </div>

        <div>
          <div className="mono-label" style={{ marginBottom: 12 }}>스코어 구성</div>
          <div className="comp">
            {(Object.keys(COMPONENT_LABELS) as (keyof Components)[]).map((k) => (
              <div className="crow" key={k}>
                <span className="cl">{COMPONENT_LABELS[k]}</span>
                <span className="track"><i style={{ width: `${a.components[k]}%` }} /></span>
                <span className="cv tnum">{Math.round(a.components[k])}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="why">
          <b>왜 {Math.round(a.score)}점인가?</b> <span className="tag">{w.best}</span>이(가) {Math.round(w.bestV)}점으로 가장 강하고,{" "}
          <span className="tag">{w.worst}</span>은(는) {Math.round(w.worstV)}점으로 상대적 약점입니다.{" "}
          {w.comp < 60 ? "경쟁이 다소 치열하니 차별화가 필요합니다." : "경쟁 여건은 우호적입니다."}{" "}
          최신 분기 추정매출 {(a.sales_amt / 1e8).toFixed(1)}억원 · 동일업종 점포 {a.store_count}개.
        </div>

        <div className="lenslinks">
          <Link className="llink" href={`/customer/?ta=${a.ta_cd}&biz=${biz}`}>
            <span className="lic">👥</span><span>이 상권 고객 보기<small>페르소나 · 시간대 · 유사상권</small></span>
          </Link>
          <Link className="llink" href={`/trend/?ta=${a.ta_cd}&biz=${biz}`}>
            <span className="lic">📈</span><span>추이 보기<small>성장 · 변동성 · 조기경보</small></span>
          </Link>
        </div>
      </div>
    </div>
  );
}

export default function AreaPage() {
  return (
    <main>
      <Suspense fallback={<div className="loading">불러오는 중…</div>}>
        <Detail />
      </Suspense>
    </main>
  );
}
