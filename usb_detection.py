"""Read-only parsing of Windows Plug-and-Play Samsung USB devices."""
import re


def parse_pnp_devices(payload):
    """Return deduplicated Samsung USB PnP interfaces without exposing USB serials."""
    if isinstance(payload, dict):
        items = [payload]
    elif isinstance(payload, list):
        items = payload
    else:
        return []
    found = []
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        instance_id = str(item.get("InstanceId") or item.get("instance_id") or "")
        if not re.search(r"VID_04E8", instance_id, re.I):
            continue
        name = str(item.get("FriendlyName") or item.get("friendly_name") or "Interface USB Samsung").strip()
        device_class = str(item.get("Class") or item.get("class") or "USB").strip()
        status = str(item.get("Status") or item.get("status") or "Unknown").strip()
        key = (name.casefold(), device_class.casefold(), status.casefold())
        if key in seen:
            continue
        seen.add(key)
        found.append({
            "identifier": f"SAMSUNG-USB-{len(found) + 1:02d}",
            "state": "presente" if status.casefold() == "ok" else f"presente • {status}",
            "detail": f"{name} • classe {device_class} • modo/protocolo não confirmado",
        })
    return found
