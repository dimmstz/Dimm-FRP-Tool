"""Allowlisted, non-destructive reboot commands for authorized Android maintenance."""
_ADB_REBOOT_TARGETS = {
    "system": ("reboot",),
    "recovery": ("reboot", "recovery"),
    "bootloader": ("reboot", "bootloader"),
    "download": ("reboot", "download"),
}
_FASTBOOT_REBOOT_TARGETS = {
    "system": ("reboot",),
    "bootloader": ("reboot-bootloader",),
}


def build_adb_reboot_args(adb_executable, serial, target):
    if not serial or not str(serial).strip():
        raise ValueError("Serial ADB obrigatório.")
    if target not in _ADB_REBOOT_TARGETS:
        raise ValueError("Destino ADB não permitido.")
    return [adb_executable, "-s", str(serial), *_ADB_REBOOT_TARGETS[target]]


def build_fastboot_reboot_args(fastboot_executable, serial, target):
    if not serial or not str(serial).strip():
        raise ValueError("Serial Fastboot obrigatório.")
    if target not in _FASTBOOT_REBOOT_TARGETS:
        raise ValueError("Destino Fastboot não permitido.")
    return [fastboot_executable, "-s", str(serial), *_FASTBOOT_REBOOT_TARGETS[target]]
