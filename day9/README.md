# NetPulse Day 9: Authentication and Authorization

Day 9 adds JWT authentication and admin/viewer authorization to the existing NetPulse FastAPI and React application.

## Run

```powershell
cd day9
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

In a second terminal:

```powershell
cd day9\frontend
npm install
npm run build
npm run dev
```

Swagger: `http://127.0.0.1:8001/docs`

React: `http://127.0.0.1:5173`

## Security model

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

## Demo users

```powershell
python -m scripts.seed_users
python -m scripts.seed_users
```

The first run inserts missing users. The second run skips existing users and does not overwrite passwords or hashes.

## Evidence

### Login screen

![NetPulse login screen](docs/screenshots/login-screen.png)

### Admin dashboard

![Admin dashboard with write controls](docs/screenshots/admin-dashboard.png)

### Viewer dashboard

![Viewer read-only dashboard](docs/screenshots/viewer-dashboard.png)

### Refresh requires login

![Refresh returns to login](docs/screenshots/refresh-login-required.png)

### 401 and 403

![Authentication and authorization responses](docs/screenshots/401-403.png)

### Swagger authentication routes

![Swagger authentication and protected routes](docs/screenshots/swagger-auth.png)

### Final tests and build

![Final pytest, build and seed evidence](docs/screenshots/pytest-build-seed.png)
