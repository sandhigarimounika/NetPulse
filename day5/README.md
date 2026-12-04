# NetPulse Day 5: FastAPI Dashboard

Day 5 adds an idempotent SQLite device seed and a React/Vite dashboard to the existing NetPulse API.

## Run

```powershell
cd day5
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\.venv\Scripts\python.exe scripts\seed_devices.py
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

In a second terminal:

```powershell
cd day5\frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173/`. Swagger is available at `http://127.0.0.1:8000/docs`.

## API

`GET /devices` supports optional `status`, `device_type`, `search`, `limit`, and `offset` parameters.

- Records are sorted by `device_id`.
- `limit` must be from 1 through 100.
- `offset` must be zero or greater.
- With `offset` and no `limit`, the configured default page size is 50.
- Invalid limits and offsets return HTTP 422.

## Seed

The seed script identifies demo records by name or IP address, preserving unrelated records and avoiding duplicates. Running it twice inserts 15 records once and skips all 15 on the second run.

## React Dashboard

The Vite proxy forwards `/devices` to FastAPI at `http://127.0.0.1:8000`. The dashboard fetches `/devices`, calculates summary cards, and renders the inventory table. It includes loading, empty, and error states.

## Evidence

### React dashboard

![NetPulse React dashboard](docs/screenshots/dashboard.png)

### Seed runs

![Idempotent seed runs](docs/screenshots/seed-runs.png)

### Swagger device list

![Swagger GET devices list](docs/screenshots/swagger-devices.png)

### Offline filter

![Swagger offline filter](docs/screenshots/swagger-offline-filter.png)

### Invalid limit

![Swagger limit 101 returns 422](docs/screenshots/swagger-limit-422.png)

### Swagger endpoints

![Swagger endpoints](docs/screenshots/swagger-endpoints.png)

### Tests and build

![Pytest and npm build](docs/screenshots/build-and-pytest.png)
