# NetPulse: Network Monitoring Architecture

NetPulse is a FastAPI lab for registering routers, switches, and servers. You
report a device's status through the API; NetPulse does not ping the device.
The key rule is that an alert records a **change from online to offline**, not
every request that says `offline`.

## 1. Set up the project

Open the NetPulse folder in VS Code. In a PowerShell terminal, start in the
folder containing `requirements.txt`. With Python 3.10 or later installed, run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If `.venv` already exists, skip the first command. In the VS Code Command
Palette, choose **Python: Select Interpreter** and select `.venv\Scripts\python.exe`.
The commands below use that interpreter directly, so activation is optional.

## 2. Start the server and check its health

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Leave this terminal running. Open [Swagger UI](http://127.0.0.1:8000/docs),
expand **GET /health**, select **Try it out**, then **Execute**. Under **Server
response**, look for `200` and `{"status":"ok"}`. Use the same buttons for the
requests below.

Swagger lists six operations. FastAPI generates their
[OpenAPI contract](http://127.0.0.1:8000/openapi.json) from route definitions,
response declarations, and Pydantic models; Swagger displays that contract.

## 3. Register a device and read it back

In **POST /devices**, paste this request body and execute:

```json
{
  "device_id": "RTR-101",
  "name": "Branch Router",
  "device_type": "router",
  "ip_address": "192.168.10.1",
  "status": "online"
}
```

Expect **201 Created** and the registered device. Execute **GET /devices** to
see it in the list, then **GET /devices/{device_id}** with `RTR-101` to retrieve
just that device. The device type must be `router`, `switch`, or `server`, and
the address must be IPv4. Status accepts `online` or `offline` and defaults to
`online` if omitted.

## 4. Verify that two offline updates produce only one alert

Start with the online device from step 3 and an empty alert list.

1. Expand **PATCH /devices/{device_id}/status**. Enter `RTR-101` in the
   `device_id` field and `{"status":"offline"}` in the request body. Execute it.
   Expect **200** and `"status":"offline"`.
2. Execute **GET /alerts**. Expect one record for `RTR-101` with the message
   `Device RTR-101 went offline.` and a UTC timestamp.
3. Execute the **same PATCH** again, then execute **GET /alerts** again. The
   list should contain the **same record with the same timestamp**. The second
   request did not change the stored status, so it did not create an alert.

Registering a device that is already offline does not create an alert either:
there was no previous online state. To repeat the walkthrough from scratch,
stop the server with `Ctrl+C` and rerun the start command. Devices and alerts
are held in memory and disappear when the application restarts.

## 5. Check error responses and run the tests

| Try this in Swagger | Expected response |
|---|---|
| Register `RTR-101` again without restarting | `409 Conflict`: that ID is already registered |
| Read or update a device ID that does not exist | `404 Not Found` |
| Register a new device with `192.168.10.999` as its address | `422`: the address is not valid IPv4 |

In a second terminal at the project root, run:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The service tests use a fresh repository for each test. They do not need a
running server and do not change the devices visible in Swagger.

## 6. Trace a request through the layers

| Layer | Responsibility |
|---|---|
| [Models](app/models.py) | Define request and response fields and validate inputs such as IPv4 addresses. |
| [Routes](app/routes/devices.py) | Accept HTTP requests, call the service, and translate domain errors into HTTP responses. |
| [Service](app/services/device_service.py) | Checks for duplicate or missing IDs and compares the previous and updated status to decide whether to trigger an alert. |
| [Events](app/events.py) | Builds the alert with a UTC timestamp and asks the repository to save it. |
| [Repository](app/repositories/device_repository.py) | Owns the device dictionary and alert list. Returns copies so callers cannot accidentally change stored records. |

[Application startup](app/main.py) connects these layers in one FastAPI process:
they are separate modules, not separately deployed services. A future database
repository could provide the same operations and be supplied to the service at
startup without changing the rule for when an alert is raised.

## Output screenshots

**API contract.** Swagger UI lists six operations across devices, alerts, and health.

![Six NetPulse operations in Swagger UI](docs/screenshots/endpoints.png)

**Registration.** `POST /devices` returned `201` with `RTR-101` online.

![Swagger registration response for Branch Router](docs/screenshots/registration.png)

**Repeated status update.** Both offline PATCH requests returned `200`. The
second response still reports `offline`.

![Second PATCH response for RTR-101](docs/screenshots/offline.png)

**Alert history.** After both updates, `GET /alerts` returned exactly one alert.

![Alert list containing one UTC-stamped offline alert](docs/screenshots/alerts.png)

**Automated tests.** All 19 tests passed, with one dependency warning.

![Pytest summary: 19 passed, 1 warning](docs/screenshots/pytest.png)
