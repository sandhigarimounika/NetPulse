# NetPulse verification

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
See the [walkthrough and architecture](README.md#6-trace-a-request-through-the-layers) for the roles of
routes, service, repository and events and how to replace storage.
