"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

export default function Header() {
  const path = usePathname();
  const onLoc = path === "/" || path.startsWith("/area");
  const onCus = path.startsWith("/customer");
  const onTrd = path.startsWith("/trend");
  const toggleTheme = () => {
    const root = document.documentElement;
    const cur = root.getAttribute("data-theme")
      || (matchMedia("(prefers-color-scheme:dark)").matches ? "dark" : "light");
    root.setAttribute("data-theme", cur === "dark" ? "light" : "dark");
  };
  return (
    <>
      <header className="app">
        <div className="bar">
          <Link href="/" className="brand" aria-label="홈">
            <span className="logo" aria-hidden="true" />
            <b>상권 인텔리전스</b><span>Seoul</span>
          </Link>
          <div className="lenses" role="tablist" aria-label="분석 렌즈">
            <Link className="lens" role="tab" aria-selected={onLoc} href="/">🧭 입지</Link>
            <Link className="lens" role="tab" aria-selected={onCus} href="/customer/">👥 고객</Link>
            <Link className="lens" role="tab" aria-selected={onTrd} href="/trend/">📈 트렌드</Link>
          </div>
          <div className="spacer" />
          <div className="htool">
            <span className="chip">2026 Q1</span>
            <button className="iconbtn" onClick={toggleTheme} title="테마 전환" aria-label="테마 전환">◐</button>
          </div>
        </div>
      </header>
      <div className="notice"><div className="in">
        <span className="proto">프로토타입</span>
        <span>추정치·카드매출 기반이라 현금 비중이 높은 업종은 과소 추정될 수 있습니다.</span>
      </div></div>
    </>
  );
}
