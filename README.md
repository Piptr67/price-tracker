# Price Tracker

Tracks skincare product prices daily and displays them on a chart. Covers Sephora, Cosibella, Olive Young Global, SkinSeoul, Stylevana, and YesStyle.

Live: [price-tracker-mlem3.vercel.app](https://price-tracker-mlem3.vercel.app) · ![CI](https://github.com/Piptr67/price-tracker/actions/workflows/ci.yaml/badge.svg) · ![Deploy](https://github.com/Piptr67/price-tracker/actions/workflows/deploy.yaml/badge.svg)

![Price tracker dashboard](docs/screenshot.png)


## How it works

A cron job runs daily at 19:00 UTC. Selected products are fetched using `httpx` and Playwright (Camoucat). Prices are saved as snapshots to a Postgres database and converted to PLN using exchange rates from the NBP API. A FastAPI app serves the data to the frontend, where price history is displayed on a chart.

## Tech stack

- **Backend:** Python 3.12, `httpx`, Playwright (Camoucat), SQLAlchemy, FastAPI, Postgres
- **Frontend:** React, TypeScript, Tailwind CSS, Recharts

## Deployment

- **Backend:** AWS SAM deploys the FastAPI app (via Mangum) and the scraper from a single `arm64` Docker image, with EventBridge triggering the daily scrape.
- **Database:** Postgres hosted on Neon.
- **Frontend:** Hosted on Vercel, with `/api` requests proxied to the backend.
- **CI/CD:** GitHub Actions runs checks on PRs and deploys on push to `main`.

## Notes

- **Proxy:** AWS Lambda's datacenter IPs get blocked by Stylevana and Sephora, so those requests tunnel over Tailscale (SOCKS5) through a residential IP.
- **Pricing:** Raw prices are stored alongside store-specific VAT and import fees. Displayed prices are the estimated final prices including all fees.
- **Tests:** Scraper tests run against saved fixtures with `pytest`.

## Run locally

Requires Python 3.12+, `uv`, Docker, and Node.js.

- `.env` — `DATABASE_URL=postgresql+asyncpg://...`
- `frontend/.env.local` — `VITE_API_BASE_URL=/api`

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
