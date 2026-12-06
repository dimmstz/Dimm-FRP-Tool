"""Read-only inspection of Android firmware packages; never extracts or writes to devices."""
import hashlib
import os
import re
import tarfile
import zipfile

_PARTITIONS = {
    "BL": "bootloader", "AP": "system / boot / vendor", "CP": "modem",
    "CSC": "regional configuration", "HOME_CSC": "regional configuration (preserve-data package)",
}
_MODEL_RE = re.compile(r"([A-Z]\d{3,4}[A-Z])")
_BINARY_RE = re.compile(r"XX[US](\d+)", re.IGNORECASE)


def classify_firmware_filename(filename):
    name = os.path.basename(filename).upper()
    for prefix, label in (("HOME_CSC_", "HOME_CSC"), ("CSC_", "CSC"), ("BL_", "BL"), ("AP_", "AP"), ("CP_", "CP")):
        if name.startswith(prefix):
            return {"component": label, "description": label, "role": _PARTITIONS[label]}
    return {"component": "UNKNOWN", "description": "Não classificado", "role": "Confirme o pacote e o modelo manualmente."}


def parse_samsung_firmware_name(filename):
    """Extract only model/build hints that are explicitly present in a Samsung filename."""
    name = os.path.basename(filename).upper()
    model_match = _MODEL_RE.search(name)
    binary_match = _BINARY_RE.search(name)
    return {
        "model_code": model_match.group(1) if model_match else None,
        "binary_revision": int(binary_match.group(1)) if binary_match else None,
        "build_hint": os.path.splitext(name)[0],
    }


def compare_firmware_model(firmware_model, device_model):
    """Conservative exact model-code comparison; unknown data is never treated as compatible."""
    if not firmware_model or not device_model:
        return {"status": "unknown", "message": "Modelo insuficiente para confirmar compatibilidade."}
    device = str(device_model).upper().strip()
    match = _MODEL_RE.search(device)
    normalized = match.group(1) if match else device.replace("SM-", "")
    if normalized == firmware_model:
        return {"status": "match", "message": "Código de modelo correspondente; ainda confirme região, revisão e pacote completo."}
    return {"status": "mismatch", "message": f"Firmware {firmware_model} não corresponde ao modelo conectado {device_model}."}


def compare_binary_revision(firmware_revision, device_bootloader):
    """Flag obvious Samsung anti-rollback revision downgrades when both values are known."""
    match = _BINARY_RE.search(str(device_bootloader or "").upper())
    device_revision = int(match.group(1)) if match else None
    if firmware_revision is None or device_revision is None:
        return {"status": "unknown", "device_revision": device_revision,
                "message": "Revisão binária não pôde ser confirmada."}
    if firmware_revision < device_revision:
        return {"status": "downgrade", "device_revision": device_revision,
                "message": "A revisão do firmware é inferior à revisão do bootloader; o aparelho pode bloquear o downgrade."}
    return {"status": "not_lower", "device_revision": device_revision,
            "message": "A revisão do firmware não é inferior à revisão identificada; isso não garante compatibilidade."}


def _safe_member(name):
    normalized = name.replace("\\", "/")
    return not normalized.startswith("/") and not any(part == ".." for part in normalized.split("/"))


def inspect_firmware(path, max_entries=200, device_model=None, device_bootloader=None):
    """Return metadata, SHA-256 and safe archive listing without extracting or writing to a device."""
    if not path or not os.path.isfile(path):
        raise FileNotFoundError("Arquivo de firmware não encontrado.")
    size = os.path.getsize(path)
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    name_info = parse_samsung_firmware_name(path)
    result = {
        "filename": os.path.basename(path), "size_bytes": size, "sha256": digest.hexdigest(),
        "classification": classify_firmware_filename(path), "samsung_filename": name_info,
        "model_compatibility": compare_firmware_model(name_info["model_code"], device_model),
        "device_model_checked": device_model,\n        "binary_revision_check": compare_binary_revision(name_info["binary_revision"], device_bootloader),\n        "device_bootloader_checked": device_bootloader,
        "container": "arquivo individual", "entries": [], "entry_count": 0, "truncated": False,
        "extraction_performed": False, "device_write_performed": False,
    }
    try:
        if zipfile.is_zipfile(path):
            result["container"] = "ZIP"
            with zipfile.ZipFile(path) as archive:
                members = archive.infolist()
                result["entry_count"] = len(members)
                result["entries"] = [m.filename for m in members[:max_entries] if _safe_member(m.filename)]
                result["truncated"] = len(members) > max_entries
        elif tarfile.is_tarfile(path):
            result["container"] = "TAR / TAR.MD5"
            with tarfile.open(path, "r:*") as archive:
                members = archive.getmembers()
                result["entry_count"] = len(members)
                result["entries"] = [m.name for m in members[:max_entries] if _safe_member(m.name)]
                result["truncated"] = len(members) > max_entries
    except (OSError, tarfile.TarError, zipfile.BadZipFile) as exc:
        result["archive_warning"] = f"Não foi possível ler o índice do pacote: {exc}"
    return result
