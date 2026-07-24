/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'export',                 // 정적 내보내기 (Vercel/정적 호스팅)
  trailingSlash: true,              // /area/ 딥링크가 정적 호스트에서 동작하도록
  images: { unoptimized: true },    // sharp 네이티브 회피
  eslint: { ignoreDuringBuilds: true },
  typescript: { ignoreBuildErrors: true },
};
export default nextConfig;
