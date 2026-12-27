#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pulizia PC portatile - per Windows
Portatile Windows 11 - AMD Ryzen 5 - Radeon integrata - 16 GB RAM

Finestra grafica (Tkinter, gia' incluso in Python: niente da installare).
- File temporanei e cache di Windows (il browser NON viene toccato)
- Cestino (solo dopo conferma)
- Cache icone e miniature
- Programmi in avvio (mai disattivati senza conferma)
- Potenzia il PC (funzioni reversibili, sempre con conferma)

Non tocca mai: documenti, foto, video, Download personali,
password, cronologia browser.
Avvio: doppio clic sul file, oppure tasto destro -> Apri con -> Python.
"""
import ctypes
import os
import shutil
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import messagebox, ttk
except ImportError:
    print("Tkinter non disponibile: reinstalla Python da python.org "
          "lasciando spuntata l'opzione tcl/tk.")
    raise SystemExit(1)

IS_WINDOWS = sys.platform.startswith("win")
LOCAL = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
APPDATA = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
TEMP_USER = Path(os.environ.get("TEMP", LOCAL / "Temp"))
WIN_DIR = Path(os.environ.get("SystemRoot", r"C:\Windows"))
BACKUP_DIR = Path.home() / "PuliziaPC-Backup-Avvio"
STARTUP_DIR = APPDATA / "Microsoft/Windows/Start Menu/Programs/Startup"
EXPLORER_DIR = LOCAL / "Microsoft/Windows/Explorer"
WU_DIR = WIN_DIR / "SoftwareDistribution/Download"

# (id, etichetta, cartella) - SOLO queste cartelle vengono svuotate.
TEMP_CATEGORIES = [
    ("temp_utente", "Temporanei utente", TEMP_USER),
    ("temp_windows", "Temporanei Windows", WIN_DIR / "Temp"),
    ("d3d", "Cache DirectX", LOCAL / "D3DSCache"),
    ("amd_dx", "Cache shader AMD Radeon", LOCAL / "AMD/DxCache"),
    ("amd_gl", "Cache OpenGL AMD Radeon", LOCAL / "AMD/GLCache"),
    ("wer", "Segnalazioni errori Windows", LOCAL / "Microsoft/Windows/WER"),
    ("crash", "Dump arresti programmi", LOCAL / "CrashDumps"),
]
ALLOWED_CLEAN_DIRS = {str(p).lower() for _, _, p in TEMP_CATEGORIES}
ALLOWED_CLEAN_DIRS.add(str(WU_DIR).lower())

GUID_PRESTAZIONI = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
GUID_BILANCIATO = "381b4222-f694-41f0-9685-ff5bb260df2e"


def fmt_mb(num_bytes):
    return f"{num_bytes / (1024 * 1024):.1f} MB".replace(".", ",")


def dir_size(path):
    total = 0
    if not path.exists():
        return 0
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs
                   if not os.path.islink(os.path.join(root, d))]
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return total


def icon_cache_files():
    found = []
    for folder in (LOCAL, EXPLORER_DIR):
        if folder.exists():
            for pattern in ("iconcache*.db", "thumbcache*.db", "IconCache.db"):
                found.extend(folder.glob(pattern))
    return sorted(set(found))


def icon_cache_size():
    total = 0
    for f in icon_cache_files():
        try:
            total += f.stat().st_size
        except OSError:
            pass
    return total


class _SHQUERYRBINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong),
                ("i64Size", ctypes.c_longlong),
                ("i64NumItems", ctypes.c_longlong)]


def recycle_size():
    """Dimensione cestino in byte (0 se non leggibile)."""
    if not IS_WINDOWS:
        return 0
    try:
        info = _SHQUERYRBINFO()
        info.cbSize = ctypes.sizeof(info)
        result = ctypes.windll.shell32.SHQueryRecycleBinW(
            None, ctypes.byref(info))
        return int(info.i64Size) if result == 0 else 0
    except Exception:
        return 0


def empty_recycle_bin():
    if not IS_WINDOWS:
        return False
    try:
        # 0x1 niente conferma, 0x2 niente finestra progresso, 0x4 niente suono
        result = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x7)
        return result in (0, -2147418113)  # ok oppure gia' vuoto
    except Exception:
        return False


def is_admin():
    if not IS_WINDOWS:
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def clean_dir_contents(path):
    """Svuota SOLO il contenuto di una cartella consentita.
    Ritorna (byte liberati circa, elementi saltati perche' in uso)."""
    if str(path).lower() not in ALLOWED_CLEAN_DIRS:
        raise ValueError(f"Cartella non consentita: {path}")
    freed, skipped = 0, 0
    if not path.exists():
        return freed, skipped
    for entry in list(path.iterdir()):
        try:
            size = dir_size(entry) if entry.is_dir() and not entry.is_symlink() \
                else entry.stat().st_size
        except OSError:
            size = 0
        try:
            if entry.is_dir() and not entry.is_symlink():
                shutil.rmtree(entry)
            else:
                entry.unlink()
            freed += size
        except OSError:
            skipped += 1  # file in uso: normale e sicuro saltarlo
    return freed, skipped


def run_hidden(args, timeout=120):
    """Esegue un comando senza aprire finestre nere. Ritorna (codice, testo)."""
    try:
        proc = subprocess.run(
            args, capture_output=True, text=True, timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except Exception as exc:
        return 1, str(exc)


def log_file_path():
    try:
        here = Path(__file__).resolve().parent
    except Exception:
        here = Path.home()
    return here / "PuliziaPC-riepilogo.txt"


def write_log(text):
    try:
        with open(log_file_path(), "a", encoding="utf-8") as fh:
            fh.write(f"{datetime.now():%d/%m/%Y %H:%M} - {text}\n")
    except OSError:
        pass


# ---------------- Programmi in avvio ----------------
KEEP_WORDS = ("security", "defender", "antivirus", "amd", "radeon",
              "realtek", "touchpad", "synaptics", "elan", "wifi", "wi-fi",
              "bluetooth", "intel", "nvidia", "driver", "windows")
MAYBE_WORDS = ("spotify", "discord", "steam", "epic", "zoom", "skype",
               "teams", "adobe", "onedrive", "dropbox", "whatsapp",
               "telegram", "update", "updater", "launcher")


def startup_advice(name):
    low = name.lower()
    if any(w in low for w in KEEP_WORDS):
        return "Lascia attivo"
    if any(w in low for w in MAYBE_WORDS):
        return "Di solito si puo' disattivare"
    return "Non riconosciuto: lascia attivo"


def list_startup():
    """Lista voci avvio: dict con nome, origine, comando, consiglio."""
    items = []
    if IS_WINDOWS:
        import winreg
        for hive, label in ((winreg.HKEY_CURRENT_USER, "Registro utente"),
                            (winreg.HKEY_LOCAL_MACHINE, "Registro sistema")):
            try:
                key = winreg.OpenKey(
                    hive, r"Software\Microsoft\Windows\CurrentVersion\Run")
            except OSError:
                continue
            idx = 0
            while True:
                try:
                    name, value, _ = winreg.EnumValue(key, idx)
                except OSError:
                    break
                items.append({"name": name, "source": label,
                              "command": str(value),
                              "advice": startup_advice(name)})
                idx += 1
            winreg.CloseKey(key)
    if STARTUP_DIR.exists():
        for f in sorted(STARTUP_DIR.iterdir()):
            if f.is_file() and f.name.lower() != "desktop.ini":
                items.append({"name": f.name, "source": "Cartella Avvio",
                              "command": str(f),
                              "advice": startup_advice(f.name)})
    return items


def disable_startup(item):
    """Disattiva una voce utente con backup. Ritorna messaggio."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    if item["source"] == "Registro utente":
        import winreg
        run_hidden(["reg", "export",
                    r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run",
                    str(BACKUP_DIR / f"backup-avvio-{stamp}.reg"), "/y"])
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0, winreg.KEY_SET_VALUE)
        winreg.DeleteValue(key, item["name"])
        winreg.CloseKey(key)
        return (f"'{item['name']}' non partira' piu' da solo.\n"
                f"Backup in {BACKUP_DIR}: doppio clic sul file .reg "
                "per ripristinare tutto.")
    if item["source"] == "Cartella Avvio":
        src = Path(item["command"])
        shutil.move(str(src), str(BACKUP_DIR / src.name))
        return (f"'{item['name']}' spostato nel backup {BACKUP_DIR}.\n"
                "Per riattivarlo, rimetti il file nella cartella Avvio.")
    return ("Questa voce e' di sistema: disattivala da Gestione attivita' "
            "(App di avvio, tasto destro, Disabilita).")


# ---------------- Finestra principale ----------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Pulizia PC portatile")
        self.geometry("1180x800")
        self.minsize(1020, 680)
        self.sizes = {}
        self.busy = False
        self._build_ui()
        self.log("Ciao. Prima premi ANALIZZA: ti mostro cosa si "
                 "puo' pulire e quanto spazio si libera, senza "
                 "cancellare niente.")
        self.log("Il browser non viene mai toccato: niente cronologia, "
                 "password o cookie. Documenti, foto e Download "
                 "personali restano al sicuro.")
        if not IS_WINDOWS:
            self.log("Attenzione: questa app e' fatta per Windows 11.")

    def _build_ui(self):
        style = ttk.Style(self)
        try:
            style.theme_use("vista")
        except tk.TclError:
            pass
        style.configure("Big.TButton", font=("Segoe UI", 12), padding=10)
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("Sub.TLabel", font=("Segoe UI", 10))
        style.configure("TCheckbutton", font=("Segoe UI", 11), padding=4)

        ttk.Label(self, text="Pulizia PC portatile",
                  style="Title.TLabel").pack(anchor="w", padx=16, pady=(12, 0))
        admin = "Si" if is_admin() else "No (alcuni file di sistema verranno saltati, va bene lo stesso)"
        ttk.Label(self, style="Sub.TLabel",
                  text="Windows 11 - Ryzen 5 - Radeon integrata - 16 GB RAM"
                       f"   |   Amministratore: {admin}").pack(
            anchor="w", padx=16, pady=(0, 8))

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=12, pady=4)
        left = ttk.Frame(body)
        left.pack(side="left", fill="y", padx=(0, 12))
        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)

        buttons = [
            ("1. ANALIZZA\n(guarda senza cancellare)", self.on_analyze),
            ("2. PULISCI SELEZIONATI", self.on_clean_selected),
            ("Programmi in avvio", self.open_startup),
            ("Potenzia il PC", self.open_boost),
            ("Aiuto: come si usa", self.open_help),
            ("Riavvia come amministratore", self.relaunch_admin),
            ("Esci", self.destroy),
        ]
        self.action_buttons = []
        for text, cmd in buttons:
            btn = ttk.Button(left, text=text, style="Big.TButton",
                             width=30, command=cmd)
            btn.pack(fill="x", pady=4)
            self.action_buttons.append(btn)

        ttk.Label(right, text="Scegli cosa pulire (tocca una riga per "
                              "mettere o togliere la spunta):",
                  font=("Segoe UI", 13, "bold")).pack(anchor="w")
        ttk.Label(right, style="Sub.TLabel",
                  text="Browser mai toccato. Le voci sicure sono gia' "
                       "spuntate; il Cestino no, lo scegli tu. "
                       "Dopo ANALIZZA accanto a ogni voce vedi i MB."
                  ).pack(anchor="w", pady=(0, 6))
        quick = ttk.Frame(right)
        quick.pack(fill="x", pady=(0, 6))
        for text, cmd in (("Seleziona tutto", lambda: self._set_all(True)),
                          ("Deseleziona tutto",
                           lambda: self._set_all(False)),
                          ("Solo consigliate (senza Cestino)",
                           self._set_recommended)):
            ttk.Button(quick, text=text, style="Big.TButton",
                       command=cmd).pack(side="left", padx=(0, 8))
        # Una casella per OGNI voce dell'analisi. Caselle classiche
        # tk (non ttk): grandi, tutta la riga cliccabile, spunta
        # ben visibile su fondo colorato.
        notes = {
            "temp_utente": "file temporanei dei programmi",
            "temp_windows": "file temporanei di Windows",
            "d3d": "cache DirectX, si ricrea da sola",
            "amd_dx": "cache shader Radeon, si ricrea da sola",
            "amd_gl": "cache OpenGL Radeon, si ricrea da sola",
            "wer": "vecchie segnalazioni di errore",
            "crash": "vecchi dump di programmi chiusi male",
            "icons": "la barra sparisce per qualche secondo",
            "recycle": "cancella quei file PER SEMPRE: conferma a parte",
        }
        items = [(cid, label) for cid, label, _ in TEMP_CATEGORIES]
        items += [("icons", "Cache icone e miniature"),
                  ("recycle", "Cestino")]
        self.check_vars = {}
        self.check_widgets = {}
        self.check_labels = {}
        for i, (cid, label) in enumerate(items):
            self.check_labels[cid] = f"{label} - {notes[cid]}"
            var = tk.IntVar(value=0 if cid == "recycle" else 1)
            self.check_vars[cid] = var
            bg = "#ffffff" if i % 2 == 0 else "#eaf1fb"
            chk = tk.Checkbutton(
                right, variable=var, onvalue=1, offvalue=0,
                text=self.check_labels[cid] + "   (premi ANALIZZA)",
                font=("Segoe UI", 12), anchor="w", justify="left",
                bg=bg, activebackground="#cfe3ff",
                selectcolor="#9ed69a", cursor="hand2",
                relief="solid", borderwidth=1,
                padx=10, pady=7, highlightthickness=1,
                command=self._update_selection_label)
            chk.pack(fill="x", pady=2)
            self.check_widgets[cid] = chk
        self.selection_label = ttk.Label(
            right, font=("Segoe UI", 12, "bold"))
        self.selection_label.pack(anchor="w", pady=(6, 0))
        self._update_selection_label()
        ttk.Label(right, text="Riepilogo:", font=("Segoe UI", 12, "bold")
                  ).pack(anchor="w", pady=(8, 2))
        self.output = tk.Text(right, height=11, wrap="word",
                              font=("Consolas", 10))
        self.output.pack(fill="both", expand=True)
        self.output.configure(state="disabled")
        self.status = ttk.Label(self, text="Pronto.", style="Sub.TLabel")
        self.status.pack(anchor="w", padx=16, pady=6)

    # ----- utilita' interfaccia -----
    def log(self, text=""):
        self.output.configure(state="normal")
        self.output.insert("end", text + "\n")
        self.output.see("end")
        self.output.configure(state="disabled")

    def set_busy(self, busy, status=""):
        self.busy = busy
        for btn in self.action_buttons:
            btn.configure(state="disabled" if busy else "normal")
        for chk in getattr(self, "check_widgets", {}).values():
            chk.configure(state="disabled" if busy else "normal")
        if status:
            self.status.configure(text=status)

    # ----- selezione voci -----
    def _selected_ids(self):
        return [cid for cid, var in self.check_vars.items()
                if var.get() == 1]

    def _update_selection_label(self):
        n = len(self._selected_ids())
        total = len(self.check_vars)
        if n == 0:
            text = "Nessuna voce selezionata: tocca una riga qui sopra."
        else:
            text = (f"Voci selezionate: {n} su {total}. "
                    "Poi premi 2. PULISCI SELEZIONATI.")
        self.selection_label.configure(text=text)

    def _set_all(self, value):
        for var in self.check_vars.values():
            var.set(1 if value else 0)
        self._update_selection_label()

    def _set_recommended(self):
        for cid, var in self.check_vars.items():
            var.set(0 if cid == "recycle" else 1)
        self._update_selection_label()

    def _refresh_check_sizes(self, sizes):
        for cid, chk in self.check_widgets.items():
            chk.configure(
                text=f"{self.check_labels[cid]}   ->   "
                     f"{fmt_mb(sizes.get(cid, 0))}")

    def run_async(self, work, done_status="Fatto."):
        if self.busy:
            return
        self.set_busy(True, "Sto lavorando, aspetta qualche secondo...")

        def runner():
            try:
                work()
            except Exception as exc:  # mai chiudersi all.utente
                self.after(0, self.log, f"Qualcosa non e' riuscito: {exc}")
            finally:
                self.after(0, self.set_busy, False, done_status)
        threading.Thread(target=runner, daemon=True).start()

    def measure_all(self):
        sizes = {cid: dir_size(path) for cid, _, path in TEMP_CATEGORIES}
        sizes["icons"] = icon_cache_size()
        sizes["recycle"] = recycle_size()
        sizes["temp_total"] = sum(sizes[c] for c, _, _ in TEMP_CATEGORIES)
        sizes["total"] = sizes["temp_total"] + sizes["icons"] + sizes["recycle"]
        self.sizes = sizes
        return sizes

    def show_sizes(self, sizes):
        lines = ["Cosa si puo' pulire:", "-" * 52]
        for cid, label, _ in TEMP_CATEGORIES:
            lines.append(f" {label:<34} {fmt_mb(sizes[cid]):>10}")
        lines.append(f" {'TOTALE temporanei e cache':<34} "
                     f"{fmt_mb(sizes['temp_total']):>10}")
        lines.append("-" * 52)
        lines.append(f" {'Cache icone e miniature':<34} "
                     f"{fmt_mb(sizes['icons']):>10}")
        lines.append(f" {'Cestino':<34} {fmt_mb(sizes['recycle']):>10}")
        lines.append("-" * 52)
        lines.append(f" {'TOTALE LIBERABILE':<34} "
                     f"{fmt_mb(sizes['total']):>10}")
        text = "\n".join(lines)
        self.after(0, self.log, text)
        self.after(0, self._refresh_check_sizes, sizes)

    # ----- azioni principali -----
    def on_analyze(self):
        def work():
            self.after(0, self.log, "\nANALISI - qui non viene cancellato niente.")
            self.show_sizes(self.measure_all())
            self.after(0, self.log,
                       "I MB sono scritti accanto a ogni riga qui "
                       "sopra. Tocca le righe per mettere o togliere "
                       "la spunta, poi premi PULISCI SELEZIONATI.")
        self.run_async(work, "Analisi completata: niente cancellato.")

    def on_clean_selected(self):
        selected = self._selected_ids()
        if not selected:
            messagebox.showinfo(
                "Pulizia PC",
                "Nessuna voce selezionata.\n\n"
                "Tocca una riga nella lista qui sopra per mettere "
                "la spunta, oppure premi 'Seleziona tutto' o "
                "'Solo consigliate'.")
            return
        labels = {cid: label for cid, label, _ in TEMP_CATEGORIES}
        labels["icons"] = "Cache icone e miniature"
        labels["recycle"] = "Cestino"
        chosen = "\n".join(f"  - {labels[cid]}" for cid in selected)
        if not messagebox.askyesno(
                "Conferma pulizia",
                "Prima chiudi i programmi aperti e salva il lavoro.\n\n"
                f"Pulisco queste {len(selected)} voci:\n{chosen}\n\n"
                "Documenti, foto, Download e browser non vengono "
                "toccati. Continuo?"):
            return
        if "recycle" in selected and not messagebox.askyesno(
                "Attenzione cestino",
                "Svuotare il cestino cancella quei file PER SEMPRE.\n"
                "Controlla di non averci dentro niente che ti serve.\n\n"
                "Svuoto il cestino?"):
            selected.remove("recycle")
            self.check_vars["recycle"].set(0)
            self._update_selection_label()
        if "icons" in selected and not messagebox.askyesno(
                "Cache icone",
                "La barra delle applicazioni sparira' per qualche "
                "secondo e le finestre delle cartelle si chiuderanno. "
                "Poi torna tutto da solo.\n\nContinuo?"):
            selected.remove("icons")
            self.check_vars["icons"].set(0)
            self._update_selection_label()
        if not selected:
            return
        self.run_async(lambda: self._clean(selected),
                       "Pulizia completata.")

    def _clean(self, selected):
        before = self.measure_all()
        self.show_sizes(before)
        freed = 0
        done = []
        skipped_total = 0
        for cid, label, path in TEMP_CATEGORIES:
            if cid not in selected:
                continue
            self.after(0, self.log, f"- Pulisco {label}...")
            got, skipped = clean_dir_contents(path)
            freed += got
            skipped_total += skipped
            done.append(label)
        if skipped_total:
            self.after(0, self.log,
                       f"  {skipped_total} elementi in uso saltati: "
                       "e' normale e sicuro.")
        if "recycle" in selected:
            self.after(0, self.log, "- Svuoto il cestino...")
            if empty_recycle_bin():
                freed += before["recycle"]
                done.append("cestino")
            else:
                self.after(0, self.log, "  Cestino non svuotato.")
        if "icons" in selected:
            self.after(0, self.log, "- Pulisco cache icone e miniature. "
                                    "La barra sparisce: aspetta.")
            freed += self._clean_icons()
            done.append("cache icone e miniature")
        after = self.measure_all()
        self.after(0, self._refresh_check_sizes, after)
        real_freed = max(0, sum(before[c] for c in selected)
                         - sum(after[c] for c in selected))
        shown = real_freed if real_freed else freed
        summary = (f"\nRIEPILOGO - Pulizia fatta: {', '.join(done)}.\n"
                   f"Spazio liberato: circa {fmt_mb(shown)}.\n"
                   "Non sono stati toccati documenti, foto, Download, "
                   "browser o password.")
        self.after(0, self.log, summary)
        write_log(f"Pulizia ({', '.join(done)}) - liberati circa "
                  f"{fmt_mb(shown)}")

    def _clean_icons(self):
        size_before = icon_cache_size()
        run_hidden(["taskkill", "/f", "/im", "explorer.exe"], timeout=30)
        threading.Event().wait(2)
        for f in icon_cache_files():
            try:
                f.unlink()
            except OSError:
                pass
        try:
            subprocess.Popen(["explorer.exe"])
        except OSError:
            pass
        threading.Event().wait(2)
        self.after(0, self.log,
                   "  Cache icone pulita: Windows la ricrea da solo, "
                   "le icone possono metterci un attimo a tornare.")
        return max(0, size_before - icon_cache_size())

    def relaunch_admin(self):
        if is_admin():
            messagebox.showinfo("Pulizia PC",
                                "Sei gia' amministratore: tutto a posto.")
            return
        if not messagebox.askyesno(
                "Amministratore",
                "Riavvio l'app come amministratore?\n"
                "Windows ti chiedera' conferma: clicca Si.\n\n"
                "Serve solo per pulire anche i file di sistema, "
                "l'ottimizzazione SSD e la cache Windows Update."):
            return
        try:
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable,
                f'"{Path(__file__).resolve()}"', None, 1)
            self.destroy()
        except Exception as exc:
            messagebox.showerror("Pulizia PC",
                                 f"Non sono riuscito a riavviarmi: {exc}")

    # ----- programmi in avvio -----
    def open_startup(self):
        win = tk.Toplevel(self)
        win.title("Programmi in avvio")
        win.geometry("900x560")
        ttk.Label(win, font=("Segoe UI", 11), wraplength=860, text=(
            "Questi programmi partono da soli quando accendi il PC: "
            "troppi = accensione lenta. Questa app NON disattiva niente "
            "da sola: guardi la lista e decidi tu. Disattivare non "
            "disinstalla: il programma lo apri tu quando serve.\n"
            "Di solito si possono disattivare: Spotify, Discord, Steam, "
            "Epic Games, Zoom, Skype, Teams personale, Adobe.\n"
            "Lascia attivi: sicurezza/antivirus, AMD Software e driver "
            "Radeon, Realtek audio, touchpad, Wi-Fi, Bluetooth e tutto "
            "cio' che non riconosci.")).pack(anchor="w", padx=12, pady=8)
        cols = ("nome", "origine", "consiglio")
        tree = ttk.Treeview(win, columns=cols, show="headings", height=14)
        for col, title, width in (("nome", "Programma", 300),
                                  ("origine", "Origine", 180),
                                  ("consiglio", "Consiglio", 300)):
            tree.heading(col, text=title)
            tree.column(col, width=width)
        tree.pack(fill="both", expand=True, padx=12)
        items = list_startup()
        for i, item in enumerate(items):
            tree.insert("", "end", iid=str(i),
                        values=(item["name"], item["source"], item["advice"]))
        if not items:
            tree.insert("", "end", values=("Nessun programma in avvio "
                                           "trovato", "", ""))

        def open_taskmgr():
            messagebox.showinfo(
                "Gestione attivita'",
                "Ora si apre Gestione attivita':\n"
                "1. Clicca 'App di avvio' a sinistra (se non la vedi, "
                "prima 'Piu' dettagli').\n"
                "2. Guarda 'Impatto di avvio': Alto rallenta di piu'.\n"
                "3. Tasto destro sul programma che non ti serve subito "
                "e scegli 'Disabilita'.\n"
                "Per riattivarlo: stesso percorso, 'Abilita'.")
            try:
                subprocess.Popen(["taskmgr.exe"])
            except OSError:
                pass

        def disable_selected():
            sel = tree.selection()
            if not sel or not items:
                messagebox.showinfo("Programmi in avvio",
                                    "Prima seleziona un programma "
                                    "dalla lista.")
                return
            item = items[int(sel[0])]
            if not messagebox.askyesno(
                    "Conferma",
                    f"Disattivo '{item['name']}' dall'avvio?\n"
                    f"Consiglio: {item['advice']}.\n"
                    "Il programma NON viene disinstallato e salvo "
                    "un backup per ripristinare."):
                return
            try:
                msg = disable_startup(item)
            except Exception as exc:
                messagebox.showerror("Programmi in avvio",
                                     f"Non riuscito: {exc}\nUsa Gestione "
                                     "attivita' (App di avvio).")
                return
            write_log(f"Avvio disattivato: {item['name']}")
            messagebox.showinfo("Programmi in avvio", msg)
            win.destroy()
            self.open_startup()

        bar = ttk.Frame(win)
        bar.pack(pady=10)
        ttk.Button(bar, text="Apri Gestione attivita' (con clic)",
                   style="Big.TButton", command=open_taskmgr).pack(
            side="left", padx=6)
        ttk.Button(bar, text="Disattiva selezionato (con backup)",
                   style="Big.TButton", command=disable_selected).pack(
            side="left", padx=6)
        ttk.Button(bar, text="Chiudi", style="Big.TButton",
                   command=win.destroy).pack(side="left", padx=6)

    # ----- potenzia il PC -----
    def open_boost(self):
        win = tk.Toplevel(self)
        win.title("Potenzia il PC")
        win.geometry("760x620")
        ttk.Label(win, font=("Segoe UI", 11), wraplength=720, text=(
            "Ogni funzione ti spiega cosa fa e chiede conferma prima. "
            "Niente modifiche rischiose: tutto si puo' annullare. "
            "Con 16 GB di RAM il tuo Ryzen 5 ha gia' una buona base: "
            "di solito rallentano disco pieno, troppi programmi in "
            "avvio e piano energetico risparmio.")).pack(
            anchor="w", padx=12, pady=8)
        out = tk.Text(win, height=10, wrap="word", font=("Consolas", 10))
        out.pack(fill="x", padx=12)

        def say(text):
            out.insert("end", text + "\n")
            out.see("end")

        def confirm(title, text):
            return messagebox.askyesno(title, text, parent=win)

        def need_admin():
            if is_admin():
                return False
            messagebox.showinfo(
                "Serve amministratore",
                "Per questa funzione serve l'amministratore: chiudi "
                "questa finestra e usa 'Riavvia come amministratore' "
                "nella finestra principale, poi rientra qui.", parent=win)
            return True

        def disk_info():
            try:
                usage = shutil.disk_usage("C:\\")
                pct = 100 * usage.free / usage.total
                say(f"Disco C: totale {usage.total / 1e9:.0f} GB, "
                    f"liberi {usage.free / 1e9:.1f} GB ({pct:.0f}%).")
                say("ATTENZIONE: sotto il 15% libero il PC puo' "
                    "rallentare." if pct < 15 else "Spazio libero OK.")
            except OSError as exc:
                say(f"Disco C: non leggibile ({exc}).")
            code, text = run_hidden(
                ["powershell", "-NoProfile", "-Command",
                 "Get-PhysicalDisk | Select-Object FriendlyName,MediaType,"
                 "@{N='GB';E={[math]::Round($_.Size/1GB,0)}} | "
                 "Format-Table -AutoSize | Out-String -Width 200"])
            say(text.strip() or "Tipo disco non leggibile.")
            say("Se MediaType dice SSD, la funzione TRIM ti serve.")

        def trim():
            if need_admin():
                return
            if not confirm("Ottimizza SSD",
                           "Il TRIM aiuta l'SSD a restare veloce e non "
                           "cancella i tuoi file. Windows lo fa gia' da "
                           "solo ogni tanto.\n\nAvvio l'ottimizzazione "
                           "del disco C:? Puo' richiedere un minuto."):
                return
            say("Ottimizzazione SSD in corso, aspetta...")
            win.update_idletasks()
            code, text = run_hidden(
                ["powershell", "-NoProfile", "-Command",
                 "Optimize-Volume -DriveLetter C -ReTrim -Verbose"],
                timeout=300)
            say(text.strip()[-800:] or "Fatto.")
            write_log("Ottimizzazione SSD TRIM disco C")

        def wu_cache():
            size = dir_size(WU_DIR)
            say(f"Cache Windows Update: circa {fmt_mb(size)}.")
            if need_admin():
                return
            if not confirm("Cache Windows Update",
                           "Sono file di aggiornamenti gia' installati: "
                           "cancellarli libera spazio e non toglie gli "
                           "aggiornamenti fatti.\nNON farlo mentre "
                           "Windows Update sta installando.\n\n"
                           f"Pulisco circa {fmt_mb(size)}?"):
                return
            say("Fermo un attimo i servizi di aggiornamento...")
            win.update_idletasks()
            run_hidden(["net", "stop", "wuauserv"], timeout=60)
            run_hidden(["net", "stop", "bits"], timeout=60)
            freed, skipped = clean_dir_contents(WU_DIR)
            run_hidden(["net", "start", "bits"], timeout=60)
            run_hidden(["net", "start", "wuauserv"], timeout=60)
            say(f"Fatto: liberati circa {fmt_mb(freed)}.")
            write_log(f"Cache Windows Update - liberati circa {fmt_mb(freed)}")

        def power_plan(guid, label, warn):
            if not confirm("Piano energetico", warn):
                return
            code, text = run_hidden(["powercfg", "-setactive", guid])
            if code != 0:
                if confirm("Piano energetico",
                           "Questo portatile non offre quel piano "
                           "separato. Apro Impostazioni > Sistema > "
                           "Alimentazione e batteria, dove puoi scegliere "
                           "'Prestazioni ottimali'?"):
                    run_hidden(["cmd", "/c", "start", "ms-settings:powersleep"])
                return
            code, text = run_hidden(["powercfg", "/getactivescheme"])
            say(f"Piano attivo: {text.strip()}")
            write_log(f"Piano energetico: {label}")

        def effects(light):
            label = "leggeri" if light else "normali"
            if not confirm("Effetti visivi",
                           "Trasparenze e animazioni usano un po' di "
                           "Radeon integrata: spegnerle rende finestre e "
                           "menu piu' scattanti, aspetto piu' semplice. "
                           "Niente viene cancellato e puoi ripristinare "
                           "da qui.\n\n" +
                           ("Attivo gli effetti leggeri?" if light
                            else "Ripristino trasparenze e animazioni?")):
                return
            import winreg
            BACKUP_DIR.mkdir(parents=True, exist_ok=True)
            run_hidden(["reg", "export",
                        r"HKCU\Software\Microsoft\Windows\CurrentVersion"
                        r"\Themes\Personalize",
                        str(BACKUP_DIR / "backup-effetti-personalize.reg"),
                        "/y"])
            val = 0 if light else 1
            settings = [
                (r"Software\Microsoft\Windows\CurrentVersion\Themes"
                 r"\Personalize", "EnableTransparency",
                 winreg.REG_DWORD, val),
                (r"Control Panel\Desktop", "MinAnimate",
                 winreg.REG_SZ, str(val)),
                (r"Software\Microsoft\Windows\CurrentVersion\Explorer"
                 r"\Advanced", "TaskbarAnimations", winreg.REG_DWORD, val),
            ]
            for path, name, kind, data in settings:
                key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, path)
                winreg.SetValueEx(key, name, 0, kind, data)
                winreg.CloseKey(key)
            say(f"Effetti visivi {label} impostati. Alcuni cambiamenti "
                "si vedono dopo aver riaperto la sessione o riavviato.")
            write_log(f"Effetti visivi {label}")

        def dns():
            if not confirm("Cache DNS",
                           "Il DNS e' la rubrica degli indirizzi dei "
                           "siti: se qualche sito si apre lento o male, "
                           "svuotarla puo' aiutare. Non tocca cronologia "
                           "o password.\n\nSvuoto la cache DNS?"):
                return
            code, text = run_hidden(["ipconfig", "/flushdns"])
            say(text.strip() or "Cache DNS svuotata.")
            write_log("Cache DNS svuotata")

        def storage():
            if confirm("Archiviazione",
                       "Apro Archiviazione di Windows? Li' vedi cosa "
                       "occupa spazio e i file grandi. Questa app non "
                       "cancella niente li'."):
                run_hidden(["cmd", "/c", "start", "ms-settings:storagesense"])

        actions = [
            ("Spazio libero e tipo di disco SSD/HDD", disk_info),
            ("Ottimizza SSD con TRIM (se hai un SSD)", trim),
            ("Pulisci cache Windows Update gia' installata", wu_cache),
            ("Piano energetico: Prestazioni elevate",
             lambda: power_plan(GUID_PRESTAZIONI, "Prestazioni elevate",
                                "Il Ryzen spinge di piu': utile collegato "
                                "alla corrente e nei giochi, ma consuma "
                                "piu' batteria e scalda di piu'.\n\n"
                                "Confermi Prestazioni elevate?")),
            ("Piano energetico: Bilanciato (consigliato)",
             lambda: power_plan(GUID_BILANCIATO, "Bilanciato",
                                "Buona velocita' e batteria che dura di "
                                "piu': consigliato sul portatile.\n\n"
                                "Confermi piano Bilanciato?")),
            ("Effetti visivi leggeri (meno trasparenze)",
             lambda: effects(True)),
            ("Ripristina effetti visivi normali", lambda: effects(False)),
            ("Svuota cache DNS (siti lenti o che non si aprono)", dns),
            ("Apri Archiviazione di Windows (file grandi)", storage),
            ("Programmi in avvio", lambda: (win.destroy(),
                                            self.open_startup())),
            ("Chiudi", win.destroy),
        ]
        for text, cmd in actions:
            ttk.Button(win, text=text, style="Big.TButton",
                       command=cmd).pack(fill="x", padx=12, pady=3)

    # ----- aiuto -----
    def open_help(self):
        messagebox.showinfo(
            "Aiuto - come si usa",
            "COME AVVIARLA SUL PORTATILE:\n"
            "1. Scarica pulizia-pc-portatile.py e mettilo sul Desktop.\n"
            "2. Doppio clic sul file: si apre questa finestra.\n"
            "   Se si apre come testo, fai tasto destro sul file > "
            "Apri con > Python.\n"
            "3. Per pulire anche i file di sistema usa il pulsante "
            "'Riavvia come amministratore' e clicca Si alla richiesta "
            "di Windows. Non e' obbligatorio.\n\n"
            "CONSIGLIO D'USO:\n"
            "- Prima ANALIZZA per vedere quanto spazio si libera, "
            "senza cancellare niente.\n"
            "- Ogni voce dell'analisi ha la sua riga con i MB: "
            "tocca la riga per mettere o togliere la spunta. "
            "Con 'Seleziona tutto', 'Deseleziona tutto' e 'Solo "
            "consigliate' fai prima. Poi PULISCI SELEZIONATI e "
            "rispondi alle conferme.\n"
            "- Una volta al mese basta. Chiudi i programmi e salva "
            "il lavoro prima.\n\n"
            "SICUREZZA:\n"
            "- Non tocca documenti, foto, video, Download personali, "
            "browser o password.\n"
            "- Cestino e programmi in avvio: solo con la tua conferma, "
            "mai da sola.\n"
            "- Se la barra sparisce durante la cache icone, aspetta "
            "qualche secondo: torna da sola.\n"
            "- Ogni pulizia viene scritta in PuliziaPC-riepilogo.txt "
            "accanto a questa app.")


def main():
    if not IS_WINDOWS:
        print("Questa app e' fatta per il portatile Windows 11.")
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
