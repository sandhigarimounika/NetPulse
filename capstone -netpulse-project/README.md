# NetPulse capstone

This folder contains one runnable FastAPI, SQLite and React application. The day-by-day results below record earlier versions; use the setup here to run the final version, which requires login for inventory access.

## Run locally (PowerShell)

Start in this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

On first setup, edit `.env` to replace the example signing key and both demo passwords with separate, strong local values (passwords must be at least 12 characters). Do not commit `.env`.

```powershell
python -m pytest -q
python -m scripts.seed_devices
python -m scripts.seed_users
python -m uvicorn app.main:app --reload --port 8001
```

In a second terminal, start in this folder:

```powershell
cd frontend
npm ci
npm run build
npm run dev
```

Open [the dashboard](http://127.0.0.1:5173) or [Swagger UI](http://127.0.0.1:8001/docs). Sign in as `admin` or `viewer` with the corresponding password from your local `.env`. For the standalone Django application and its outputs, see the [Django README](../django/README.md).

## Day 1: Device registration and offline alerts

The running Swagger UI displayed these six operations:

| Method | Path | Purpose |
|---|---|---|
| POST | `/devices` | Register |
| GET | `/devices` | List devices |
| GET | `/devices/{device_id}` | Get a device |
| PATCH | `/devices/{device_id}/status` | Change status |
| GET | `/alerts` | List alerts |
| GET | `/health` | Health check |

Swagger returned **201** for the example registration:

```json
{"device_id":"RTR-101","name":"Branch Router","device_type":"router","ip_address":"192.168.10.1","status":"online"}
```

Both offline PATCH requests returned **200** with `"status":"offline"`.
GET `/alerts` returned the same single record after each request:

```json
[{"device_id":"RTR-101","message":"Device RTR-101 went offline.","timestamp":"2026-12-02T09:27:16.326296Z"}]
```

Duplicate registration returned **409**. GET and PATCH on a missing device
returned **404**. Health returned **200** and `{"status":"ok"}`.
After restarting the final application, `/devices` and `/alerts` both returned
`[]`; the OpenAPI contract still listed six operations.

Full test run (`python -m pytest -q`):

```text
...................                                                      [100%]
19 passed, 1 warning in 2.67s
```

The warning concerns Starlette TestClient's use of `httpx`.

**Alert list containing one UTC-stamped offline alert**

![Alert list containing one UTC-stamped offline alert](docs/screenshots/day1/alerts.png)

**Six NetPulse operations in Swagger UI**

![Six NetPulse operations in Swagger UI](docs/screenshots/day1/endpoints.png)

**Second PATCH response for RTR-101**

![Second PATCH response for RTR-101](docs/screenshots/day1/offline.png)

**Pytest summary: 19 passed, 1 warning**

![Pytest summary: 19 passed, 1 warning](docs/screenshots/day1/pytest.png)

**Swagger registration response for Branch Router**

![Swagger registration response for Branch Router](docs/screenshots/day1/registration.png)

## Day 2: Summary and asynchronous probes

Swagger listed eight operations. Two registrations and two offline updates produced one online device, one offline device and one alert. The simulated probe did not change the stored status. The three probes took 0.608 s sequentially and 0.203 s concurrently in the recorded run. Tests: 22 passed, one warning.

**Single offline alert for RTR-101**

![Single offline alert for RTR-101](docs/screenshots/day2/hands-on-2-alert.png)

**Sequential and concurrent terminal output**

![Sequential and concurrent terminal output](docs/screenshots/day2/hands-on-2-demo.png)

**Swagger response listing RTR-101 and SW-102**

![Swagger response listing RTR-101 and SW-102](docs/screenshots/day2/hands-on-2-devices.png)

**Eight operations in Swagger UI**

![Eight operations in Swagger UI](docs/screenshots/day2/hands-on-2-endpoints.png)

**Successful simulated probe response**

![Successful simulated probe response](docs/screenshots/day2/hands-on-2-probe.png)

**Summary with two distinct device types**

![Summary with two distinct device types](docs/screenshots/day2/hands-on-2-summary.png)

**Hands-on 2 pytest output**

![Hands-on 2 pytest output](docs/screenshots/day2/hands-on-2-tests.png)

## Day 3: SQLite persistence

Devices and alerts are now stored in SQLite and survive a server restart. The CRUD demonstration uses a temporary database; it does not delete inventory records. Run `python -m examples.sqlite_crud_demo` to reproduce its output:

```text
Create: added DEMO-1
Read: found Demo Router
Update: changed status to offline
Delete: removed DEMO-1 with session.delete()
```

These captures show output reproduced from the [Day 3 revision](https://github.com/sandhigarimounika/NetPulse/commit/ce3ff037e1bd46f15f6ab6c2cb2f4ffe2bc77d5c).

![SQLite demo creating, reading, updating and deleting DEMO-1](docs/screenshots/day3/sqlite-crud.png)

![Three passing tests for cross-session persistence, transaction rollback and device and alert recovery after an application restart](docs/screenshots/day3/persistence.png)

![Full Day 3 suite: 27 passed, one warning](docs/screenshots/day3/pytest.png)

## Day 4: Structured logging and request tracing

The response carries `X-Request-ID`. The captured update correlates JSON events with `lab-trace-401`, persists one offline alert, and masks the test token as `***`.

**RTR-401 offline alert**

![RTR-401 offline alert](docs/screenshots/day4/hands-on-4-alert.png)

**Swagger UI endpoints**

![Swagger UI endpoints](docs/screenshots/day4/hands-on-4-endpoints.png)

**Hands-on 4 pytest output**

![Hands-on 4 pytest output](docs/screenshots/day4/hands-on-4-pytest.png)

**Masked token redaction evidence**

![Masked token redaction evidence](docs/screenshots/day4/hands-on-4-redaction.png)

**PATCH response with X-Request-ID**

![PATCH response with X-Request-ID](docs/screenshots/day4/hands-on-4-response.png)

**JSON events sharing lab-trace-401**

![JSON events sharing lab-trace-401](docs/screenshots/day4/hands-on-4-trace.png)

## Day 5: Inventory dashboard

The first seed inserted 15 devices; the second skipped all 15. The dashboard lists inventory and totals. Swagger shows the offline filter and HTTP 422 for `limit=101`.

**Pytest and npm build**

![Pytest and npm build](docs/screenshots/day5/build-and-pytest.png)

**NetPulse React dashboard**

![NetPulse React dashboard](docs/screenshots/day5/dashboard.png)

**Idempotent seed runs**

![Idempotent seed runs](docs/screenshots/day5/seed-runs.png)

**Swagger GET devices list**

![Swagger GET devices list](docs/screenshots/day5/swagger-devices.png)

**Swagger endpoints**

![Swagger endpoints](docs/screenshots/day5/swagger-endpoints.png)

**Swagger limit 101 returns 422**

![Swagger limit 101 returns 422](docs/screenshots/day5/swagger-limit-422.png)

**Swagger offline filter**

![Swagger offline filter](docs/screenshots/day5/swagger-offline-filter.png)

## Day 6: Registration, search and filters

The dashboard registers a device, reports duplicate IDs (409), and combines search, status and device type. Clearing filters restores all rows; summary cards still reflect the full inventory.

**Add Device form**

![Add Device form](docs/screenshots/day6/add-device-form.png)

**Full inventory restored**

![Full inventory restored](docs/screenshots/day6/clear-filters.png)

**Combined search status and type filters**

![Combined search status and type filters](docs/screenshots/day6/combined-filters.png)

**NetPulse dashboard**

![NetPulse dashboard](docs/screenshots/day6/dashboard.png)

**Day 6 test and build output**

![Day 6 test and build output](docs/screenshots/day6/pytest-and-build.png)

**Chennai search results**

![Chennai search results](docs/screenshots/day6/search-chennai.png)

**Swagger registration and duplicate responses**

![Swagger registration and duplicate responses](docs/screenshots/day6/swagger-registration-response.png)

**Swagger Chennai search**

![Swagger Chennai search](docs/screenshots/day6/swagger-search-chennai.png)

**Swagger router device-type filter**

![Swagger router device-type filter](docs/screenshots/day6/swagger-type-router.png)

## Day 7: SQLite analytics

The analytics response includes status and type counts, repeated alerts and the latest alert per device. The first demo seed inserted four alerts; the second skipped all four. SQLite reported a temporary B-tree for grouping and an automatic covering index for the join.

**NetPulse analytics dashboard**

![NetPulse analytics dashboard](docs/screenshots/day7/analytics-dashboard.png)

**Pytest build and seed evidence**

![Pytest build and seed evidence](docs/screenshots/day7/pytest-build-seed.png)

**SQLite query plan evidence**

![SQLite query plan evidence](docs/screenshots/day7/query-plan.png)

**GET analytics devices Swagger response**

![GET analytics devices Swagger response](docs/screenshots/day7/swagger-analytics-response.png)

**Swagger analytics endpoint**

![Swagger analytics endpoint](docs/screenshots/day7/swagger-analytics.png)

## Day 9: Authentication and authorization

- Passwords use Argon2.
- JWT tokens use HS256 with 30-minute expiration.
- `POST /auth/login` is public.
- `GET /auth/me` requires a valid active user.
- Device, alert and analytics reads require authentication.
- `POST /devices` and `PATCH /devices/{device_id}/status` require admin.
- Viewer writes return 403.
- Missing or invalid credentials return 401.

| Operation | Admin | Viewer |
|---|---|---|
| Read devices, alerts, analytics | Allowed | Allowed |
| Register/update device | Allowed | 403 |
| Missing/invalid token | 401 | 401 |

Demo passwords are stored only in the ignored local `.env`. Use `.env.example` as the safe template.

The first user seed inserts missing users. Repeating it skips existing users without replacing their passwords.

**Authentication and authorization responses**

![Authentication and authorization responses](docs/screenshots/day9/401-403.png)

**Admin dashboard with write controls**

![Admin dashboard with write controls](docs/screenshots/day9/admin-dashboard.png)

**NetPulse login screen**

![NetPulse login screen](docs/screenshots/day9/login-screen.png)

**Final pytest, build and seed evidence**

![Final pytest, build and seed evidence](docs/screenshots/day9/pytest-build-seed.png)

**Swagger authentication and protected routes**

![Swagger authentication and protected routes](docs/screenshots/day9/swagger-auth.png)

**Viewer read-only dashboard**

![Viewer read-only dashboard](docs/screenshots/day9/viewer-dashboard.png)
