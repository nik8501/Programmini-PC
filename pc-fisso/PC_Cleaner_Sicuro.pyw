"""
PC Cleaner Sicuro - pulizia prudente per Windows 11
- Nessuna elevazione automatica: parte come utente normale.
- Prima analisi (non cancella niente), poi cancellazione solo delle
  voci selezionate, dopo conferma con elenco esatto.
- Niente Prefetch, niente "pulizia completa" con un clic.
- Documenti, foto, download personali, browser e password: mai toccati.
Richiede solo Python 3 con tkinter (libreria standard).
"""

import ctypes
import glob
import os
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, scrolledtext

BG = "#0f1117"
PANEL = "#1a1d27"
CARD = "#222636"
ACCENT = "#4f8ef7"
SUCCESS = "#3ecf8e"
WARNING = "#f0a500"
DANGER = "#f05252"
TEXT = "#e8eaf0"
DIM = "#9aa0b5"
BORDER = "#2e3250"

AGE_LIMIT_SECONDS = 48 * 3600  # temporanei e rapporti: solo oltre 48 ore
APP_VERSION = "1.0.1"

# Icona finestra/barra applicazioni incorporata (PNG 96x96, nessuna dipendenza).
APP_ICON_PNG_B64 = (
    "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"
)


def apply_app_icon(window):
    """Imposta l'icona incorporata; in caso di errore resta quella predefinita."""
    try:
        window._app_icon = tk.PhotoImage(data=APP_ICON_PNG_B64)
        window.iconphoto(True, window._app_icon)
    except Exception:
        pass



def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def size_str(n):
    n = float(n or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024.0
    return f"{n:.1f} GB"


def env_path(name, fallback=""):
    value = os.environ.get(name) or fallback
    return value


def resolved(p):
    try:
        return str(Path(p).resolve())
    except Exception:
        return os.path.abspath(str(p))


# ---------------------------------------------------------------------------
# Categorie: solo percorsi in lista bianca, costruiti da variabili di sistema
# ---------------------------------------------------------------------------
def build_categories():
    local = env_path("LOCALAPPDATA")
    program_data = env_path("PROGRAMDATA", r"C:\ProgramData")
    windir = env_path("SystemRoot", r"C:\Windows")
    user_temp = tempfile.gettempdir()
    win_temp = os.path.join(windir, "Temp")

    cats = []

    def add(key, label, desc, paths, admin=False, recommended=False,
            age_filter=False, kind="folders"):
        # Deduplica percorsi uguali (es. TEMP utente = Windows\Temp)
        seen, uniq = set(), []
        for p in paths:
            if not p:
                continue
            r = resolved(p).lower()
            if r in seen:
                continue
            seen.add(r)
            uniq.append(p)
        cats.append({
            "key": key, "label": label, "desc": desc, "paths": uniq,
            "admin": admin, "recommended": recommended,
            "age_filter": age_filter, "kind": kind,
            "size": None, "files": None, "var": None, "size_label": None,
        })

    add("user_temp", "File temporanei utente (più vecchi di 48 ore)",
        "Cartella temporanea del tuo account. I file recenti o in uso "
        "vengono saltati.", [user_temp], recommended=True, age_filter=True)
    add("win_temp", "File temporanei di Windows (più vecchi di 48 ore)",
        "Richiede amministratore. I file recenti o in uso vengono saltati.",
        [win_temp], admin=True, recommended=True, age_filter=True)
    add("wer", "Rapporti errori e crash dump (più vecchi di 48 ore)",
        "Rapporti di errore di Windows e dump dei programmi chiusi in modo "
        "anomalo. Se un programma ti dà problemi, questi rapporti possono "
        "servire a capire perché: in quel caso non cancellarli.",
        [os.path.join(local, "Microsoft", "Windows", "WER"),
         os.path.join(local, "CrashDumps")],
        recommended=True, age_filter=True)
    add("d3d", "Cache DirectX (D3DSCache)",
        "Cache grafica di Windows: si ricrea da sola. Cancellarla può "
        "causare qualche scatto la prima volta che riapri un gioco.",
        [os.path.join(local, "D3DSCache")])
    add("nvidia", "Cache shader NVIDIA",
        "NON consigliata di routine: dopo la pulizia i giochi possono "
        "scattare finché la cache non si ricompila. Usala solo dopo un "
        "cambio di driver o se un gioco dà problemi grafici.",
        [os.path.join(local, "NVIDIA", "DXCache"),
         os.path.join(local, "NVIDIA", "GLCache"),
         os.path.join(program_data, "NVIDIA Corporation", "NV_Cache")])
    add("icons", "Cache icone e miniature",
        "Utile se le icone sono sbagliate o bianche. Per pulirla, Explorer "
        "(desktop e barra delle applicazioni) viene chiuso e riavviato: "
        "sparisce per qualche secondo, è normale.",
        [], kind="icons")
    add("recycle", "Cestino",
        "Svuotamento DEFINITIVO e irreversibile: i file nel Cestino non "
        "si potranno più recuperare.",
        [], kind="recycle")
    return cats


def icon_cache_files():
    local = env_path("LOCALAPPDATA")
    if not local:
        return []
    patterns = [
        os.path.join(local, "IconCache.db"),
        os.path.join(local, "Microsoft", "Windows", "Explorer", "iconcache_*.db"),
        os.path.join(local, "Microsoft", "Windows", "Explorer", "thumbcache_*.db"),
    ]
    files = []
    for pat in patterns:
        files.extend(glob.glob(pat))
    return files


class _SHQUERYRBINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32),
                ("i64Size", ctypes.c_int64),
                ("i64NumItems", ctypes.c_int64)]


