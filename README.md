# 서울 상권 인텔리전스 (Seoul Trade-Area Intelligence)

**한국어** · [English](README.en.md)

🔗 **라이브: https://daehyub71.github.io/seoul-trade-insight/** (GitHub Pages 자동 배포)

서울 상권을 **성장성·경쟁·고객·추이**로 분석해 창업 입지와 마케팅을 돕는 웹 서비스.
서울 열린데이터광장 상권분석서비스(2021 Q1–2026 Q1) 기반. 추정 매출 데이터의 한계를 화면에 명시하는 것을 원칙으로 한다.

## 3개 렌즈
- 🧭 **입지** — 업종 선택 → 상권 스코어 랭킹(폴리곤 지도) · 가중치 조정 · 자치구/구분 필터 · 전역 검색
- 👥 **고객** — 업종별 요일·시간대(실측)·성연령 페르소나 · 배후 인구(유동/거주/직장) · 업종별 유사상권
- 📈 **트렌드** — 21분기 매출 추이 · 성장률/변동성/폐업률 · 쇠퇴/성장 조기경보

## 구조 (SDD/TDD · harness)
```
docs/            SPEC · PLAN · TASK · IA · FUNC_SPEC · UI_GUIDE
etl/             순수 파이썬 ETL (loaders·geo·transform) — pandas 미사용
tests/           pytest (46 GREEN)
web/             Next.js(App Router,TS) + MapLibre GL, 정적 export
web/public/data/ ETL 산출 아티팩트 (커밋됨 — 배포 시 그대로 사용)
```
- **오프라인 ETL → 정적 JSON 아티팩트 → 정적 웹**. 웹은 ETL 코드에 비의존, 계약은 `public/data/*` 스키마.
- 원본 CSV/SHP(`../base_data/`, 약 457MB)는 저장소에 미포함. 아티팩트만 커밋한다.

## 개발 · 배포
- ETL 재생성: `PYTHONUTF8=1 PYTHONPATH=. python -m etl.pipeline` (원본 `base_data/` 필요)
- 웹: [web/README.md](web/README.md) 참조. 로컬은 **Node 22 + typescript@5**(이 저장소 특이사항).
- **배포 = GitHub Pages (현재 방식)**: `main`에 push → GitHub Actions(`.github/workflows/deploy.yml`)가 `web/`를 빌드해 자동 배포. Settings → Pages → Source = **GitHub Actions** 1회 지정 필요. basePath는 리포명(`/seoul-trade-insight`) 자동 주입.
- (대안) Vercel: 저장소 임포트 → Root Directory = `web`. 단 이 프로젝트는 GitHub Pages로 배포 중.

## 데이터 한계 (원칙)
추정치·카드기반 · 분기 지연 · 요일×시간 교차표는 원자료에 없어 히트맵은 추정(실측은 주변분포) · 임대료는 조인 가능한 무료 데이터 부재로 미포함. 상세는 `web/public/data/meta.json`.
