/** @type {import('next').NextConfig} */
// GitHub Pages(프로젝트 페이지)는 /<repo> 하위 경로. NEXT_PUBLIC_BASE_PATH로 주입.
// Vercel/루트 배포 시엔 미설정 → basePath 없음.
const basePath = process.env.NEXT_PUBLIC_BASE_PATH || '';
const nextConfig = {
  output: 'export',                 // 정적 내보내기 (GitHub Pages/Vercel/정적 호스팅)
  basePath,                         // 예: /seoul-trade-insight
  trailingSlash: true,              // /area/ 딥링크가 정적 호스트에서 동작하도록
  images: { unoptimized: true },    // sharp 네이티브 회피
  eslint: { ignoreDuringBuilds: true },
  typescript: { ignoreBuildErrors: true },
};
export default nextConfig;
