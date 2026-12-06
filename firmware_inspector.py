"""Read-only inspection of local Android firmware packages; never flashes or extracts files."""
import hashlib
import os
import tarfile
import zipfile

_PARTITIONS = {
    "BL": "bootloader", "AP": "system / boot / vendor", "CP": "modem",
    "CSC": "regional configuration", "HOME_CSC": "regional configuration (preserve-data package)",
}


def classify_firmware_filename(filename):
    name = os.path.basename(filename).upper()
    for prefix, label in (("HOME_CSC_", "HOME_CSC"), ("CSC_", "CSC"), ("BL_", "BL"), ("AP_", "AP"), ("CP_", "CP")):
        if name.startswith(prefix):
            return {"component": prefix.rstrip("_"), "description": label, "role": _PARTITIONS[label]}
    return {"component": "UNKNOWN", "description": "Não classificado", "role": "Confirme o pacote e o modelo manualmente."}


def _safe_member(name):
    normalized = name.replace("\\", "/")
    return not normalized.startswith("/") and not any(part == ".." for part in normalized.split("/"))


def inspect_firmware(path, max_entries=200):
    """Return metadata, SHA-256 and safe archive listing without extracting or writing to a device."""
    if not path or not os.path.isfile(path):
        raise FileNotFoundError("Arquivo de firmware não encontrado.")
    size = os.path.getsize(path)
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)

    result = {
        "filename": os.path.basename(path),
        "size_bytes": size,
        "sha256": digest.hexdigest(),
        "classification": classify_firmware_filename(path),
        "container": "arquivo individual",
        "entries": [],
        "entry_count": 0,
        "truncated": False,
        "extraction_performed": False,
        "device_write_performed": False,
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
