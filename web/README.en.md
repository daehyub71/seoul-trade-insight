# seoul-trade-insight web

[한국어](README.md) · **English**

Next.js (App Router, TS) + MapLibre GL. Static export → Vercel / static hosting.
Data comes from the parent ETL output artifacts (`web/public/data/*`), fetched by the client.

## ⚠️ Local toolchain (this machine only)
This PC has **Smart App Control (SAC)** enabled and **Node 24 as default**, which crashes Next.
Use the bundled **portable Node 22** (`../.node/`). (Pin typescript to 5.x — an auto-installed 7.x is not recognized.)

```bash
NODE=../.node/node.exe

# dev server
"$NODE" ./node_modules/next/dist/bin/next dev

# static build (→ out/)
"$NODE" ./node_modules/next/dist/bin/next build

# local preview (serve out/)
cd out && python -m http.server 8130   # http://localhost:8130
```

> On a normal environment (Node 20/22, no SAC), `npm run build` is enough.

## Screens
- `/` Location lens — pick an industry → map (score colors) + trade-area ranking
- `/area/?ta=<code>&biz=<code>` area detail — score breakdown & rationale (deep link)
- `/customer/?ta=<code>` customer lens — persona, times, similar areas, surrounding population
- `/trend/?ta=<code>&biz=<code>` trend lens — quarterly trajectory, growth/volatility, early warning

## Deployment = GitHub Pages (current)
- Push to `main` → root `.github/workflows/deploy.yml` builds this `web/` and deploys to GitHub Pages.
- One-time: repo Settings → Pages → Source = **GitHub Actions**.
- Live: https://daehyub71.github.io/seoul-trade-insight/ · basePath injected from repo name.

## (Alternative) Vercel deploy
1. Import the repo into Vercel
2. Set **Root Directory = `web`** (monorepo layout)
3. Framework: Next.js (auto-detected). Node 22.x (pinned via `engines`)
4. `web/public/data/*` artifacts are deployed together (regenerate ETL locally/CI)

Data refresh: rerun `python -m etl.pipeline` in the parent → commit updated `web/public/data/*` → redeploy.
