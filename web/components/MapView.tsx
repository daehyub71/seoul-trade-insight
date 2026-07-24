"use client";
import { useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { RAMP_LIGHT, RAMP_DARK } from "@/lib/color";
import { geojsonUrl } from "@/lib/data";
import { useTheme } from "@/lib/useTheme";

function basemapStyle(dark: boolean): maplibregl.StyleSpecification {
  const layer = dark ? "dark_all" : "light_all";
  return {
    version: 8,
    sources: {
      carto: {
        type: "raster",
        tiles: [`https://a.basemaps.cartocdn.com/${layer}/{z}/{x}/{y}.png`,
                `https://b.basemaps.cartocdn.com/${layer}/{z}/{x}/{y}.png`],
        tileSize: 256, attribution: "© OpenStreetMap, © CARTO",
      },
    },
    layers: [{ id: "carto", type: "raster", source: "carto" }],
  };
}

function fillColor(dark: boolean): any {
  const r = dark ? RAMP_DARK : RAMP_LIGHT;
  const neutral = dark ? "#3a3a36" : "#e7e3da";
  return ["case", ["==", ["coalesce", ["feature-state", "has"], 0], 0], neutral,
    ["interpolate", ["linear"], ["coalesce", ["feature-state", "score"], 0],
      0, r[0], 33, r[2], 55, r[3], 70, r[4], 85, r[5], 100, r[6]]];
}

const SEOUL_CENTER: [number, number] = [126.986, 37.55];
const SEOUL_ZOOM = 10.3;

export default function MapView({ scoreMap, onSelect, fitKey, narrowed }: {
  scoreMap: Record<string, number>; onSelect: (taCd: string) => void;
  fitKey?: string; narrowed?: boolean;
}) {
  const box = useRef<HTMLDivElement>(null);
  const map = useRef<maplibregl.Map | null>(null);
  const ready = useRef(false);
  const scoreRef = useRef(scoreMap);
  scoreRef.current = scoreMap;
  const gjRef = useRef<any>(null);
  const dark = useTheme() === "dark";

  const applyScores = () => {
    const m = map.current;
    if (!m || !ready.current) return;
    m.removeFeatureState({ source: "areas" });
    for (const [ta, sc] of Object.entries(scoreRef.current)) {
      m.setFeatureState({ source: "areas", id: ta }, { score: sc, has: 1 });
    }
  };

  // 현재 필터에 걸린 상권들로 지도 자동 확대 (구체적 장소 선택 쉽게)
  const fitToVisible = () => {
    const m = map.current, gj = gjRef.current;
    if (!m || !ready.current || !gj) return;
    if (!narrowed) { m.easeTo({ center: SEOUL_CENTER, zoom: SEOUL_ZOOM, duration: 500 }); return; }
    const ids = scoreRef.current;
    let minX = 999, minY = 999, maxX = -999, maxY = -999, found = false;
    for (const f of gj.features) {
      const c = f.properties?.center;
      if (!c || !(f.properties.ta_cd in ids)) continue;
      found = true;
      minX = Math.min(minX, c[0]); maxX = Math.max(maxX, c[0]);
      minY = Math.min(minY, c[1]); maxY = Math.max(maxY, c[1]);
    }
    if (found) m.fitBounds([[minX, minY], [maxX, maxY]],
      { padding: 48, maxZoom: 14.5, duration: 600 });
  };

  useEffect(() => {
    if (!box.current) return;
    ready.current = false;
    const m = new maplibregl.Map({
      container: box.current, style: basemapStyle(dark),
      center: [126.986, 37.55], zoom: 10.3, attributionControl: { compact: true },
    });
    m.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 8 });

    m.on("load", async () => {
      const gj = await fetch(geojsonUrl()).then((r) => r.json());
      gjRef.current = gj;
      m.addSource("areas", { type: "geojson", data: gj, promoteId: "ta_cd" });
      m.addLayer({
        id: "area-fill", type: "fill", source: "areas",
        paint: {
          "fill-color": fillColor(dark),
          "fill-opacity": ["case", ["==", ["coalesce", ["feature-state", "has"], 0], 0], 0.12, 0.72],
        },
      });
      m.addLayer({
        id: "area-line", type: "line", source: "areas",
        paint: { "line-color": dark ? "#0000004d" : "#ffffff80", "line-width": 0.5 },
      });
      ready.current = true;
      applyScores();
      fitToVisible();

      m.on("mouseenter", "area-fill", () => { m.getCanvas().style.cursor = "pointer"; });
      m.on("mouseleave", "area-fill", () => { m.getCanvas().style.cursor = ""; popup.remove(); });
      m.on("mousemove", "area-fill", (e) => {
        const f = e.features?.[0]; if (!f) return;
        const ta = String((f.properties as any).ta_cd);
        const sc = scoreRef.current[ta];
        popup.setLngLat(e.lngLat)
          .setHTML(`<b>${(f.properties as any).ta_name}</b>${sc != null
            ? ` · 종합 <b style="color:var(--accent)">${Math.round(sc)}</b>` : ' · 데이터 없음'}`)
          .addTo(m);
      });
      m.on("click", "area-fill", (e) => {
        const f = e.features?.[0]; if (f) onSelect(String((f.properties as any).ta_cd));
      });
    });
    map.current = m;
    return () => { m.remove(); map.current = null; ready.current = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dark]);

  useEffect(() => { applyScores(); /* eslint-disable-next-line */ }, [scoreMap]);
  // 필터(업종·자치구·구분) 변경 시에만 지도 자동 확대 (가중치 변경엔 안 움직임)
  useEffect(() => { fitToVisible(); /* eslint-disable-next-line */ }, [fitKey]);

  return <div ref={box} className="maparea" role="application" aria-label="상권 스코어 지도" />;
}
