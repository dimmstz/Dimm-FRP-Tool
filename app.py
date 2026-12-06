import os
import sys
import subprocess
import webbrowser
import datetime
import json
import re
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from device_diagnostics import parse_battery, parse_storage, classify_adb_state
from firmware_inspector import inspect_firmware
from maintenance import build_adb_reboot_args, build_fastboot_reboot_args

APP_NAME = "Dimm FRP Tool"
VERSION = "1.6.0"


def resource_path(*parts):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


def tool_path(name):
    exe = name + (".exe" if os.name == "nt" else "")
    bundled = resource_path("platform-tools", exe)
    return bundled if os.path.isfile(bundled) else exe


def classify_a12(model="", device="", hardware="", board="", manufacturer=""):
    """Classificação conservadora por modelo e propriedades reportadas."""
    values = " ".join([model, device, hardware, board, manufacturer]).lower()
    normalized = values.replace("_", "-")
    if "sm-a127" in normalized or "a127" in normalized or "s5e3830" in values or "exynos850" in values:
        return "Galaxy A12 Nacho — Exynos 850 (Mali-G52)"
    if "sm-a125" in normalized or "a125" in normalized or "mt6765" in values or "helio p35" in values:
        return "Galaxy A12 — MediaTek Helio P35 (MT6765)"
    if "mediatek" in values and ("a12" in values or "galaxy" in values):
        return "Galaxy A12 — MediaTek (modelo precisa de confirmação)"
    if "exynos" in values and ("a12" in values or "galaxy" in values):
        return "Galaxy A12 — Exynos (modelo precisa de confirmação)"
    return "Não identificado como Galaxy A12; confira o modelo"


def classify_device(model="", manufacturer="", device="", platform=""):
    """Identify only SoC identifiers explicitly reported by Android properties."""
    model = (model or "").strip()
    manufacturer = (manufacturer or "").strip()
    hardware_text = " ".join((device or "", platform or "")).upper()
    chipset_map = (
        ("SM7225", "Qualcomm Snapdragon 750G"),
        ("SM8350", "Qualcomm Snapdragon 888"),
        ("SM8450", "Qualcomm Snapdragon 8 Gen 1"),
        ("SM8550", "Qualcomm Snapdragon 8 Gen 2"),
        ("SM8650", "Qualcomm Snapdragon 8 Gen 3"),
        ("SM8750", "Qualcomm Snapdragon 8 Elite"),
        ("MT6765", "MediaTek Helio P35"),
        ("MT6833", "MediaTek Dimensity 700"),
        ("MT6789", "MediaTek Helio G99"),
        ("S5E3830", "Samsung Exynos 850"),
    )
    chipset = next((name for marker, name in chipset_map if marker in hardware_text), None)
    if chipset:
        return f"{chipset} • {manufacturer or 'fabricante não informado'} • {model or 'modelo não informado'}"
    if model.upper().startswith("SM-") or manufacturer.lower() == "samsung":
        suffix = f" • plataforma {platform}" if platform and platform.lower() not in ("qcom", "samsung") else ""
        return f"Samsung Galaxy / modelo {model or 'não informado'}{suffix}"
    if manufacturer:
        suffix = f" • plataforma {platform}" if platform else ""
        return f"{manufacturer} / modelo {model or 'não informado'}{suffix}"
    if model:
        return f"Modelo {model} (fabricante não confirmado)"
    return f"Plataforma {platform} (fabricante/modelo não confirmados)" if platform else "Dispositivo Android não identificado"


