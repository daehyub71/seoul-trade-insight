"use client";
import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import dynamic from "next/dynamic";
import { fetchBizIndex, fetchScores, fetchAreaIndex } from "@/lib/data";
import { scoreVar } from "@/lib/color";
import { DEFAULT_WEIGHTS, rankAreas, type Weights } from "@/lib/weights";
import { COMPONENT_LABELS, type BizIndex, type ScoreFile, type AreaIndex, type Components } from "@/lib/types";
import SearchOverlay from "@/components/SearchOverlay";

const MapView = dynamic(() => import("@/components/MapView"), {
  ssr: false, loading: () => <div className="maparea" />,
});

const TA_TYPES = ["전체", "골목상권", "발달상권", "전통시장", "관광특구"];
const DEFAULT_BIZ = "CS100010";

export default function LocationPage() {
  const router = useRouter();
  const [index, setIndex] = useState<BizIndex | null>(null);
  const [areaIndex, setAreaIndex] = useState<AreaIndex | null>(null);
  const [biz, setBiz] = useState(DEFAULT_BIZ);
  const [data, setData] = useState<ScoreFile | null>(null);
  const [taType, setTaType] = useState("전체");
  const [gu, setGu] = useState("전체");
  const [weights, setWeights] = useState<Weights>(DEFAULT_WEIGHTS);
  const [showW, setShowW] = useState(false);
  const [search, setSearch] = useState(false);

  useEffect(() => {
    fetchBizIndex().then((idx) => {
      setIndex(idx);
      if (!idx.biz.find((b) => b.biz_cd === DEFAULT_BIZ)) setBiz(idx.biz[0].biz_cd);
    });
    fetchAreaIndex().then(setAreaIndex);
  }, []);

  useEffect(() => { setData(null); fetchScores(biz).then(setData).catch(() => setData(null)); }, [biz]);

  const guList = useMemo(() => {
    if (!data) return [];
    return ["전체", ...Array.from(new Set(data.areas.map((a) => a.gu))).filter(Boolean).sort()];
  }, [data]);

  const areas = useMemo(
    () => (data ? rankAreas(data.areas, weights, { taType, gu }) : []),
    [data, weights, taType, gu]);

  const scoreMap = useMemo(() => {
    const m: Record<string, number> = {};
    for (const a of areas) m[a.ta_cd] = a.score;
    return m;
  }, [areas]);

  const openDetail = (taCd: string) => router.push(`/area/?ta=${taCd}&biz=${biz}`);
  const setW = (k: keyof Components, v: number) => setWeights((w) => ({ ...w, [k]: v / 100 }));

  return (
    <main>
      <div className="pagehead">
        <h2>어디에 열까?</h2>
        <p>업종을 고르면 서울 전 상권을 성장성·시장규모·경쟁·고객적합도로 채점해 순위를 매깁니다.
          가중치를 바꾸면 순위가 즉시 재계산됩니다.</p>
      </div>

      <div className="toolrow">
        <label className="select">
          <span className="lab">업종</span>
          <select value={biz} onChange={(e) => setBiz(e.target.value)} aria-label="업종 선택">
            {index?.biz.map((b) => <option key={b.biz_cd} value={b.biz_cd}>{b.biz_name}</option>)}
          </select>
        </label>
        <label className="select">
          <span className="lab">자치구</span>
          <select value={gu} onChange={(e) => setGu(e.target.value)} aria-label="자치구 선택">
            {guList.map((g) => <option key={g} value={g}>{g}</option>)}
          </select>
        </label>
        <div className="filters" role="group" aria-label="상권 구분 필터">
          {TA_TYPES.map((t) => (
            <button key={t} className="fpill" aria-pressed={taType === t} onClick={() => setTaType(t)}>{t}</button>
          ))}
        </div>
        <div style={{ flex: 1 }} />
        <button className="chip" onClick={() => setShowW((s) => !s)} aria-pressed={showW}>⚖️ 가중치</button>
        <button className="chip" onClick={() => setSearch(true)}>🔍 검색</button>
      </div>

      {showW && (
        <div className="card wpanel">
          <div className="wpanel-hd">
            <span className="mono-label">스코어 가중치 조정</span>
            <button className="linkbtn" onClick={() => setWeights(DEFAULT_WEIGHTS)}>기본값으로</button>
          </div>
          <div className="wgrid">
            {(Object.keys(COMPONENT_LABELS) as (keyof Components)[]).map((k) => (
              <label className="wrow" key={k}>
                <span className="wlab">{COMPONENT_LABELS[k]}</span>
                <input type="range" min={0} max={100} value={Math.round(weights[k] * 100)}
                  onChange={(e) => setW(k, Number(e.target.value))} />
                <span className="wval tnum">{Math.round(weights[k] * 100)}</span>
              </label>
            ))}
          </div>
        </div>
      )}

      <div className="split">
        <div className="card" style={{ padding: 0, overflow: "hidden", position: "relative" }}>
          <div className="maplabel">
            {data ? `${data.biz_name} · 상권 ${areas.length}개` : "불러오는 중…"}
          </div>
          <MapView scoreMap={scoreMap} onSelect={openDetail}
            fitKey={`${biz}|${taType}|${gu}`} narrowed={taType !== "전체" || gu !== "전체"} />
          <div className="legend">
            <div className="mono-label" style={{ color: "var(--ink-2)" }}>종합 스코어</div>
            <div className="legbar" />
            <div className="legends"><span>0</span><span>50</span><span>100</span></div>
          </div>
        </div>

        <div className="card rank">
          <div className="rankhd">
            <div className="mono-label">스코어 순위</div>
            <div className="mono-label" style={{ color: "var(--ink-2)" }}>종합 ▾</div>
          </div>
          {!data ? <div className="loading">불러오는 중…</div>
            : areas.length === 0 ? <div className="loading">조건에 맞는 상권이 없습니다.</div>
            : areas.slice(0, 100).map((a, i) => (
              <button key={a.ta_cd} className="row" onClick={() => openDetail(a.ta_cd)}>
                <span className="rk">{i + 1}</span>
                <span className="rname"><b>{a.ta_name}</b><small>{a.gu} · {a.ta_type}</small></span>
                <span className="scbar"><i style={{ width: `${a.score}%`, background: scoreVar(a.score) }} /></span>
                <span className="sc tnum">{Math.round(a.score)}</span>
              </button>
            ))}
        </div>
      </div>

      {search && index && areaIndex && (
        <SearchOverlay areas={areaIndex.areas} biz={index.biz}
          onPickBiz={(b) => { setBiz(b); setSearch(false); }}
          onPickArea={(ta) => router.push(`/customer/?ta=${ta}`)}
          onClose={() => setSearch(false)} />
      )}
    </main>
  );
}
