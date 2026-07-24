"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import type { AreaIndexItem, BizIndexItem } from "@/lib/types";

export default function SearchOverlay({ areas, biz, onPickArea, onPickBiz, onClose }: {
  areas: AreaIndexItem[]; biz: BizIndexItem[];
  onPickArea: (taCd: string) => void; onPickBiz: (bizCd: string) => void; onClose: () => void;
}) {
  const [q, setQ] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  useEffect(() => { inputRef.current?.focus(); }, []);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const query = q.trim();
  const bizHits = useMemo(() =>
    query ? biz.filter((b) => b.biz_name.includes(query)).slice(0, 6) : [], [q, biz]);
  const areaHits = useMemo(() =>
    query ? areas.filter((a) => a.ta_name.includes(query) || a.gu.includes(query)).slice(0, 12) : [],
    [q, areas]);

  return (
    <div className="searchbg" onClick={onClose}>
      <div className="searchbox" onClick={(e) => e.stopPropagation()}>
        <input ref={inputRef} className="searchinput" placeholder="상권명 · 자치구 · 업종 검색…"
          value={q} onChange={(e) => setQ(e.target.value)} aria-label="검색" />
        <div className="searchresults">
          {!query && <div className="searchhint">예: 연남동, 강남구, 카페, 한식…</div>}
          {bizHits.length > 0 && <div className="mono-label searchcat">업종</div>}
          {bizHits.map((b) => (
            <button key={b.biz_cd} className="searchrow" onClick={() => onPickBiz(b.biz_cd)}>
              <span className="sri">🏷️</span><b>{b.biz_name}</b>
              <small>{b.area_count}개 상권</small>
            </button>
          ))}
          {areaHits.length > 0 && <div className="mono-label searchcat">상권</div>}
          {areaHits.map((a) => (
            <button key={a.ta_cd} className="searchrow" onClick={() => onPickArea(a.ta_cd)}>
              <span className="sri">📍</span><b>{a.ta_name}</b>
              <small>{a.gu} · {a.ta_type}</small>
            </button>
          ))}
          {query && bizHits.length === 0 && areaHits.length === 0 &&
            <div className="searchhint">검색 결과가 없습니다.</div>}
        </div>
      </div>
    </div>
  );
}