class DimmApp:
    BG = "#10141d"
    PANEL = "#191f2b"
    PANEL2 = "#202838"
    TEXT = "#edf2fa"
    MUTED = "#9aa8bc"
    ACCENT = "#58a6ff"
    GREEN = "#3fb950"
    ORANGE = "#d29922"

    def __init__(self, root):
        self.root = root
        root.title(f"{APP_NAME} • {VERSION}")
        root.geometry("1120x760")
        root.minsize(940, 650)
        root.configure(bg=self.BG)
        self.devices = []
        self.last_report = {}
        self._style()
        self._build()
        self.log(f"{APP_NAME} {VERSION} iniciado.")
        self.log("Diagnóstico e recuperação oficial. Nenhum procedimento de bypass FRP ou apagamento é executado.")
        self.check_tools()

    def _style(self):
        s = ttk.Style()
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        s.configure("TNotebook", background=self.BG, borderwidth=0)
        s.configure("TNotebook.Tab", background=self.PANEL2, foreground=self.TEXT, padding=(16, 9))
        s.map("TNotebook.Tab", background=[("selected", self.ACCENT)], foreground=[("selected", "#08111f")])
        s.configure("Treeview", background=self.PANEL, fieldbackground=self.PANEL, foreground=self.TEXT,
                    rowheight=30, borderwidth=0)
        s.configure("Treeview.Heading", background=self.PANEL2, foreground=self.TEXT, relief="flat")
        s.map("Treeview", background=[("selected", "#24476d")], foreground=[("selected", self.TEXT)])

    def _button(self, parent, label, command, color=None):
        return tk.Button(parent, text=label, command=command, bg=color or self.PANEL2,
                         fg=self.TEXT, activebackground=self.ACCENT, activeforeground="#08111f",
                         relief="flat", padx=12, pady=9, cursor="hand2",
                         font=("Segoe UI", 9, "bold"))

    def _build(self):
        header = tk.Frame(self.root, bg=self.BG)
        header.pack(fill="x", padx=22, pady=(16, 10))
        tk.Label(header, text="DIMM", bg=self.BG, fg=self.ACCENT,
                 font=("Segoe UI", 22, "bold")).pack(side="left")
        tk.Label(header, text=" FRP TOOL", bg=self.BG, fg=self.TEXT,
                 font=("Segoe UI", 22, "bold")).pack(side="left")
        tk.Label(header, text="WINDOWS • ANDROID / SAMSUNG • DIAGNÓSTICO",
                 bg=self.BG, fg=self.MUTED, font=("Segoe UI", 9)).pack(side="left", padx=16, pady=(9, 0))
        self.status = tk.Label(header, text="● PRONTO", bg=self.BG, fg=self.GREEN,
                               font=("Segoe UI", 9, "bold"))
        self.status.pack(side="right", pady=10)

        body = tk.Frame(self.root, bg=self.BG)
        body.pack(fill="both", expand=True, padx=22, pady=8)
        left = tk.Frame(body, bg=self.PANEL, width=250)
        left.pack(side="left", fill="y", padx=(0, 13))
        left.pack_propagate(False)
        tk.Label(left, text="FERRAMENTAS", bg=self.PANEL, fg=self.MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=15, pady=(17, 10))
        self._button(left, "↻  Detectar dispositivos", self.scan, self.ACCENT).pack(fill="x", padx=12, pady=4)
        self._button(left, "▶  Iniciar serviço ADB", self.start_adb).pack(fill="x", padx=12, pady=4)
        self._button(left, "▣  Diagnóstico completo", self.collect_adb).pack(fill="x", padx=12, pady=4)
        self._button(left, "⚙  Diagnóstico Fastboot", self.scan_fastboot).pack(fill="x", padx=12, pady=4)
        self._button(left, "▤  Analisar firmware", self.inspect_firmware_file).pack(fill="x", padx=12, pady=4)
        self._button(left, "⇩  Exportar relatório", self.export_report).pack(fill="x", padx=12, pady=4)
        tk.Frame(left, bg="#30394a", height=1).pack(fill="x", padx=12, pady=13)
        tk.Label(left, text="RECUPERAÇÃO OFICIAL", bg=self.PANEL, fg=self.MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=15, pady=(0, 7))
        self._button(left, "Recuperar conta Google", lambda: self.open_url("https://accounts.google.com/signin/recovery")).pack(fill="x", padx=12, pady=4)
        self._button(left, "Ajuda do Google", lambda: self.open_url("https://support.google.com/accounts/answer/7682439")).pack(fill="x", padx=12, pady=4)
        self._button(left, "Suporte Samsung Brasil", lambda: self.open_url("https://www.samsung.com/br/support/")).pack(fill="x", padx=12, pady=4)
        tk.Frame(left, bg="#30394a", height=1).pack(fill="x", padx=12, pady=13)
        tk.Label(left, text="CHIPSETS IDENTIFICADOS", bg=self.PANEL, fg=self.MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=15, pady=(0, 7))
        tk.Label(left, text="SM-A125F / SM-A125M\nMediaTek Helio P35\n\nSM-A127F (A12 Nacho)\nExynos 850",
                 bg=self.PANEL, fg=self.TEXT, justify="left", font=("Segoe UI", 9)).pack(anchor="w", padx=15)

        right = tk.Frame(body, bg=self.BG)
        right.pack(side="left", fill="both", expand=True)
        cards = tk.Frame(right, bg=self.BG)
        cards.pack(fill="x", pady=(0, 11))
        self.model_var = tk.StringVar(value="Aguardando dispositivo")
        self.chip_var = tk.StringVar(value="Não identificado")
        self.conn_var = tk.StringVar(value="USB não detectado")
        for title, var in [("DISPOSITIVO", self.model_var), ("PLATAFORMA", self.chip_var), ("CONEXÃO", self.conn_var)]:
            card = tk.Frame(cards, bg=self.PANEL, padx=12, pady=11)
            card.pack(side="left", fill="x", expand=True, padx=(0, 7))
            tk.Label(card, text=title, bg=self.PANEL, fg=self.MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
            tk.Label(card, textvariable=var, bg=self.PANEL, fg=self.TEXT, font=("Segoe UI", 9, "bold"),
                     wraplength=210, justify="left").pack(anchor="w", pady=(5, 0))

        notebook = ttk.Notebook(right)
        notebook.pack(fill="both", expand=True)
        tab_devices = tk.Frame(notebook, bg=self.PANEL, padx=13, pady=13)
        tab_recovery = tk.Frame(notebook, bg=self.PANEL, padx=16, pady=16)
        tab_maintenance = tk.Frame(notebook, bg=self.PANEL, padx=16, pady=16)
        tab_apps = tk.Frame(notebook, bg=self.PANEL, padx=13, pady=13)
        tab_firmware = tk.Frame(notebook, bg=self.PANEL, padx=13, pady=13)
        tab_logs = tk.Frame(notebook, bg=self.PANEL, padx=11, pady=11)
        notebook.add(tab_devices, text="Dispositivos")
        notebook.add(tab_recovery, text="Recuperação FRP")
        notebook.add(tab_maintenance, text="Manutenção")
        notebook.add(tab_apps, text="Aplicativos")
        notebook.add(tab_firmware, text="Firmware")
        notebook.add(tab_logs, text="Log técnico")

        tk.Label(tab_devices, text="Dispositivos detectados", bg=self.PANEL, fg=self.TEXT,
                 font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 9))
        self.tree = ttk.Treeview(tab_devices, columns=("serial", "mode", "state", "detail"), show="headings")
        for col, title, width in [("serial", "Serial / Identificador", 210), ("mode", "Modo", 100),
                                  ("state", "Estado", 105), ("detail", "Detalhes USB", 260)]:
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor="w")
        self.tree.pack(fill="both", expand=True)
        tk.Label(tab_devices, text="ADB requer depuração USB ativada e autorização no próprio telefone. O modo Fastboot pode não ser oferecido pelo firmware Samsung.",
                 bg=self.PANEL, fg=self.MUTED, font=("Segoe UI", 9), wraplength=680, justify="left").pack(anchor="w", pady=(9, 0))

        tk.Label(tab_recovery, text="Assistente de recuperação legítima", bg=self.PANEL, fg=self.TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 10))
        steps = [
            ("1. Confirme a propriedade", "Separe comprovante de compra, nota fiscal ou documentação que comprove a propriedade do aparelho."),
            ("2. Recupere a conta Google usada anteriormente", "Acesse a recuperação oficial da conta que estava sincronizada no aparelho. Se a senha foi alterada recentemente, siga o período de segurança informado pelo Google."),
            ("3. Se não recuperar a conta", "Procure uma assistência Samsung autorizada com documento e comprovante de propriedade para avaliação."),
            ("4. Proteja o aparelho", "Não instale arquivos de procedência desconhecida nem execute comandos de apagamento ou gravação de partições. Isso pode causar perda de dados ou inutilizar o telefone.")]
        for title, desc in steps:
            box = tk.Frame(tab_recovery, bg=self.PANEL2, padx=11, pady=9)
            box.pack(fill="x", pady=4)
            tk.Label(box, text=title, bg=self.PANEL2, fg=self.ACCENT, font=("Segoe UI", 10, "bold")).pack(anchor="w")
            tk.Label(box, text=desc, bg=self.PANEL2, fg=self.TEXT, font=("Segoe UI", 9),
                     justify="left", wraplength=700).pack(anchor="w", pady=(4, 0))
        tk.Label(tab_recovery, text="Este aplicativo não remove nem contorna a proteção FRP.",
                 bg=self.PANEL, fg=self.ORANGE, font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 0))


        tk.Label(tab_maintenance, text="Manutenção e modos de inicialização", bg=self.PANEL, fg=self.TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 7))
        tk.Label(tab_maintenance, text="Selecione primeiro um dispositivo na aba Dispositivos. Os comandos abaixo apenas reiniciam o aparelho; não apagam dados, não desbloqueiam bootloader e não gravam partições.",
                 bg=self.PANEL, fg=self.MUTED, font=("Segoe UI", 9), wraplength=700,
                 justify="left").pack(anchor="w", pady=(0, 12))
        adb_group = tk.Frame(tab_maintenance, bg=self.PANEL2, padx=12, pady=11)
        adb_group.pack(fill="x", pady=5)
        tk.Label(adb_group, text="ADB autorizado", bg=self.PANEL2, fg=self.ACCENT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 7))
        adb_buttons = tk.Frame(adb_group, bg=self.PANEL2)
        adb_buttons.pack(fill="x")
        for label, target in (("Reiniciar Android", "system"), ("Recovery", "recovery"),
                              ("Bootloader", "bootloader"), ("Samsung Download Mode", "download")):
            self._button(adb_buttons, label, lambda t=target: self.adb_reboot(t)).pack(side="left", padx=(0, 6), pady=3)
        fastboot_group = tk.Frame(tab_maintenance, bg=self.PANEL2, padx=12, pady=11)
        fastboot_group.pack(fill="x", pady=5)
        tk.Label(fastboot_group, text="Fastboot", bg=self.PANEL2, fg=self.ACCENT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 7))
        fastboot_buttons = tk.Frame(fastboot_group, bg=self.PANEL2)
        fastboot_buttons.pack(fill="x")
        self._button(fastboot_buttons, "Reiniciar Android", lambda: self.fastboot_reboot("system")).pack(side="left", padx=(0, 6))
        self._button(fastboot_buttons, "Reiniciar bootloader", lambda: self.fastboot_reboot("bootloader")).pack(side="left", padx=6)
        tk.Label(tab_maintenance, text="Download Mode Samsung é diferente de Fastboot. A ferramenta só solicita a reinicialização; o flash de firmware não está habilitado nesta versão.",
                 bg=self.PANEL, fg=self.ORANGE, font=("Segoe UI", 9, "bold"),
                 wraplength=700, justify="left").pack(anchor="w", pady=(12, 0))

        tk.Label(tab_apps, text="Gerenciador de aplicativos do dispositivo", bg=self.PANEL, fg=self.TEXT,
                 font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 5))
        tk.Label(tab_apps, text="Lista somente aplicativos instalados pelo usuário em um aparelho com ADB autorizado.",
                 bg=self.PANEL, fg=self.MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 9))
        self.apps_tree = ttk.Treeview(tab_apps, columns=("package",), show="headings", height=13)
        self.apps_tree.heading("package", text="Nome do pacote")
        self.apps_tree.column("package", width=620, anchor="w")
        self.apps_tree.pack(fill="both", expand=True)
        app_actions = tk.Frame(tab_apps, bg=self.PANEL)
        app_actions.pack(fill="x", pady=(9, 0))
        self._button(app_actions, "↻  Listar aplicativos", self.list_installed_apps, self.ACCENT).pack(side="left", padx=(0, 6))
        self._button(app_actions, "Atualizar pela Play Store", self.update_selected_app).pack(side="left", padx=6)
        self._button(app_actions, "Abrir informações / desinstalar", self.open_selected_app_settings).pack(side="left", padx=6)
        tk.Label(tab_apps, text="A atualização é encaminhada à página oficial do app na Google Play. Para remover, o Android abre a tela de informações; a desinstalação é manual e confirmada no próprio telefone. Apps do sistema e componentes de segurança não são alterados.",
                 bg=self.PANEL, fg=self.ORANGE, font=("Segoe UI", 9), wraplength=720, justify="left").pack(anchor="w", pady=(10, 0))

        tk.Label(tab_firmware, text="Analisador local de firmware", bg=self.PANEL, fg=self.TEXT,
                 font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 5))
        tk.Label(tab_firmware, text="Inspeciona nomes, tamanho, SHA-256 e índice de arquivos BL / AP / CP / CSC. Não extrai arquivos e não grava no telefone.",
                 bg=self.PANEL, fg=self.MUTED, font=("Segoe UI", 9), wraplength=720,
                 justify="left").pack(anchor="w", pady=(0, 9))
        self._button(tab_firmware, "Selecionar arquivo de firmware", self.inspect_firmware_file, self.ACCENT).pack(anchor="w", pady=(0, 9))
        self.firmware_text = tk.Text(tab_firmware, bg="#0b0f16", fg="#c9d5e5", insertbackground="white",
                                     relief="flat", font=("Consolas", 9), wrap="word")
        self.firmware_text.pack(fill="both", expand=True)
        self.firmware_text.insert("end", "Selecione um arquivo BL, AP, CP, CSC, HOME_CSC, TAR.MD5 ou ZIP para análise local.\n")

        self.logbox = tk.Text(tab_logs, bg="#0b0f16", fg="#c9d5e5", insertbackground="white",
                              relief="flat", font=("Consolas", 9), wrap="word")
        self.logbox.pack(fill="both", expand=True)
        controls = tk.Frame(tab_logs, bg=self.PANEL)
        controls.pack(fill="x", pady=(7, 0))
        self._button(controls, "Salvar log", self.save_log).pack(side="left")
        self._button(controls, "Limpar", self.clear_log).pack(side="left", padx=7)

        tk.Label(self.root, text=f"Dimm FRP Tool {VERSION} • Manutenção autorizada • Não executa bypass FRP ou flash automático",
                 bg=self.BG, fg=self.MUTED, font=("Segoe UI", 8)).pack(fill="x", padx=22, pady=(0, 10))

    def log(self, msg):
        stamp = datetime.datetime.now().strftime("%H:%M:%S")
        if hasattr(self, "logbox"):
            self.logbox.insert("end", f"[{stamp}] {msg}\n")
            self.logbox.see("end")

    def run_cmd(self, args, timeout=15):
        try:
            proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), errors="replace")
            return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
        except FileNotFoundError:
            return 127, f"Executável não encontrado: {args[0]}"
        except subprocess.TimeoutExpired:
            return 124, "Tempo limite excedido ao aguardar a ferramenta."
        except Exception as exc:
            return 1, str(exc)

    def check_tools(self):
        for name in ("adb", "fastboot"):
            rc, out = self.run_cmd([tool_path(name), "--version"], timeout=8)
            self.log(f"{name}: {'OK' if rc == 0 else 'não disponível'} — {(out.strip().splitlines() or [''])[0]}")

    def start_adb(self):
        rc, out = self.run_cmd([tool_path("adb"), "start-server"], timeout=20)
        self.log("Iniciar serviço ADB: " + (out.strip() or f"código {rc}"))
        if rc == 0:
            self.status.config(text="● ADB ATIVO", fg=self.GREEN)
            self.scan()
        else:
            messagebox.showerror("ADB", out or "Não foi possível iniciar o serviço ADB.")

    def scan(self):
        self.status.config(text="● VERIFICANDO", fg=self.ORANGE)
        self.root.update_idletasks()
        self.tree.delete(*self.tree.get_children())
        found = []
        rc, out = self.run_cmd([tool_path("adb"), "devices", "-l"])
        if rc == 0:
            for line in out.splitlines()[1:]:
                line = line.strip()
                if not line or line.startswith("*"):
                    continue
                parts = line.split()
                if len(parts) >= 2:
                    found.append((parts[0], "ADB", parts[1], " ".join(parts[2:])))
        else:
            self.log("Falha no ADB: " + out.strip())
        rc2, out2 = self.run_cmd([tool_path("fastboot"), "devices"])
        if rc2 == 0:
            for line in out2.splitlines():
                parts = line.split()
                if len(parts) >= 2:
                    found.append((parts[0], "Fastboot", parts[1], ""))
        for serial, mode, state, detail in found:
            self.tree.insert("", "end", values=(serial, mode, state, detail))
            self.log(f"{mode}: {serial} | estado={state} | {detail}".rstrip())
        self.devices = found
        if found:
            self.conn_var.set(f"{len(found)} dispositivo(s) detectado(s)")
            self.status.config(text="● DISPOSITIVO ENCONTRADO", fg=self.GREEN)
        else:
            self.conn_var.set("Nenhum dispositivo detectado")
            self.status.config(text="● AGUARDANDO USB", fg=self.ORANGE)
            self.log("Nenhum dispositivo ADB/Fastboot. Verifique cabo de dados, driver Samsung e modo USB.")
        return found

    def selected_device(self):
        selection = self.tree.selection()
        if not selection:
            return None
        vals = self.tree.item(selection[0], "values")
        return vals if vals else None

    def collect_adb(self):
        selected = self.selected_device()
        if not selected or selected[1] != "ADB":
            messagebox.showinfo("Seleção necessária", "Selecione um dispositivo em modo ADB na lista.")
            return
        serial = selected[0]
        props = [
            "ro.product.model", "ro.product.device", "ro.product.name", "ro.product.manufacturer",
            "ro.build.version.release", "ro.build.version.sdk", "ro.build.display.id",
            "ro.build.version.security_patch", "ro.build.fingerprint", "ro.bootloader",
            "ro.hardware", "ro.board.platform", "ro.soc.manufacturer", "ro.soc.model", "ro.boot.hardware",
            "ro.boot.flash.locked", "ro.boot.vbmeta.device_state", "ro.boot.verifiedbootstate",
            "ril.official_csc_code", "ro.csc.sales_code", "persist.sys.omc_code"
        ]
        data = {}
        self.log(f"Iniciando diagnóstico ADB de leitura para {serial}.")
        for prop in props:
            rc, out = self.run_cmd([tool_path("adb"), "-s", serial, "shell", "getprop", prop])
            data[prop] = out.strip() if rc == 0 else "indisponível"
        rc_bat, battery = self.run_cmd([tool_path("adb"), "-s", serial, "shell", "dumpsys", "battery"])
        rc_disk, disk = self.run_cmd([tool_path("adb"), "-s", serial, "shell", "df", "-h", "/data"])
        rc_usb, usb = self.run_cmd([tool_path("adb"), "-s", serial, "get-state"])
        model = data.get("ro.product.model", "")
        manufacturer = data.get("ro.product.manufacturer", "")
        a12_class = classify_a12(model, data.get("ro.product.device", ""), data.get("ro.hardware", ""),
                                 data.get("ro.board.platform", ""), data.get("ro.soc.manufacturer", ""))
        platform_name = a12_class if "Galaxy A12" in a12_class else classify_device(model, manufacturer, data.get("ro.hardware", ""), data.get("ro.soc.model", "") or data.get("ro.board.platform", ""))
        self.model_var.set(model or "Modelo não informado")
        self.chip_var.set(platform_name)
        adb_state = usb.strip() if rc_usb == 0 else "indisponível"
        adb_state_detail = classify_adb_state(adb_state)
        battery_metrics = parse_battery(battery) if rc_bat == 0 else parse_battery("")
        storage_metrics = parse_storage(disk) if rc_disk == 0 else parse_storage("")
        self.conn_var.set("ADB " + adb_state_detail)
        self.last_report = {"app": APP_NAME, "version": VERSION, "timestamp": datetime.datetime.now().isoformat(),
                            "serial": serial, "properties": data, "battery": battery.strip(),
                            "storage_data": disk.strip(), "adb_state": usb.strip(), "classification": platform_name,
                            "battery_command_exit_code": rc_bat, "storage_command_exit_code": rc_disk,
                            "battery_metrics": battery_metrics, "storage_metrics": storage_metrics,
                            "adb_state_detail": adb_state_detail,
                            "diagnostic_warnings": ([ "Leitura de bateria indisponível." ] if rc_bat != 0 or battery_metrics["level_percent"] is None else []) + ([ "Leitura de armazenamento /data indisponível." ] if rc_disk != 0 or storage_metrics["size"] is None else []),
                            "security_patch": data.get("ro.build.version.security_patch", ""),
                            "build_fingerprint": data.get("ro.build.fingerprint", ""),
                            "bootloader": data.get("ro.bootloader", ""),
                            "boot_state_indicators": {"flash_locked": data.get("ro.boot.flash.locked", ""),
                                "vbmeta_device_state": data.get("ro.boot.vbmeta.device_state", ""),
                                "verified_boot_state": data.get("ro.boot.verifiedbootstate", "")},
                            "csc_indicators": {"official_csc": data.get("ril.official_csc_code", ""),
                                "sales_code": data.get("ro.csc.sales_code", ""),
                                "omc_code": data.get("persist.sys.omc_code", "")},
                            "frp_status": "Não verificável por ADB padrão; nenhum estado FRP foi inferido."}
        self.log("----- PROPRIEDADES ANDROID -----")
        for key, value in data.items():
            self.log(f"{key}: {value or '(vazio)'}")
        self.log("----- BATERIA -----\n" + (battery.strip() or "Sem dados"))
        self.log("Resumo da bateria: " + json.dumps(battery_metrics, ensure_ascii=False))
        self.log("----- ARMAZENAMENTO /DATA -----\n" + (disk.strip() or "Sem dados"))
        self.log("Resumo do armazenamento: " + json.dumps(storage_metrics, ensure_ascii=False))
        self.log("Estado ADB: " + adb_state_detail)
        for warning in self.last_report["diagnostic_warnings"]:
            self.log("AVISO: " + warning)
        self.log("Identificação: " + platform_name)
        self.log("Patch de segurança: " + (data.get("ro.build.version.security_patch") or "não informado"))
        self.log("Bootloader: " + (data.get("ro.bootloader") or "não informado"))
        self.log("FRP: estado não verificável por ADB padrão; nenhuma alteração foi executada.")
        messagebox.showinfo("Diagnóstico concluído", f"Modelo: {model or 'não informado'}\nPlataforma: {platform_name}\n\nRelatório disponível para exportação.")

    @staticmethod
    def valid_package_name(package):
        """Aceita apenas identificadores Android convencionais, sem argumentos de shell."""
        return bool(re.fullmatch(r"[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+", package or ""))

    def _authorized_adb_serial(self):
        selected = self.selected_device()
        if not selected or selected[1] != "ADB" or selected[2] != "device":
            messagebox.showinfo("ADB não autorizado", "Selecione um dispositivo ADB com estado 'device'. Autorize a depuração USB no próprio telefone.")
            return None
        return selected[0]

    def list_installed_apps(self):
        serial = self._authorized_adb_serial()
        if not serial:
            return
        rc, out = self.run_cmd([tool_path("adb"), "-s", serial, "shell", "pm", "list", "packages", "-3"], timeout=30)
        if rc != 0:
            self.log("Falha ao listar aplicativos: " + out.strip())
            messagebox.showerror("Aplicativos", out or "Não foi possível consultar os aplicativos.")
            return
        packages = sorted({line.strip().removeprefix("package:") for line in out.splitlines()
                           if line.strip().startswith("package:")})
        self.apps_tree.delete(*self.apps_tree.get_children())
        for package in packages:
            self.apps_tree.insert("", "end", values=(package,))
        self.log(f"Gerenciador: {len(packages)} aplicativo(s) de usuário encontrados em {serial}.")
        if not packages:
            messagebox.showinfo("Aplicativos", "Nenhum aplicativo de usuário foi retornado pelo Android.")

    def selected_package(self):
        selection = self.apps_tree.selection()
        if not selection:
            messagebox.showinfo("Seleção necessária", "Selecione um aplicativo na lista.")
            return None
        values = self.apps_tree.item(selection[0], "values")
        package = values[0] if values else ""
        if not self.valid_package_name(package):
            messagebox.showerror("Pacote inválido", "O identificador do aplicativo não passou na validação.")
            return None
        return package

    def update_selected_app(self):
        package = self.selected_package()
        if not package:
            return
        # Não baixa APKs de terceiros nem instala pacotes arbitrários: encaminha à ficha oficial da Play Store.
        url = "https://play.google.com/store/apps/details?id=" + package
        self.open_url(url)
        self.log(f"Atualização oficial solicitada pelo usuário: página Google Play para {package}.")

    def open_selected_app_settings(self):
        serial = self._authorized_adb_serial()
        if not serial:
            return
        package = self.selected_package()
        if not package:
            return
        if not messagebox.askyesno("Abrir informações do app",
                                   f"O Android abrirá as informações de {package}.\n\nSe disponível, você poderá desinstalar manualmente pelo próprio sistema. Deseja continuar?"):
            return
        rc, out = self.run_cmd([tool_path("adb"), "-s", serial, "shell", "am", "start",
                                "-a", "android.settings.APPLICATION_DETAILS_SETTINGS",
                                "-d", "package:" + package], timeout=20)
        if rc == 0:
            self.log(f"Tela de informações aberta para {package}. Nenhuma desinstalação foi executada pelo Dimm FRP Tool.")
            messagebox.showinfo("Informações do aplicativo",
                                "Confira o nome do app no telefone e use a opção Desinstalar do Android, se ela estiver disponível.")
        else:
            self.log("Não foi possível abrir informações do app: " + out.strip())
            messagebox.showerror("Android", out or "Falha ao abrir as informações do aplicativo.")

    def scan_fastboot(self):
        rc, out = self.run_cmd([tool_path("fastboot"), "devices"], timeout=15)
        devices = [line.split()[0] for line in out.splitlines() if len(line.split()) >= 2]
        self.log("Detecção Fastboot: " + (out.strip() or "nenhum dispositivo encontrado"))
        if rc != 0 or not devices:
            messagebox.showinfo("Fastboot", "Nenhum dispositivo Fastboot detectado. Em muitos Samsung, Download Mode é uma interface diferente e não é Fastboot.")
            return
        serial = devices[0]
        variables = ("product", "version-bootloader", "unlocked", "secure", "current-slot", "is-userspace")
        details = {}
        for variable in variables:
            qrc, qout = self.run_cmd([tool_path("fastboot"), "-s", serial, "getvar", variable], timeout=12)
            details[variable] = qout.strip() if qrc == 0 or qout.strip() else "não informado"
            self.log(f"Fastboot getvar {variable}: {details[variable]}")
        if not self.last_report:
            self.last_report = {"app": APP_NAME, "version": VERSION, "timestamp": datetime.datetime.now().isoformat()}
        self.last_report["fastboot"] = {"serial": serial, "variables": details,
                                        "note": "Somente leitura; nenhum comando de desbloqueio, flash ou apagamento foi executado."}
        self.conn_var.set("Fastboot • diagnóstico de leitura")
        self.status.config(text="● FASTBOOT DETECTADO", fg=self.GREEN)
        messagebox.showinfo("Diagnóstico Fastboot", f"Dispositivo: {serial}\nProduto: {details.get('product', 'não informado')}\nBootloader: {details.get('version-bootloader', 'não informado')}\nDesbloqueado: {details.get('unlocked', 'não informado')}\n\nDados completos registrados no log e relatório.")


    def adb_reboot(self, target):
        selected = self.selected_device()
        if not selected or selected[1] != "ADB" or selected[2] != "device":
            messagebox.showwarning("ADB necessário", "Selecione um dispositivo ADB autorizado na aba Dispositivos.")
            return
        serial = selected[0]
        rc, state = self.run_cmd([tool_path("adb"), "-s", serial, "get-state"], timeout=10)
        if rc != 0 or state.strip() != "device":
            messagebox.showerror("ADB", "O dispositivo não está autorizado. Nenhum comando foi enviado.")
            self.log(f"Reboot cancelado para {serial}: estado ADB={state.strip() or rc}.")
            return
        if target == "download":
            mrc, manufacturer = self.run_cmd([tool_path("adb"), "-s", serial, "shell", "getprop", "ro.product.manufacturer"], timeout=10)
            if mrc != 0 or manufacturer.strip().lower() != "samsung":
                messagebox.showwarning("Modo incompatível", "Download Mode só é solicitado quando o fabricante Samsung é confirmado.")
                return
        labels = {"system": "Android", "recovery": "Recovery", "bootloader": "Bootloader", "download": "Samsung Download Mode"}
        label = labels.get(target)
        if not label:
            messagebox.showerror("Manutenção", "Destino não permitido.")
            return
        if not messagebox.askyesno("Confirmar reinicialização",
                                   f"O dispositivo {serial} será reiniciado para {label}.\\n\\nNenhum dado será apagado. Continuar?"):
            return
        try:
            args = build_adb_reboot_args(tool_path("adb"), serial, target)
        except ValueError as exc:
            messagebox.showerror("Manutenção", str(exc))
            return
        result, output = self.run_cmd(args, timeout=20)
        if result == 0:
            self.log(f"Comando ADB enviado: {serial} -> {label}.")
            self.conn_var.set(f"Reiniciando para {label}")
            messagebox.showinfo("Manutenção", f"Comando enviado. O telefone deve reiniciar para {label}.")
        else:
            self.log(f"Falha ao reiniciar {serial} para {label}: {output.strip()}")
            messagebox.showerror("ADB", output or "Falha ao solicitar reinicialização.")

    def fastboot_reboot(self, target):
        selected = self.selected_device()
        if not selected or selected[1] != "Fastboot" or selected[2].lower() != "fastboot":
            messagebox.showwarning("Fastboot necessário", "Selecione um dispositivo Fastboot na aba Dispositivos.")
            return
        serial = selected[0]
        label = "Android" if target == "system" else "bootloader"
        if not messagebox.askyesno("Confirmar reinicialização",
                                   f"O dispositivo {serial} será reiniciado para {label}.\\n\\nNenhuma partição será gravada. Continuar?"):
            return
        try:
            args = build_fastboot_reboot_args(tool_path("fastboot"), serial, target)
        except ValueError as exc:
            messagebox.showerror("Fastboot", str(exc))
            return
        result, output = self.run_cmd(args, timeout=25)
        if result == 0:
            self.log(f"Comando Fastboot enviado: {serial} -> {label}.")
            self.conn_var.set(f"Reiniciando para {label}")
            messagebox.showinfo("Fastboot", f"Comando enviado para reiniciar em {label}.")
        else:
            self.log(f"Falha no Fastboot reboot: {output.strip()}")
            messagebox.showerror("Fastboot", output or "Falha ao solicitar reinicialização.")

    def inspect_firmware_file(self):
        path = filedialog.askopenfilename(
            title="Selecionar pacote de firmware",
            filetypes=[("Pacotes de firmware", "*.tar *.tar.md5 *.zip *.img *.bin"),
                       ("Todos os arquivos", "*.*")]
        )
        if not path:
            return
        device_model = None
        device_bootloader = None
        selected = self.selected_device()
        if selected and selected[1] == "ADB" and selected[2] == "device":
            model_rc, model_out = self.run_cmd([tool_path("adb"), "-s", selected[0], "shell", "getprop", "ro.product.model"], timeout=10)
            boot_rc, boot_out = self.run_cmd([tool_path("adb"), "-s", selected[0], "shell", "getprop", "ro.bootloader"], timeout=10)
            if model_rc == 0 and model_out.strip():
                device_model = model_out.strip()
            if boot_rc == 0 and boot_out.strip():
                device_bootloader = boot_out.strip()
        try:
            result = inspect_firmware(path, device_model=device_model, device_bootloader=device_bootloader)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Análise de firmware", str(exc))
            self.log("Falha ao analisar firmware: " + str(exc))
            return
        self.firmware_text.delete("1.0", "end")
        self.firmware_text.insert("end", json.dumps(result, ensure_ascii=False, indent=2))
        self.log("Firmware analisado localmente: " + result["filename"])
        self.log("Classificação: " + result["classification"]["description"] + " | SHA-256: " + result["sha256"])
        if not self.last_report:
            self.last_report = {"app": APP_NAME, "version": VERSION, "timestamp": datetime.datetime.now().isoformat()}
        self.last_report["firmware_inspection"] = result
        messagebox.showinfo("Análise concluída", "Pacote analisado. Nenhum arquivo foi extraído e nenhum dispositivo foi modificado.")

    def open_url(self, url):
        webbrowser.open(url)
        self.log("Página oficial aberta: " + url)

    def save_log(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Arquivo de texto", "*.txt")],
                                            initialfile="dimm-frp-diagnostic.txt")
        if path:
            with open(path, "w", encoding="utf-8") as stream:
                stream.write(self.logbox.get("1.0", "end"))
            messagebox.showinfo("Log salvo", path)

    def export_report(self):
        if not self.last_report:
            messagebox.showinfo("Relatório", "Faça primeiro um diagnóstico ADB de um dispositivo autorizado.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Relatório JSON", "*.json"), ("Texto", "*.txt")],
                                            initialfile="dimm-android-diagnostic.json")
        if path:
            with open(path, "w", encoding="utf-8") as stream:
                json.dump(self.last_report, stream, ensure_ascii=False, indent=2)
            messagebox.showinfo("Relatório exportado", path)
            self.log("Relatório exportado: " + path)

    def clear_log(self):
        self.logbox.delete("1.0", "end")


if __name__ == "__main__":
    root = tk.Tk()
    app = DimmApp(root)
    root.mainloop()
