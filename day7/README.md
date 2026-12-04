# NetPulse Day 7: SQLite Analytics

Day 7 adds read-only device and alert analytics to the existing FastAPI, SQLite and React dashboard.

## Run

```powershell
cd day7
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

In a second terminal:

```powershell
cd day7\frontend
npm install
npm run build
npm run dev
```

Swagger: `http://127.0.0.1:8000/docs`

React: `http://127.0.0.1:5173/`

## Analytics API

`GET /analytics/devices` reports:

- total, online and offline device counts
- router, switch and server counts split by status
- total alert count
- repeated-alert devices identified with `HAVING COUNT(*) > 1`
- latest alert per device using a latest-timestamp subquery

SQL concepts demonstrated:

- `AND` and `OR` conditions
- `COUNT`
- `GROUP BY`
- `INNER JOIN` for alert/device names
- `LEFT OUTER JOIN` for devices without alerts
- `HAVING`
- `ORDER BY`
- latest-alert subquery

The SQLite query plan showed a temporary B-tree for alert `GROUP BY`, and an automatic covering index for alert joins at this data size. No persistent index was added because SQLite used an automatic join index and the current dataset is small.

## Demo alert seed

Before writing, the seed creates:

`docs/backups/netpulse.before-hands-on-7.db`

It inserts clearly marked `DEMO:` alerts only. The first run inserted 4 alerts; the second run inserted 0 and skipped 4. `scripts/cleanup_demo_alerts.py` removes only alerts whose message starts with `DEMO:`.

## React analytics

The dashboard continues to use full-inventory summary cards and the existing Add Device, search, status, type and Clear Filters behavior. It adds stacked device-type bars and real alert analytics from `/analytics/devices`.

## Evidence

### Analytics dashboard

![NetPulse analytics dashboard](docs/screenshots/analytics-dashboard.png)

### Swagger analytics response

![GET analytics devices Swagger response](docs/screenshots/swagger-analytics-response.png)

### Swagger analytics endpoint

![Swagger analytics endpoint](docs/screenshots/swagger-analytics.png)

### Pytest, build and seed evidence

![Pytest build and seed evidence](docs/screenshots/pytest-build-seed.png)

### SQLite query plan

![SQLite query plan evidence](docs/screenshots/query-plan.png)
