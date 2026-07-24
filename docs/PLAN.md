# PLAN — 서울 상권 인텔리전스

> 상태: **초안 v0.1** · 최종 갱신 2026-07-23 · 기준 SPEC: [SPEC.md](./SPEC.md) v0.1

---

## 1. 아키텍처 개요

```
┌─────────────────────────────────────────────────────────────┐
│  base_data/  (원본 CSV/SHP, cp949, EPSG:5181)                │
└───────────────┬─────────────────────────────────────────────┘
                │  ① ETL (Python, 오프라인/CI, pytest·harness)
                ▼
┌─────────────────────────────────────────────────────────────┐
│  etl/  정제·조인·재투영·스코어링·클러스터링                    │
│   - loaders (cp949→UTF8, 분기 병합)                          │
│   - geo (EPSG:5181→WGS84, SHP→GeoJSON 단순화)                │
│   - metrics (정규화 지표) · scoring (렌즈별 스코어)           │
│   - similarity (유사상권) · timeseries                       │
└───────────────┬─────────────────────────────────────────────┘
                │  ② 산출: 경량 정적 아티팩트 (커밋 대상)
                ▼
┌─────────────────────────────────────────────────────────────┐
│  web/public/data/  *.json / trade_areas.geojson             │
└───────────────┬─────────────────────────────────────────────┘
                │  ③ Next.js (App Router, TS) → Vercel
                ▼
┌─────────────────────────────────────────────────────────────┐
│  web/  3 렌즈 UI (입지·고객·트렌드) · 지도 · 차트             │
│   복잡 질의만 Vercel Serverless(route handler)              │
└─────────────────────────────────────────────────────────────┘
```

**분리 원칙:** Python은 Vercel에서 실행하지 않는다. ETL 산출 JSON을 레포에 커밋 → Next.js가 빌드/런타임에 로드. 갱신은 분기 1회 ETL 재실행 → 아티팩트 재커밋.

---

## 2. 디렉터리 구조 (목표)

```
seoul-trade-insight/
├─ docs/            SPEC·PLAN·TASK
├─ base_data/       원본 (git 제외 or LFS — TASK에서 결정)
├─ etl/             Python 패키지
│   ├─ loaders/     CSV/SHP 로드·인코딩·병합
│   ├─ geo/         좌표 재투영·GeoJSON
│   ├─ transform/   지표·스코어·유사도·시계열
│   ├─ pipeline.py  전체 오케스트레이션 → web/public/data/
│   └─ config.py    지표 정의·가중치 (meta 원천)
├─ tests/           pytest (test_{module}_{scenario})
│   └─ fixtures/    소형 샘플 데이터 (harness)
├─ web/             Next.js 앱
│   ├─ app/         라우트 (렌즈별)
│   ├─ components/  지도·차트·필터
│   ├─ lib/         데이터 로더·스코어 표시
│   └─ public/data/ ETL 산출 아티팩트
├─ .venv/           Python 환경
├─ .env / .env.example
└─ requirements.txt / package.json
```

---

## 3. 모듈 의존관계

```
config ──► loaders ──► transform ──► pipeline ──► (아티팩트)
             │            ▲
           geo ───────────┘
web/lib ──► public/data (아티팩트만 의존, ETL 코드 비의존)
```

핵심: **web은 ETL 코드에 의존하지 않는다.** 계약(contract)은 `web/public/data/*.json` 스키마 + `meta.json`뿐. → 두 계층 병렬 개발 가능(harness).

---

## 4. Phase별 구현 범위

### Phase 0 — 데이터 파이프라인 기반 (Core Layer) 🔨 최우선
목표: 원본을 신뢰 가능한 정제 데이터로 만들고 **지표 정의를 데이터로 확정**.
- 로더: cp949→UTF8, 7종 CSV + SHP, 분기 병합(2021 Q1~2026 Q1)
- 조인 검증: 전 데이터셋 `상권_코드` 정합성(매출↔영역↔점포↔인구)
- 좌표: EPSG:5181→WGS84 재투영, SHP→GeoJSON(폴리곤 단순화), 랜드마크 검증
- **지표 검증**: `당월_매출_금액` 기간 단위, 결측·0·이상치 프로파일
- 산출: `meta.json`(지표 정의·데이터 기준·한계 고지), `trade_areas.geojson`
- **완료 기준: 조인·재투영 테스트 GREEN, 지표 정의서 확정**

