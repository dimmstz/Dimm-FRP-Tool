"""Pure parsers for read-only Android diagnostics. No device-changing commands."""
import re

_BATTERY_STATUS = {
    1: "desconhecido", 2: "carregando", 3: "descarregando",
    4: "sem carregamento", 5: "carregado",
}
_BATTERY_HEALTH = {
    1: "desconhecida", 2: "boa", 3: "superaquecimento",
    4: "falha", 5: "sobretensão", 6: "não especificada", 7: "fria",
}


def parse_battery(output):
    """Convert common dumpsys battery fields to typed values; absent fields stay None."""
    raw = {}
    for line in (output or "").splitlines():
        match = re.match(r"^\s*([A-Za-z][A-Za-z0-9 _-]*):\s*(.*?)\s*$", line)
        if match:
            raw[match.group(1).strip().lower().replace(" ", "_")] = match.group(2)
    def integer(key):
        try:
            return int(raw[key])
        except (KeyError, TypeError, ValueError):
            return None
    level = integer("level")
    voltage = integer("voltage")
    temperature = integer("temperature")
    status_code = integer("status")
    health_code = integer("health")
    return {
        "level_percent": level if level is not None and 0 <= level <= 100 else None,
        "voltage_mv": voltage if voltage is not None and voltage >= 0 else None,
        "temperature_c": round(temperature / 10, 1) if temperature is not None and -500 <= temperature <= 1500 else None,
        "status": _BATTERY_STATUS.get(status_code, "não informado"),
        "health": _BATTERY_HEALTH.get(health_code, "não informado"),
        "technology": raw.get("technology"),
        "usb_powered": raw.get("usb_powered"),
        "ac_powered": raw.get("ac_powered"),
    }


def parse_storage(output, mount="/data"):
    """Parse df output and return the matching mount row without guessing units."""
    for line in (output or "").splitlines():
        parts = line.split()
        if len(parts) < 6 or parts[-1] != mount:
            continue
        return {
            "filesystem": parts[0],
            "size": parts[1],
            "used": parts[2],
            "available": parts[3],
            "use_percent": parts[4],
            "mount": parts[5],
        }
    return {
        "filesystem": None, "size": None, "used": None,
        "available": None, "use_percent": None, "mount": mount,
    }


def classify_adb_state(state):
    """Human-readable ADB state; never treats unauthorized/offline as connected."""
    value = (state or "").strip().lower()
    labels = {
        "device": "autorizado",
        "unauthorized": "não autorizado — confirme a chave RSA no telefone",
        "offline": "offline — reconecte o cabo e reinicie o ADB",
        "no permissions": "sem permissões USB no computador",
    }
    return labels.get(value, "não conectado" if not value else "estado desconhecido: " + value)
