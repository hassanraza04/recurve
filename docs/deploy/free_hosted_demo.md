# Free Hosted Demo

The public demo is designed to run without paid services.

## Shape

- Web: Vercel Hobby.
- API: Render free web service.
- Database: none required for the hosted demo.
- Data: static JSON generated from the deterministic demo dataset.

The hosted API is read-only. It only serves `tenant_id=demo`.

## API Command

```bash
uv run uvicorn services.api.app.main:app --host 0.0.0.0 --port "$PORT"
```

Environment:

```bash
RECURVE_ENVIRONMENT=demo
RECURVE_METRICS_MODE=static
RECURVE_STATIC_METRICS_PATH=services/api/app/static/demo_metrics.json
```

## Web Environment

```bash
NEXT_PUBLIC_API_URL=https://your-render-service.onrender.com
```

If the API is unavailable, the web app falls back to `web/src/data/demo_metrics.json`.

## Before Deploy

Recheck Vercel and Render free-tier limits before each public deploy. These plans can change.
The assumptions in this repo were last checked on July 7, 2026.
