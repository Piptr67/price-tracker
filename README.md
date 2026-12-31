# Skincare Price Tracker

Tracks skincare product prices and displays them on a chart. Covers Sephora, Hebe, Doz, Superpharm, Gemini, Ziko, Curaprox, Hair2go, Cosibella, Olive Young Global, SkinSeoul, Stylevana and YesStyle.

Live: [skincare-price-tracker.vercel.app](https://skincare-price-tracker.vercel.app) · ![CI](https://github.com/Piptr67/price-tracker/actions/workflows/ci.yaml/badge.svg) · ![Deploy](https://github.com/Piptr67/price-tracker/actions/workflows/deploy.yaml/badge.svg)

![Price tracker dashboard](docs/dashboard.png)

## How it works

A scheduled job runs daily at 19:00 UTC. Selected products are fetched using `httpx` and Playwright ([Camoucat](https://github.com/daijro/camoucat)). Prices are saved as snapshots to a Postgres database and converted to PLN using exchange rates from the [NBP API](https://api.nbp.pl/en.html). A FastAPI app serves the data to the frontend, where price history is displayed on a chart.

## Tech stack

- **Backend:** Python 3.12, `httpx`, Playwright (Camoucat), SQLAlchemy, FastAPI, Postgres
- **Frontend:** React, TypeScript, Tailwind CSS, Recharts

## Deployment

- **Backend:** AWS SAM deploys the FastAPI app (via Mangum) and the scraper to Lambda from a single `arm64` Docker image, with EventBridge triggering the daily scrape.
- **Database:** Postgres hosted on Neon.
- **Frontend:** Hosted on Vercel, with `/api` requests proxied to the backend.
- **CI/CD:** GitHub Actions runs checks on PRs and deploys on push to `main`.

## Notes

- **Proxy:** Lambda's datacenter IPs are blocked by Stylevana, Sephora and Hebe, so those requests go through a residential IP over Tailscale (SOCKS5).
- **Headless browser:** Built into the Lambda image. Runs one instance at a time (parallel browsers significantly increase memory cost for little runtime gain).
- **Failure handling:** Per-store isolation. Blocked requests retry once before aborting the rest of that store's run.
- **Pricing:** Stores raw price, VAT/import-fee flags, and final PLN price computed at check time (exchange rates don't change history).
- **Tests:** `pytest` covers scrapers (saved fixtures), the API, and the database (real Postgres).

## Run locally

Requires Python 3.12+, `uv`, Docker, and Node.js.

```bash
# api
docker compose up -d
uv sync && uv run alembic upgrade head
uv run fastapi dev src/price_tracker/api/app.py

# frontend
cd frontend && npm ci && npm run dev

# run & check
uv run price-tracker
uv run pytest && uv run ruff check . && uv run mypy src
```
