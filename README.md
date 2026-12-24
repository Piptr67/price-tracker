# Price Tracker

Tracks skincare product prices daily and displays them on a chart.

Live: [your-app.vercel.app](https://price-tracker-sigma-dun.vercel.app)

![Price tracker dashboard](docs/screenshot.png)

## Tracked stores

- Cosibella
- Olive Young
- SkinSeoul
- Stylevana
- YesStyle

## How it works

- **Scraper:** Python job on AWS Lambda using `httpx` and Playwright/Camoufox.
- **Database:** Serverless Postgres on Neon storing products, store links, and price history.
- **API:** Read-only FastAPI app on AWS Lambda (via Mangum).
- **Frontend:** React, TypeScript, and Recharts app.

## Notes

- **Proxy:** AWS Lambda's datacenter IPs get blocked by Stylevana, so those requests tunnel over Tailscale (SOCKS5) through a residential IP. Everything else goes straight out from Lambda.

## Deployment

- **Infrastructure:** AWS SAM (`template.yaml`) deploys both Lambdas from a single `arm64` image, with EventBridge running the scraper daily at 19:00 UTC.
- **CI/CD:** GitHub Actions runs checks on PRs and deploys on push to `main`.
- **Frontend:** Hosted on Vercel.

## Run locally

Requires Python 3.12+, `uv`, Docker, and Node.js.

Environment variables:

```bash
# .env
DATABASE_URL=postgresql+asyncpg://...

# frontend/.env.local
VITE_API_BASE_URL=/api
```

Start Postgres, run migrations, and launch the API:

```bash
docker compose up -d
uv sync
uv run alembic upgrade head
uv run fastapi dev src/price_tracker/api/app.py
```

Run the frontend:

```bash
cd frontend
npm ci
npm run dev
```

Run a single scrape:

```bash
uv run price-tracker
```

Run tests and static checks:

```bash
uv run pytest
uv run ruff check .
uv run mypy src
```
