"""
PC Cleaner Sicuro - Portatile - pulizia prudente per Windows 11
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
    add("amd", "Cache shader AMD Radeon",
        "NON consigliata di routine: dopo la pulizia i giochi possono "
        "scattare finché la cache non si ricompila. Usala solo dopo un "
        "cambio di driver o se un gioco dà problemi grafici.",
        [os.path.join(local, "AMD", "DxCache"),
         os.path.join(local, "AMD", "GLCache"),
         os.path.join(local, "AMD", "VkCache"),
         os.path.join(local, "AMD", "DxcCache")])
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
        self.title("PC Cleaner Sicuro - Portatile")
        self.geometry("980x760")
        self.minsize(820, 600)
        self.configure(bg=BG)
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
        tk.Label(hdr, text="🧹 PC Cleaner Sicuro - Portatile", font=("Segoe UI", 16, "bold"),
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
