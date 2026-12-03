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
The requirements install SQLAlchemy 2.x for local SQLite persistence.

## 2. Start the server and check its health

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Leave this terminal running. Open [Swagger UI](http://127.0.0.1:8000/docs),
expand **GET /health**, select **Try it out**, then **Execute**. Under **Server
response**, look for `200` and `{"status":"ok"}`. Use the same buttons for the
requests below.

Swagger lists eight operations: the original six plus a summary and a simulated
probe. FastAPI generates their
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

Start with the online device from step 3. If this is a fresh database, the
alert list will be empty.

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
use a fresh device ID. Devices and alerts persist in the local `netpulse.db`
file across application restarts.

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

The database API tests use isolated SQLite files under pytest's temporary
directory. They do not need a running server and do not change the devices in
the default `netpulse.db`.

## 6. Trace a request through the layers

| Layer | Responsibility |
|---|---|
| [Models](app/models.py) | Define request and response fields and validate inputs such as IPv4 addresses. |
| [Routes](app/routes/devices.py) | Accept HTTP requests and call the service. Application-level exception handlers translate domain errors into 409 and 404 responses; validation still returns 422. |
| [Service](app/services/device_service.py) | Checks for duplicate or missing IDs and compares the previous and updated status to decide whether to trigger an alert. |
| [Events](app/events.py) | Builds the alert with a UTC timestamp and asks the repository to save it. |
| [Repository](app/repositories/sqlalchemy_device_repository.py) | Implements the repository contract using the request's SQLAlchemy session and converts database rows to the existing Pydantic response models. |

[Application startup](app/main.py) creates the SQLite tables and connects these
layers in one FastAPI process: they are separate modules, not separately
deployed services. The service and alert hook depend on the
[repository protocol](app/repositories/contracts.py), not the storage class.
Its six operations are `add_device`, `list_devices`, `get_device`,
`update_status`, `save_alert`, and `list_alerts`. One request-scoped SQLAlchemy
session handles each request; its dependency commits after successful
processing and rolls back if an exception occurs. An offline status change and
its alert therefore commit or roll back together.

## 7. Hands-on 2: summarize and probe two devices

1. For the exact counts below, use an empty disposable database; otherwise
   choose fresh IDs and adjust the expected counts. Register `RTR-101` as in
   step 3. Use **POST
   /devices** again with this second body:

   ```json
   {"device_id":"SW-102","name":"Floor Switch","device_type":"switch","ip_address":"192.168.10.2","status":"online"}
   ```

2. Execute **GET /devices/summary**. Expect `total_devices: 2`,
   `online_count: 2`, `offline_count: 0`, and `device_types: ["router","switch"]`.
   The service counts the repository's device list by status and sorts a set of
   device types, so repeated types appear only once.
3. PATCH `RTR-101` to `offline` twice, as in step 4. Check the summary again:
   one device is online and one is offline. **GET /alerts** shows one alert.
4. Execute **GET /devices/{device_id}/probe** for `RTR-101`. Expect
   `{"device_id":"RTR-101","reachable":true,"simulated":true}`. This is a
   simulated 0.2-second wait, not a ping. Read the device and alerts again:
   the stored status stays `offline` and the alert is unchanged.
5. Stop and start Uvicorn again. **GET /devices** and **GET /alerts** retain
   their records, and the summary still reflects the saved devices. The probe
   remains simulated and does not change device status or alerts.

## 8. Compare sequential and concurrent waits

From the project root (no server required), run:

```powershell
.\.venv\Scripts\python.exe -m examples.async_probe_demo
.\.venv\Scripts\python.exe -m examples.sqlite_crud_demo
.\.venv\Scripts\python.exe -m pytest -q
```

Both demo runs use the same probe function and return the same three results.
The sequential loop waits three times in turn; `asyncio.gather` overlaps the
waits. The captured run took 0.608 s sequentially and 0.203 s concurrently.
Times vary; the tests check results rather than machine speed.

The SQLite CRUD demo uses a temporary database and demonstrates Create, Read,
Update, and Delete with `session.delete()`. It never deletes records from the
NetPulse database and does not add a public DELETE endpoint.

## 9. ASGI and WSGI runtime

Uvicorn is the ASGI server that runs the FastAPI ASGI application. ASGI supports
asynchronous endpoints, including the simulated probe. The regular database
routes are synchronous `def` handlers so FastAPI runs their synchronous
SQLAlchemy work in its worker thread pool; the async probe offloads its database
lookup before awaiting the simulation. This small lab uses synchronous
SQLAlchemy rather than an async database driver. Older WSGI applications use a
synchronous request/response interface and do not provide ASGI's async
application interface.

## Output screenshots

### Hands-on 1 baseline

**API contract.** The original Swagger UI listed six operations.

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

### Hands-on 2 results

**1. API contract:** Swagger now shows eight operations, including summary and probe.

![Eight operations in Swagger UI](docs/screenshots/hands-on-2-endpoints.png)

**2. Registrations:** the router and switch were both registered online.

![Swagger response listing RTR-101 and SW-102](docs/screenshots/hands-on-2-devices.png)

**3. Summary:** after updating the router, one device is online and one is offline.

![Summary with two distinct device types](docs/screenshots/hands-on-2-summary.png)

**4. Alerts:** two offline requests resulted in only one alert.

![Single offline alert for RTR-101](docs/screenshots/hands-on-2-alert.png)

**5. Probe:** the deterministic result is explicitly marked as simulated.

![Successful simulated probe response](docs/screenshots/hands-on-2-probe.png)

**6. Async demo:** the same three results, with shorter elapsed time for concurrent waits.

![Sequential and concurrent terminal output](docs/screenshots/hands-on-2-demo.png)

**7. Full test suite:** 22 passed with one existing TestClient deprecation warning.

![Hands-on 2 pytest output](docs/screenshots/hands-on-2-tests.png)
