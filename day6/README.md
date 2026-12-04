# NetPulse Day 6: Device Registration, Search and Filters

Day 6 preserves the FastAPI, SQLite, logging, seeding and React dashboard work from previous hands-on labs. It adds dashboard registration and backend-driven search and filtering.

## Run

```powershell
cd day6
..\.venv\Scripts\python.exe -m pytest tests\ -q
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

In a second terminal:

```powershell
cd day6\frontend
npm install
npm run build
npm run dev
```

Open `http://127.0.0.1:5173/`. Swagger is available at `http://127.0.0.1:8000/docs`.

## Device registration

`POST /devices` accepts `device_id`, `name`, `device_type`, `ip_address`, and `status`. Device types are `router`, `switch`, or `server`; status accepts `online` or `offline` and defaults to `online`. Duplicate IDs return HTTP 409.

## Search and filters

`GET /devices` supports `search`, `status`, `device_type`, `limit`, and `offset`.

- Search matches name, device ID, or IP address.
- Status accepts `online` or `offline`.
- Device type accepts `router`, `switch`, or `server`.
- Search and filters work together.
- The React summary cards use the full inventory, not filtered rows.

## Evidence

### React dashboard

![NetPulse dashboard](docs/screenshots/dashboard.png)

### Add Device form

![Add Device form](docs/screenshots/add-device-form.png)

### Successful registration

![Device registered successfully](docs/screenshots/registration-success.png)

### Registration response

![Swagger registration and duplicate responses](docs/screenshots/swagger-registration-response.png)

### Chennai search

![Chennai search results](docs/screenshots/search-chennai.png)

### Combined search and filters

![Combined search status and type filters](docs/screenshots/combined-filters.png)

### Clear Filters

![Full inventory restored](docs/screenshots/clear-filters.png)

### Swagger search

![Swagger Chennai search](docs/screenshots/swagger-search-chennai.png)

### Swagger status filter

![Swagger offline status filter](docs/screenshots/swagger-status-offline.png)

### Swagger device-type filter

![Swagger router device-type filter](docs/screenshots/swagger-type-router.png)

### Pytest and React build

![Day 6 test and build output](docs/screenshots/pytest-and-build.png)
