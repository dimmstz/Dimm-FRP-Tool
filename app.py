import os
import sys
import subprocess
import webbrowser
import datetime
import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

APP_NAME = "Dimm FRP Tool"
VERSION = "1.1.0"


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
        tk.Label(header, text="WINDOWS • GALAXY A12 • EXYNOS / MEDIATEK",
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
        self._button(left, "⚙  Verificar Fastboot", self.scan_fastboot).pack(fill="x", padx=12, pady=4)
        self._button(left, "⇩  Exportar relatório", self.export_report).pack(fill="x", padx=12, pady=4)
        tk.Frame(left, bg="#30394a", height=1).pack(fill="x", padx=12, pady=13)
        tk.Label(left, text="RECUPERAÇÃO OFICIAL", bg=self.PANEL, fg=self.MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=15, pady=(0, 7))
        self._button(left, "Recuperar conta Google", lambda: self.open_url("https://accounts.google.com/signin/recovery")).pack(fill="x", padx=12, pady=4)
        self._button(left, "Ajuda do Google", lambda: self.open_url("https://support.google.com/accounts/answer/7682439")).pack(fill="x", padx=12, pady=4)
        self._button(left, "Suporte Samsung Brasil", lambda: self.open_url("https://www.samsung.com/br/support/")).pack(fill="x", padx=12, pady=4)
        tk.Frame(left, bg="#30394a", height=1).pack(fill="x", padx=12, pady=13)
        tk.Label(left, text="MODELOS SUPORTADOS", bg=self.PANEL, fg=self.MUTED,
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
        tab_logs = tk.Frame(notebook, bg=self.PANEL, padx=11, pady=11)
        notebook.add(tab_devices, text="Dispositivos")
        notebook.add(tab_recovery, text="Recuperação FRP")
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

        self.logbox = tk.Text(tab_logs, bg="#0b0f16", fg="#c9d5e5", insertbackground="white",
                              relief="flat", font=("Consolas", 9), wrap="word")
        self.logbox.pack(fill="both", expand=True)
        controls = tk.Frame(tab_logs, bg=self.PANEL)
        controls.pack(fill="x", pady=(7, 0))
        self._button(controls, "Salvar log", self.save_log).pack(side="left")
        self._button(controls, "Limpar", self.clear_log).pack(side="left", padx=7)

        tk.Label(self.root, text=f"Dimm FRP Tool {VERSION} • Diagnóstico autorizado • Não executa bypass FRP",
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
        props = ["ro.product.model", "ro.product.device", "ro.product.name", "ro.product.manufacturer",
                 "ro.build.version.release", "ro.build.version.sdk", "ro.build.display.id",
                 "ro.hardware", "ro.board.platform", "ro.soc.manufacturer", "ro.boot.hardware"]
        data = {}
        self.log(f"Iniciando diagnóstico ADB de leitura para {serial}.")
        for prop in props:
            rc, out = self.run_cmd([tool_path("adb"), "-s", serial, "shell", "getprop", prop])
            data[prop] = out.strip() if rc == 0 else "indisponível"
        rc_bat, battery = self.run_cmd([tool_path("adb"), "-s", serial, "shell", "dumpsys", "battery"])
        rc_disk, disk = self.run_cmd([tool_path("adb"), "-s", serial, "shell", "df", "-h", "/data"])
        rc_usb, usb = self.run_cmd([tool_path("adb"), "-s", serial, "get-state"])
        model = data.get("ro.product.model", "")
        platform_name = classify_a12(model, data.get("ro.product.device", ""), data.get("ro.hardware", ""),
                                     data.get("ro.board.platform", ""), data.get("ro.soc.manufacturer", ""))
        self.model_var.set(model or "Modelo não informado")
        self.chip_var.set(platform_name)
        self.conn_var.set("ADB autorizado" if rc_usb == 0 and "device" in usb else "ADB sem autorização")
        self.last_report = {"app": APP_NAME, "version": VERSION, "timestamp": datetime.datetime.now().isoformat(),
                            "serial": serial, "properties": data, "battery": battery.strip(),
                            "storage_data": disk.strip(), "adb_state": usb.strip(), "classification": platform_name,
                            "battery_command_exit_code": rc_bat, "storage_command_exit_code": rc_disk}
        self.log("----- PROPRIEDADES ANDROID -----")
        for key, value in data.items():
            self.log(f"{key}: {value or '(vazio)'}")
        self.log("----- BATERIA -----\n" + (battery.strip() or "Sem dados"))
        self.log("----- ARMAZENAMENTO /DATA -----\n" + (disk.strip() or "Sem dados"))
        self.log("Identificação: " + platform_name)
        if "Não identificado" in platform_name:
            self.log("Aviso: o dispositivo conectado não foi confirmado como Galaxy A12.")
        messagebox.showinfo("Diagnóstico concluído", f"Modelo: {model or 'não informado'}\nPlataforma: {platform_name}\n\nRelatório disponível para exportação.")

    def scan_fastboot(self):
        rc, out = self.run_cmd([tool_path("fastboot"), "devices"])
        self.log("Verificação Fastboot: " + (out.strip() or "nenhum dispositivo encontrado"))
        if rc == 0 and out.strip():
            self.conn_var.set("Dispositivo em Fastboot")
        else:
            messagebox.showinfo("Fastboot", "Nenhum dispositivo Fastboot detectado. Em muitos Samsung, o modo de download não é Fastboot.")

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
                                            initialfile="dimm-a12-diagnostic.json")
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
