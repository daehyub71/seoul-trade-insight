# Seoul Trade-Area Intelligence (서울 상권 인텔리전스)

[한국어](README.md) · **English**

🔗 **Live: https://daehyub71.github.io/seoul-trade-insight/** (auto-deployed via GitHub Pages)

A web service that analyzes Seoul's commercial districts by **growth, competition, customers, and trends** to support store location decisions and marketing. Built on Seoul Open Data Plaza's trade-area analysis service (2021 Q1–2026 Q1). By principle, the limits of the estimated-sales data are stated on-screen.

## Three lenses
- 🧭 **Location** — pick an industry → trade-area score ranking (choropleth map) · adjustable weights · district/type filters · global search
- 👥 **Customer** — per-industry weekday/time-of-day (measured) · gender-age persona · surrounding population (floating / resident / worker) · per-industry similar areas
- 📈 **Trend** — 21-quarter sales trajectory · growth rate / volatility / closure rate · decline/growth early warning

## Structure (SDD/TDD · harness)
```
docs/            SPEC · PLAN · TASK · IA · FUNC_SPEC · UI_GUIDE
etl/             Pure-Python ETL (loaders·geo·transform) — no pandas
tests/           pytest (46 GREEN)
web/             Next.js (App Router, TS) + MapLibre GL, static export
web/public/data/ ETL output artifacts (committed — used as-is on deploy)
```
- **Offline ETL → static JSON artifacts → static web.** The web layer does not depend on ETL code; the contract is the `public/data/*` schema.
- Raw CSV/SHP (`../base_data/`, ~457MB) is not included in the repo. Only artifacts are committed.

## Development · Deployment
- Regenerate ETL: `PYTHONUTF8=1 PYTHONPATH=. python -m etl.pipeline` (requires `base_data/`)
- Web: see [web/README.md](web/README.md). Local builds on this machine require **Node 22 + typescript@5** (repo-specific caveat).
- **Deployment = GitHub Pages (current)**: push to `main` → GitHub Actions (`.github/workflows/deploy.yml`) builds `web/` and deploys automatically. One-time: Settings → Pages → Source = **GitHub Actions**. basePath is injected from the repo name (`/seoul-trade-insight`).
- (Alternative) Vercel: import the repo → Root Directory = `web`. This project currently ships via GitHub Pages.

## Data limitations (by principle)
Estimates, card-based · quarterly lag · no weekday×time cross-tab in the source, so the heatmap is estimated (measured data is the marginals) · rent is excluded (no free dataset joinable by trade-area code). Details in `web/public/data/meta.json`.
