from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device


class Command(BaseCommand):
    help = "Add 15 demo devices without changing any existing device."

    @transaction.atomic
    def handle(self, *args, **options):
        created = 0
        sites = [
            ("CHN", "Chennai"), ("BLR", "Bengaluru"), ("HYD", "Hyderabad"),
            ("CBE", "Coimbatore"), ("BOM", "Mumbai"),
        ]
        roles = [
            ("RTR", Device.Type.ROUTER, "WAN gateway"),
            ("SW", Device.Type.SWITCH, "Access switch"),
            ("SRV", Device.Type.SERVER, "Monitoring server"),
        ]
        offline_ids = {"CBE-RTR", "HYD-SW", "BLR-SRV", "BOM-SRV"}
        for subnet, (site, location) in enumerate(sites, start=1):
            for host, (code, kind, role) in enumerate(roles, start=1):
                device_id = f"{site}-{code}"
                _, added = Device.objects.get_or_create(device_id=device_id, defaults={
                    "device_name": f"{site} {role}", "device_type": kind,
                    "ip_address": f"10.42.{subnet}.{host}", "location": location,
                    "status": Device.Status.OFFLINE if device_id in offline_ids else Device.Status.ONLINE,
                })
                created += int(added)
        self.stdout.write(f"Created: {created} | Existing: {len(sites) * len(roles) - created} "
                          f"| Current total: {Device.objects.count()}")
