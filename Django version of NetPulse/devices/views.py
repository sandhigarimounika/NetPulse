from django.db.models import Count, Q
from django.shortcuts import render

from .models import Device


def dashboard(request):
    counts = Device.objects.aggregate(
        total=Count("pk"), online=Count("pk", filter=Q(status=Device.Status.ONLINE)),
        offline=Count("pk", filter=Q(status=Device.Status.OFFLINE)),
        locations=Count("location", distinct=True),
    )
    return render(request, "devices/dashboard.html", counts)


def inventory(request):
    devices = Device.objects.order_by("device_id")
    query = request.GET.get("q", "").strip()
    kind = request.GET.get("device_type", "")
    status = request.GET.get("status", "")
    if query:
        devices = devices.filter(
            Q(device_name__icontains=query) | Q(device_id__icontains=query)
            | Q(ip_address__icontains=query) | Q(location__icontains=query)
        )
    if kind:
        devices = devices.filter(device_type=kind)
    if status:
        devices = devices.filter(status=status)
    return render(request, "devices/device_list.html", {
        "devices": devices, "q": query, "kind": kind, "status": status,
        "types": Device.Type.values, "statuses": Device.Status.values,
    })
