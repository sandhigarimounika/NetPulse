from io import StringIO

from django.contrib import admin
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .admin import DeviceAdmin
from .models import Device


class DeviceTests(TestCase):
    def setUp(self):
        self.device = Device.objects.create(
            device_id="EDGE-1", device_name="Gateway", device_type=Device.Type.ROUTER,
            ip_address="10.0.0.1", location="Chennai",
        )

    def test_default_and_label(self):
        self.assertEqual(self.device.status, "Online")
        self.assertEqual(str(self.device), "EDGE-1 - Gateway")
        self.assertIsNotNone(self.device.created_at)

    def test_duplicate_id_rejected(self):
        self.device.pk = None
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.device.save()

    def test_registered_admin(self):
        self.assertIsInstance(admin.site.get_model_admin(Device), DeviceAdmin)


class FrontendTests(TestCase):
    def test_empty_pages(self):
        response = self.client.get(reverse("devices:dashboard"))
        for key in ("total", "online", "offline", "locations"):
            self.assertEqual(response.context[key], 0)
        self.assertContains(self.client.get(reverse("devices:inventory")), "No devices registered yet.")

    def test_counts_and_inventory_filters(self):
        for index, (name, kind, status) in enumerate([
            ("Core", "Router", "Online"), ("Storage", "Server", "Offline")
        ], start=1):
            Device.objects.create(device_id=f"ID-{index}", device_name=name, device_type=kind,
                                  ip_address=f"10.0.0.{index}", status=status, location="Mumbai")
        ctx = self.client.get(reverse("devices:dashboard")).context
        self.assertEqual([ctx[k] for k in ("total", "online", "offline", "locations")], [2, 1, 1, 1])
        url = reverse("devices:inventory")
        for params, names in [
            ({}, ["Core", "Storage"]), ({"q": "mUmbai"}, ["Core", "Storage"]),
            ({"q": "id-1"}, ["Core"]), ({"q": "10.0.0.2"}, ["Storage"]),
            ({"q": "tor"}, ["Storage"]), ({"status": "Online"}, ["Core"]),
            ({"device_type": "Server"}, ["Storage"]),
            ({"device_type": "Server", "status": "Online"}, []),
        ]:
            with self.subTest(params=params):
                response = self.client.get(url, params)
                self.assertEqual([d.device_name for d in response.context["devices"]], names)
                if not names:
                    self.assertContains(response, "No devices match these filters.")
        add_url = reverse("admin:devices_device_add")
        self.assertContains(self.client.get(url), f'href="{add_url}"')
        self.assertRedirects(self.client.get(add_url), f'{reverse("admin:login")}?next={add_url}')


class SeedTests(TestCase):
    def seed(self):
        output = StringIO()
        call_command("seed_devices", stdout=output)
        return output.getvalue().strip()

    def test_seed_twice_and_filter(self):
        self.assertEqual(self.seed(), "Created: 15 | Existing: 0 | Current total: 15")
        self.assertEqual(self.seed(), "Created: 0 | Existing: 15 | Current total: 15")
        ctx = self.client.get(reverse("devices:dashboard")).context
        self.assertEqual([ctx[k] for k in ("total", "online", "offline", "locations")], [15, 11, 4, 5])
        for kind in Device.Type.values:
            self.assertEqual(Device.objects.filter(device_type=kind).count(), 5)
        response = self.client.get(reverse("devices:inventory"), {
            "q": "Bengaluru", "device_type": "Server", "status": "Offline",
        })
        self.assertEqual([d.device_id for d in response.context["devices"]], ["BLR-SRV"])

    def test_existing_records_preserved(self):
        for key in ["CHN-RTR", "LEARNER"]:
            Device.objects.create(device_id=key, device_name="Custom", device_type="Server",
                                  ip_address="192.168.9.9", location="Lab", status="Offline")
        originals = list(Device.objects.order_by("pk").values())
        self.assertEqual(self.seed(), "Created: 14 | Existing: 1 | Current total: 16")
        self.assertEqual(list(Device.objects.filter(device_name="Custom").order_by("pk").values()), originals)
