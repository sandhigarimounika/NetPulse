# NetPulse | Django network inventory

A standalone, server-rendered inventory for routers, switches and servers. Django Admin manages device records; the dashboard reports their stored status, not live network reachability. This project uses its own SQLite database. It does not import an earlier NetPulse application or database.

![NetPulse overview showing 15 total devices, 11 online, 4 offline and 5 locations](docs/screenshots/dashboard.png)

## Run locally (Windows PowerShell)

Open this folder in VS Code. The project was verified with Python 3.13.17 and Django 5.2.20. On a fresh checkout:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { python -c "import secrets; open('.env','x',encoding='ascii').write(secrets.token_urlsafe(64))" }
python manage.py check
python manage.py migrate
python manage.py showmigrations devices
```

The ignored `.env` file holds only the random local signing key. Keep it private and do not regenerate it on each run. If PowerShell blocks activation, use `.\.venv\Scripts\python.exe` instead of `python` for the project commands.

Create your own admin account **interactively**, then start the server:

```powershell
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```

Enter the credentials in your own terminal. No learner account or password is supplied. Open [Overview](http://127.0.0.1:8085/), [Inventory](http://127.0.0.1:8085/devices/) or [Django Admin](http://127.0.0.1:8085/admin/). These debug settings and the development server are for local use only.

## Try it in order

1. **Before seeding:** on a new database the overview shows four zeroes. Inventory shows an empty state. In Admin, **Devices → Add** opens the creation form and **Change** opens the list. Select a record to edit or delete it. Adding a manual device will affect your totals.
2. **Seed twice:** from a second activated terminal, run the commands below. The seed contains five devices of each type across Chennai, Bengaluru, Hyderabad, Coimbatore and Mumbai. It uses `get_or_create` by unique device ID: an existing ID is counted but its fields are never updated. Unrelated records are left alone.
3. **Explore:** search the inventory for `Bengaluru` (three demo devices). Keep the search, select **Server** and **Offline**, and apply (one demo device: `BLR-SRV`). **Clear** restores the full inventory. **Add Device** opens the Django Admin form, or prompts for login if signed out.

```powershell
python manage.py seed_devices
python manage.py seed_devices
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

| Verified on a fresh database | Created | Already existed | Current total |
|---|---:|---:|---:|
| First seed | 15 | 0 | 15 |
| Second seed | 0 | 15 | 15 |

The overview reads the database on each request. The **15 / 11 / 4 / 5** result applies to unchanged demo data, not to every learner database. All seven project tests passed against an isolated test database.

## How it works

**MTV request flow:** browser → URL pattern → view → model/ORM → SQLite → view context → HTML template → browser. For `/`, the view requests total, conditional online/offline and distinct-location counts in one aggregate query. For `/devices/`, GET parameters `q`, `device_type` and `status` narrow the queryset without modifying records. The four search fields are joined with OR; the selected type and status are additional AND conditions.

**Try the ORM:** run `python manage.py shell` and enter:

```python
from devices.models import Device
Device.objects.all()                                   # SELECT device rows
Device.objects.count()                                 # COUNT(*): 15
Device.objects.filter(status="Online").count()         # WHERE status = ...: 11
Device.objects.filter(device_type="Router").count()    # 5
Device.objects.filter(location="Chennai").count()      # 3
Device.objects.filter(device_name__icontains="gateway").count()  # LIKE '%gateway%': 5
```

`all()` and `filter()` build querysets; iterating them fetches rows. `count()` asks SQLite for a count rather than fetching all the devices.

| Project files | Purpose |
|---|---|
| [Settings](netpulse_django/settings.py) and [root URLs](netpulse_django/urls.py) | Register the app, configure SQLite and route requests |
| [Model](devices/models.py), [initial migration](devices/migrations/0001_initial.py), [admin](devices/admin.py) | Define device fields, create the table and configure admin CRUD |
| [Views](devices/views.py), [routes](devices/urls.py), [templates](devices/templates/devices/), [CSS](devices/static/devices/site.css) | Render overview and inventory |
| [Seed command](devices/management/commands/seed_devices.py), [tests](devices/tests.py) | Load demo records safely and verify behavior |

For intentional model changes: run `python manage.py makemigrations devices`, review the generated migration, then `python manage.py migrate`. `python manage.py showmigrations devices` should show `[X] 0001_initial`; `makemigrations --check --dry-run` checks for model changes without creating files.

## Screenshot evidence

The nine captures below and at the top of this page are specific to Django. For FastAPI and React results, see the [day-by-day capstone README](../capstone%20-netpulse-project/README.md).

The public pages and the signed-in learner admin home page were captured from the running project. The other admin screenshots use a staff account in a disposable test database. The **Add Device** browser check submitted a valid device there and confirmed it appeared in the admin list, without adding it to the learner database.

| Check | Captured result |
|---|---|
| Overview before seeding | ![Empty dashboard with four zeroes](docs/screenshots/empty-dashboard.png) |
| Live admin after learner sign-in (username masked) | ![Signed-in local Django Admin home showing the Devices row with Add and Change links](docs/screenshots/live-admin.png) |
| Admin exposes Devices, Add and Change | ![Signed-in Django Admin index with device controls](docs/screenshots/admin.png) |
| Search by location | ![Three inventory rows matching Bengaluru](docs/screenshots/search.png) |
| Combine search, type and status | ![Only the offline Bengaluru server matches all three filters](docs/screenshots/filters.png) |
| Follow Add Device from inventory | ![Authenticated Django device creation form](docs/screenshots/add-device.png) |
| Admin search and filters | ![Admin list filtered to offline servers with SRV in the search](docs/screenshots/admin-filter.png) |
| Two seed runs, system check and tests | ![Captured command-output transcript showing idempotency and seven passing tests](docs/screenshots/verification.png) |
