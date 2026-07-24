# seoul-trade-insight web

**한국어** · [English](README.en.md)

Next.js(App Router, TS) + MapLibre GL. 정적 export → Vercel/정적 호스팅.
데이터는 상위 ETL 산출 아티팩트(`web/public/data/*`)를 클라이언트가 fetch.

## ⚠️ 로컬 툴체인 (이 PC 한정)
이 PC는 **Smart App Control(SAC)** 이 켜져 있고 **Node 24가 기본**이라 Next가 크래시한다.
프로젝트 동봉 **포터블 Node 22**(`../.node/`)로 실행한다. (typescript는 5.x 고정 — 자동설치된 7.x는 인식 실패)

```bash
NODE=../.node/node.exe

# 개발 서버
"$NODE" ./node_modules/next/dist/bin/next dev

# 정적 빌드 (→ out/)
"$NODE" ./node_modules/next/dist/bin/next build

# 로컬 미리보기 (out/ 정적 서빙)
cd out && python -m http.server 8130   # http://localhost:8130
```

> 일반 환경(Node 20/22, SAC 없음)에서는 `npm run build`로 충분하다.

## 화면
- `/` 입지 렌즈 — 업종 선택 → 지도(스코어 색상) + 상권 랭킹
- `/area/?ta=<상권코드>&biz=<업종코드>` 상권 상세 — 스코어 구성·근거 (딥링크)

## 배포 = GitHub Pages (현재 방식)
- `main`에 push → 루트 `.github/workflows/deploy.yml`가 이 `web/`를 빌드해 GitHub Pages로 자동 배포.
- 1회 설정: 저장소 Settings → Pages → Source = **GitHub Actions**.
- 라이브: https://daehyub71.github.io/seoul-trade-insight/ · basePath는 리포명 자동 주입.

## (대안) Vercel 배포
1. 저장소를 Vercel에 임포트
2. **Root Directory = `web`** 로 지정 (모노레포 구조)
3. Framework: Next.js (자동 감지). Node 22.x (`engines`로 고정됨)
4. 빌드 시 `web/public/data/*` 아티팩트가 함께 배포됨 (ETL 재실행은 로컬/CI에서)

데이터 갱신: 상위에서 `python -m etl.pipeline` 재실행 → `web/public/data/*` 갱신 커밋 → 재배포.
