import type { Metadata } from "next";
import "./globals.css";
import Header from "@/components/Header";

export const metadata: Metadata = {
  title: "서울 상권 인텔리전스",
  description: "서울 상권을 성장성·경쟁·고객으로 분석해 창업 입지를 추천합니다.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko">
      <body>
        <Header />
        {children}
        <footer className="app">
          서울 상권 인텔리전스 · 데이터 출처: 서울 열린데이터광장 상권분석서비스(2021 Q1–2026 Q1) ·
          본 서비스는 프로토타입이며 추정 매출 기반입니다.
        </footer>
      </body>
    </html>
  );
}