def recycle_bin_info():
    """Restituisce (byte, numero elementi) reali del Cestino, o (None, None)."""
    try:
        info = _SHQUERYRBINFO()
        info.cbSize = ctypes.sizeof(info)
        ret = ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info))
        if ret == 0:
            return int(info.i64Size), int(info.i64NumItems)
    except Exception:
        pass
    return None, None


def scan_folder(path, age_filter):
    """Conta file e byte cancellabili in una cartella, senza seguire
    symlink/junction e senza cancellare niente."""
    total_size = 0
    total_files = 0
    now = time.time()
    if not os.path.isdir(path) or os.path.islink(path):
        return 0, 0
    for root, dirs, files in os.walk(path, topdown=True, followlinks=False):
        # Non scendere in symlink/junction
        dirs[:] = [d for d in dirs
                   if not os.path.islink(os.path.join(root, d))]
        for name in files:
            fp = os.path.join(root, name)
            try:
                if os.path.islink(fp):
                    continue
                st = os.stat(fp)
                if age_filter and (now - st.st_mtime) < AGE_LIMIT_SECONDS:
                    continue
                total_size += st.st_size
                total_files += 1
            except OSError:
                continue
    return total_size, total_files


def clean_folder(path, age_filter):
    """Cancella i file (eventualmente solo quelli vecchi) in una cartella
    della lista bianca. Restituisce (file cancellati, byte liberati reali,
    elementi saltati). Non segue symlink/junction."""
    removed = freed = skipped = 0
    now = time.time()
    if not os.path.isdir(path) or os.path.islink(path):
        return 0, 0, 0
    for root, dirs, files in os.walk(path, topdown=False, followlinks=False):
        for name in files:
            fp = os.path.join(root, name)
            try:
                if os.path.islink(fp):
                    skipped += 1
                    continue
                st = os.stat(fp)
                if age_filter and (now - st.st_mtime) < AGE_LIMIT_SECONDS:
                    skipped += 1
                    continue
                os.remove(fp)
                removed += 1
                freed += st.st_size  # contato solo dopo cancellazione riuscita
            except OSError:
                skipped += 1  # in uso o senza permessi: si salta
        # Rimuove le sottocartelle rimaste vuote (mai la cartella radice)
        for d in dirs:
            dp = os.path.join(root, d)
            try:
                if os.path.islink(dp):
                    continue
                os.rmdir(dp)  # riesce solo se vuota
            except OSError:
                pass
    return removed, freed, skipped


class CleanerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"PC Cleaner Sicuro v{APP_VERSION}")
        self.geometry("980x760")
        self.minsize(820, 600)
        self.configure(bg=BG)
        apply_app_icon(self)
        self.categories = build_categories()
        self.busy = False
        self.buttons = []
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        admin_txt = "amministratore" if is_admin() else "utente normale"
        self.log(f"Avviato come {admin_txt}. Nessuna cancellazione automatica.")
        self.log("Premi «1. Analizza» per vedere cosa si può liberare: "
                 "l'analisi non cancella niente.")
        self.log("Non vengono mai toccati: documenti, foto, download "
                 "personali, browser, password.")

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=16, pady=(12, 4))
        tk.Label(hdr, text="🧹 PC Cleaner Sicuro", font=("Segoe UI", 16, "bold"),
                 bg=BG, fg=TEXT).pack(side="left")
        state = "● Amministratore" if is_admin() else "● Utente normale"
        tk.Label(hdr, text=state, font=("Segoe UI", 9), bg=BG,
                 fg=SUCCESS if is_admin() else DIM).pack(side="left", padx=10)
        if not is_admin():
            b = tk.Button(hdr, text="Riavvia come amministratore",
                          font=("Segoe UI", 9), bg=CARD, fg=TEXT, relief="flat",
                          cursor="hand2", command=self._restart_admin)
            b.pack(side="right")
            self.buttons.append(b)

        tk.Label(self,
                 text="Serve l'amministratore solo per i temporanei di "
                      "Windows. Per il resto basta l'utente normale.",
                 font=("Segoe UI", 8), bg=BG, fg=DIM).pack(anchor="w", padx=16)

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=10)

        left_outer = tk.Frame(body, bg=PANEL, highlightthickness=1,
                              highlightbackground=BORDER)
        left_outer.pack(side="left", fill="both", expand=True, padx=(0, 12))
        canvas = tk.Canvas(left_outer, bg=PANEL, highlightthickness=0)
        scrollbar = tk.Scrollbar(left_outer, orient="vertical",
                                 command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        left = tk.Frame(canvas, bg=PANEL)
        win = canvas.create_window((0, 0), window=left, anchor="nw")
        left.bind("<Configure>",
                  lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfigure(win, width=e.width))
        canvas.bind_all("<MouseWheel>",
                        lambda e: canvas.yview_scroll(
                            int(-e.delta / 120), "units"))
        tk.Label(left, text="VOCI SELEZIONABILI (una per una)",
                 font=("Segoe UI", 8, "bold"), bg=PANEL, fg=DIM).pack(
                     anchor="w", padx=12, pady=(10, 4))

        for cat in self.categories:
            row = tk.Frame(left, bg=CARD)
            row.pack(fill="x", padx=10, pady=3)
            cat["var"] = tk.BooleanVar(value=bool(cat["recommended"]
                                                  and cat["kind"] == "folders"))
            cb = tk.Checkbutton(
                row, text=cat["label"], variable=cat["var"],
                font=("Segoe UI", 10), bg=CARD, fg=TEXT,
                activebackground=CARD, activeforeground=TEXT,
                selectcolor=BG, anchor="w", wraplength=430, justify="left",
                command=self._update_count)
            cb.pack(side="left", fill="x", expand=True, padx=6, pady=4)
            cat["size_label"] = tk.Label(row, text="—", font=("Segoe UI", 9, "bold"),
                                         bg=CARD, fg=ACCENT, width=11)
            cat["size_label"].pack(side="right", padx=8)
            tk.Label(left, text=cat["desc"], font=("Segoe UI", 8), bg=PANEL,
                     fg=DIM, wraplength=500, justify="left").pack(
                         anchor="w", padx=16, pady=(0, 4))

        sel = tk.Frame(left, bg=PANEL)
        sel.pack(fill="x", padx=10, pady=8)
        for text, cmd in (("Seleziona consigliate", self._select_recommended),
                          ("Deseleziona tutto", self._select_none)):
            b = tk.Button(sel, text=text, font=("Segoe UI", 9), bg=CARD,
                          fg=TEXT, relief="flat", cursor="hand2", command=cmd)
            b.pack(side="left", padx=(0, 6), ipady=4, ipadx=8)
            self.buttons.append(b)
        self.count_label = tk.Label(sel, text="", font=("Segoe UI", 9),
                                    bg=PANEL, fg=DIM)
        self.count_label.pack(side="left", padx=6)

        actions = tk.Frame(left, bg=PANEL)
        actions.pack(fill="x", padx=10, pady=(0, 10))
        b1 = tk.Button(actions, text="1. Analizza (non cancella niente)",
                       font=("Segoe UI", 10, "bold"), bg=ACCENT, fg="white",
                       relief="flat", cursor="hand2", command=self._analyze)
        b1.pack(fill="x", ipady=8, pady=3)
        b2 = tk.Button(actions, text="2. Cancella solo le voci selezionate",
                       font=("Segoe UI", 10, "bold"), bg=DANGER, fg="white",
                       relief="flat", cursor="hand2", command=self._clean)
        b2.pack(fill="x", ipady=8, pady=3)
        self.buttons.extend([b1, b2])

        extra = tk.Frame(left, bg=PANEL)
        extra.pack(fill="x", padx=10, pady=(0, 12))
        for text, cmd in (("Svuota cache DNS", self._flush_dns),
                          ("Apri Impostazioni > Archiviazione",
                           self._open_storage)):
            b = tk.Button(extra, text=text, font=("Segoe UI", 9), bg=CARD,
                          fg=TEXT, relief="flat", cursor="hand2", command=cmd)
            b.pack(side="left", padx=(0, 6), ipady=5, ipadx=8)
            self.buttons.append(b)

        right = tk.Frame(body, bg=PANEL, highlightthickness=1,
                         highlightbackground=BORDER)
        right.pack(side="left", fill="both", expand=True)
        tk.Label(right, text="📋 Registro", font=("Segoe UI", 9, "bold"),
                 bg=CARD, fg=TEXT).pack(fill="x", padx=0, ipady=6)
        self.log_box = scrolledtext.ScrolledText(
            right, font=("Consolas", 9), bg=PANEL, fg=TEXT, relief="flat",
            bd=0, wrap=tk.WORD, state="disabled", padx=10, pady=8)
        self.log_box.pack(fill="both", expand=True)

        self.status = tk.StringVar(value="Pronto.")
        tk.Label(self, textvariable=self.status, font=("Segoe UI", 9),
                 bg=BG, fg=DIM).pack(anchor="w", padx=16, pady=(0, 8))
        self._update_count()

    def _update_count(self):
        sel = [c for c in self.categories if c["var"].get()]
        known = sum(c["size"] or 0 for c in sel if c["size"] is not None)
        txt = f"Selezionate: {len(sel)}"
        if any(c["size"] is not None for c in sel):
            txt += f" · circa {size_str(known)}"
        self.count_label.configure(text=txt)

    def _select_recommended(self):
        for c in self.categories:
            c["var"].set(bool(c["recommended"]))
        self._update_count()

    def _select_none(self):
        for c in self.categories:
            c["var"].set(False)
        self._update_count()

    # -------------------------------------------------------------- helpers
    def log(self, msg):
        def write():
            self.log_box.configure(state="normal")
            self.log_box.insert(tk.END, msg + "\n")
            self.log_box.see(tk.END)
            self.log_box.configure(state="disabled")
        self.after(0, write)

    def set_busy(self, busy, status=""):
        self.busy = busy
        state = "disabled" if busy else "normal"
        for b in self.buttons:
            try:
                b.configure(state=state)
            except tk.TclError:
                pass
        if status:
            self.status.set(status)

    def _on_close(self):
        if self.busy:
            if not messagebox.askyesno(
                    "Operazione in corso",
                    "Un'operazione è ancora in corso.\n"
                    "Chiudere comunque la finestra? La cancellazione già "
                    "fatta non si può annullare."):
                return
        self.destroy()

    def _restart_admin(self):
        if self.busy:
            return
        if not messagebox.askyesno(
                "Riavvia come amministratore",
                "Il programma verrà chiuso e riaperto con i permessi di "
                "amministratore (Windows ti chiederà conferma).\n"
                "Serve solo per i file temporanei di Windows.\n\nProcedere?"):
            return
        script = os.path.abspath(sys.argv[0])
        ret = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, f'"{script}"', None, 1)
        if ret > 32:
            self.destroy()
        else:
            messagebox.showwarning(
                "Non riavviato",
                "Windows non ha concesso i permessi di amministratore. "
                "Puoi continuare come utente normale per le altre voci.")

    def _open_storage(self):
        try:
            os.startfile("ms-settings:storagesense")
        except OSError as e:
            messagebox.showerror("Errore", f"Impossibile aprire le Impostazioni: {e}")

    def _flush_dns(self):
        if self.busy:
            return
        if not messagebox.askyesno(
                "Svuota cache DNS",
                "Svuota la memoria degli indirizzi dei siti visitati.\n"
                "È innocuo: Windows la ricrea da solo. Utile se un sito "
                "non si apre più.\n\nProcedere?"):
            return
        self.set_busy(True, "Svuotamento cache DNS…")

        def worker():
            try:
                r = subprocess.run(["ipconfig", "/flushdns"],
                                   capture_output=True, text=True, timeout=20,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
                if r.returncode == 0:
                    self.log("✓ Cache DNS svuotata.")
                else:
                    self.log(f"⚠ Cache DNS non svuotata (codice {r.returncode}).")
            except Exception as e:
                self.log(f"✗ Errore cache DNS: {e}")
            finally:
                self.after(0, lambda: self.set_busy(False, "Pronto."))

        threading.Thread(target=worker, daemon=True).start()

    # -------------------------------------------------------------- analisi
    def _analyze(self):
        if self.busy:
            return
        self.set_busy(True, "Analisi in corso (non cancella niente)…")
        self.log("— Analisi avviata: nessuna cancellazione —")

        def worker():
            for cat in self.categories:
                try:
                    if cat["kind"] == "recycle":
                        size, items = recycle_bin_info()
                        cat["size"], cat["files"] = size, items
                    elif cat["kind"] == "icons":
                        files = icon_cache_files()
                        cat["size"] = sum(os.path.getsize(f) for f in files
                                          if os.path.exists(f))
                        cat["files"] = len(files)
                    else:
                        size = files = 0
                        for p in cat["paths"]:
                            s, n = scan_folder(p, cat["age_filter"])
                            size += s
                            files += n
                        cat["size"], cat["files"] = size, files
                except Exception:
                    cat["size"], cat["files"] = None, None

                def show(c=cat):
                    if c["size"] is None:
                        c["size_label"].configure(text="n/d")
                    else:
                        c["size_label"].configure(text=size_str(c["size"]))
                    self._update_count()
                self.after(0, show)
            self.log("Analisi finita. Controlla le voci selezionate, poi "
                     "premi il pulsante 2 se vuoi cancellare.")
            self.after(0, lambda: self.set_busy(False, "Analisi completata."))

        threading.Thread(target=worker, daemon=True).start()

    # ---------------------------------------------------------- cancellazione
    def _clean(self):
        if self.busy:
            return
        selected = [c for c in self.categories if c["var"].get()]
        if not selected:
            messagebox.showinfo("Niente selezionato",
                                "Seleziona almeno una voce da cancellare.")
            return
        admin_needed = [c for c in selected if c["admin"]]
        if admin_needed and not is_admin():
            names = "\n".join(f"• {c['label']}" for c in admin_needed)
            messagebox.showwarning(
                "Servono i permessi di amministratore",
                "Queste voci selezionate richiedono l'amministratore e "
                f"NON verranno toccate:\n\n{names}\n\n"
                "Deselezionale, oppure usa «Riavvia come amministratore» "
                "in alto. Niente è stato cancellato.")
            return

        lines = []
        for c in selected:
            size_txt = size_str(c["size"]) if c["size"] is not None else "dimensione non analizzata"
            lines.append(f"• {c['label']} — {size_txt}")
        if not messagebox.askyesno(
                "Conferma cancellazione",
                "Verranno cancellate SOLO queste voci:\n\n"
                + "\n".join(lines)
                + "\n\nI file in uso o troppo recenti vengono saltati.\n"
                  "Procedere?"):
            self.log("Cancellazione annullata da te: niente cancellato.")
            return

        recycle = [c for c in selected if c["kind"] == "recycle"]
        if recycle:
            size, items = recycle_bin_info()
            detail = ""
            if size is not None:
                detail = f"\nContiene {items} elementi, {size_str(size)}."
            if not messagebox.askyesno(
                    "⚠ Cestino: conferma definitiva",
                    "Stai per svuotare il Cestino in modo DEFINITIVO."
                    + detail
                    + "\nI file eliminati NON si potranno recuperare.\n\n"
                      "Sei sicuro?"):
                selected = [c for c in selected if c["kind"] != "recycle"]
                self.log("Cestino escluso dalla cancellazione su tua scelta.")
                if not selected:
                    return

        self.set_busy(True, "Cancellazione in corso…")
        self.log("— Cancellazione avviata sulle voci confermate —")

        def worker():
            total_freed = 0
            summary = []
            for cat in selected:
                try:
                    if cat["kind"] == "recycle":
                        ret = ctypes.windll.shell32.SHEmptyRecycleBinW(
                            None, None, 0x0007)  # senza ulteriori richieste
                        if ret == 0:
                            summary.append("Cestino: svuotato.")
                        else:
                            summary.append("Cestino: già vuoto o non svuotato "
                                           f"(risposta Windows {ret}).")
                    elif cat["kind"] == "icons":
                        freed, removed, skipped = self._clean_icons()
                        total_freed += freed
                        summary.append(f"{cat['label']}: {removed} file, "
                                       f"{size_str(freed)} liberati, "
                                       f"{skipped} saltati.")
                    else:
                        removed = freed = skipped = 0
                        for p in cat["paths"]:
                            r, f, s = clean_folder(p, cat["age_filter"])
                            removed += r
                            freed += f
                            skipped += s
                        total_freed += freed
                        summary.append(f"{cat['label']}: {removed} file, "
                                       f"{size_str(freed)} liberati, "
                                       f"{skipped} saltati (in uso/recenti).")
                except Exception as e:
                    summary.append(f"{cat['label']}: errore — {e}")
            self.log("Riepilogo:")
            for line in summary:
                self.log("  " + line)
            self.log(f"Totale liberato (escluso Cestino): {size_str(total_freed)}.")
            self.log("Consiglio: premi di nuovo «1. Analizza» per vedere "
                     "i valori aggiornati.")
            self.after(0, lambda: self.set_busy(False, "Cancellazione completata."))

        threading.Thread(target=worker, daemon=True).start()

    def _clean_icons(self):
        """Chiude Explorer, cancella la cache icone/miniature e riavvia
        Explorer in ogni caso (try/finally)."""
        files = icon_cache_files()
        removed = freed = skipped = 0
        explorer_closed = False
        try:
            subprocess.run(["taskkill", "/F", "/IM", "explorer.exe"],
                           capture_output=True, timeout=20,
                           creationflags=subprocess.CREATE_NO_WINDOW)
            explorer_closed = True
            time.sleep(1)
            for fp in files:
                try:
                    size = os.path.getsize(fp)
                    os.remove(fp)
                    removed += 1
                    freed += size
                except OSError:
                    skipped += 1
        finally:
            if explorer_closed:
                try:
                    subprocess.Popen(["explorer.exe"])
                except OSError:
                    self.log("⚠ Explorer non si è riavviato da solo: premi "
                             "Ctrl+Maiusc+Esc, poi File > Esegui nuova "
                             "attività e scrivi explorer.exe")
        return freed, removed, skipped


if __name__ == "__main__":
    app = CleanerApp()
    app.mainloop()