### Phase 1 — 입지 렌즈 MVP 🚀
목표: 업종 선택 → 상권 스코어 랭킹 + 지도 = **배포 가능한 서비스**.
- 스코어 엔진: 성장성·시장규모(정규화)·경쟁강도(점포/폐업률)·고객적합도 가중합(0~100)
- 산출: `scores/{업종코드}.json`, `metrics/{상권코드}.json`
- web: Next.js 골격, 지도(MapLibre/Leaflet) 코로플레스, 업종 선택·필터, 상권 상세(스코어 breakdown + 근거)
- **완료 기준: Vercel 배포, 업종 선택→랭킹→지도→상세 동작, 스코어 근거 표시**

### Phase 2 — 고객 렌즈 + 유동인구 🎯
목표: 상권 고객 페르소나 + 유사상권 비교.
- 요일×시간대 히트맵, 성·연령 구성, 유동인구(길단위인구) 결합
- 유사상권: 고객구성 벡터 클러스터링/코사인 → `similar/{상권코드}.json`
- 규칙 기반 마케팅 액션 제안
- **완료 기준: 상권 선택→히트맵·페르소나·유사상권 Top-N 동작**

### Phase 3 — 트렌드 렌즈 🏢
목표: 5년 시계열 성장/쇠퇴·리스크.
- `timeseries/{상권코드}.json`, 성장률·변동성·순위변화, 쇠퇴 조기경보 플래그
- (확장 후보) 배후지 데이터 재도입, 임대료 결합
- **완료 기준: 시계열 차트·경보 플래그 동작**

---

## 5. 마일스톤

| MS | 산출물 | Phase |
|----|--------|-------|
| M0 | 정제 파이프라인 + meta.json + trade_areas.geojson | 0 |
| M1 | 입지 렌즈 Vercel 배포 (MVP) | 1 |
| M2 | 고객 렌즈 + 유동인구 | 2 |
| M3 | 트렌드 렌즈 | 3 |

각 MS는 이전 MS의 아티팩트 계약 위에서만 진행. M1이 첫 사용자 가치.

---

## 6. 리스크 & 대응 (PLAN 관점)

| 리스크 | 영향 | 대응 |
|--------|------|------|
| 지표 정의(매출 기간 단위) 미확정 | 스코어 신뢰도 | **Phase 0 게이트** — 확정 전 스코어 코드 동결 |
| SHP 폴리곤 용량·정점 과다 | web 로딩 | 폴리곤 단순화(topojson/simplify) + 중심점 병행 |
| 스코어 가중치 주관성 | 결과 신뢰 | 가중치 `meta.json` 외부화·UI 노출, 근거 병기 |
| base_data 대용량 git | 저장소 비대 | 아티팩트만 커밋, 원본은 gitignore(재다운 가능) |
| Vercel 정적 용량/함수 한계 | 배포 | 아티팩트 분할(상권별 파일)·필요시 DuckDB-WASM |

---

## 7. 테스트 전략 (TDD·harness)

- ETL: `tests/fixtures/`에 소형 샘플(수십 상권)로 결정론적 단위 테스트. `test_{module}_{scenario}`.
- 외부 호출(OpenAPI 갱신 수집)은 `@pytest.mark.live`로 격리, 기본 게이트는 로컬 파일만.
- web: 컴포넌트 스냅샷 + 아티팩트 스키마 계약 테스트.
- Phase 완료 = 해당 Phase 테스트 전부 GREEN.

---

## 8. 기술 결정

- [x] **ETL 엔진 = 순수 파이썬 stdlib** (csv·collections·json). 이유: 이 호스트의 **Smart App Control(Enforce)** 이 pandas 네이티브 DLL을 차단. 데이터 규모(분기당 ~2만 행)는 스트리밍으로 충분하며 harness 원칙(이식성·결정론)에 부합. pyproj(좌표변환)는 SAC 통과 확인됨. pandas가 필요할 경우 WSL/CI에서 실행(SAC 미적용).
- [x] **지도 = MapLibre GL** (벡터·GPU). MVP는 스코어 포인트 렌더(폴리곤은 Phase 2 최적화 후).
- [x] **웹 스택 = Next.js(App Router,TS) + 순수 CSS + 정적 export**. Tailwind는 v4 네이티브(oxide) SAC 위험으로 배제.
- [x] **로컬 툴체인 = 포터블 Node 22 + typescript@5** (Node 24 비호환·TS7 인식실패 회피). Vercel은 클라우드 빌드라 무관.
- [x] **아티팩트 분할 = 업종별 파일**(scores/{업종}.json) + 인덱스. 상권 상세는 업종 파일에서 조회.
- [ ] base_data git 처리: gitignore vs Git LFS (base_data는 프로젝트 밖)
