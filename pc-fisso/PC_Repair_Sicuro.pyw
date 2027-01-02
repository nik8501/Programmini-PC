"""
PC Repair Sicuro - riparazione prudente per Windows 11
- Nessuna elevazione automatica: parte come utente normale.
- Ogni operazione spiega in parole semplici quando serve e chiede
  conferma prima di partire.
- Punto di ripristino proposto prima delle operazioni delicate.
- Niente regsvr32, niente reset rete nascosto nel reset di Windows
  Update, niente cancellazione dei backup precedenti.
- La pulizia dei file temporanei sta in PC_Cleaner_Sicuro.pyw.
Richiede solo Python 3 con tkinter (libreria standard).
"""

import codecs
import ctypes
import glob
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, scrolledtext

BG = "#1e1e2e"
PANEL = "#2a2a3d"
BTN = "#3a3a5c"
ACCENT = "#89b4fa"
SUCCESS = "#a6e3a1"
WARNING = "#f9e2af"
DANGER = "#f38ba8"
TEXT = "#cdd6f4"
DIM = "#9399b2"
LOG_BG = "#11111b"
APP_VERSION = "1.0.1"

# Icona finestra/barra applicazioni incorporata (PNG 96x96, nessuna dipendenza).
APP_ICON_PNG_B64 = (
    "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"
    "tgAAAABJRU5ErkJggg=="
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


class RepairApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"PC Repair Sicuro v{APP_VERSION}")
        self.geometry("1020x760")
        self.minsize(840, 580)
        self.configure(bg=BG)
        apply_app_icon(self)
        self.busy = False
        self.buttons = []
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        state = "amministratore" if is_admin() else "utente normale"
        self.log(f"Avviato come {state}. Nessuna operazione parte da sola.")
        self.log("Se Windows ha un problema, l'ordine consigliato è: "
                 "prima DISM, poi SFC (c'è il pulsante unico qui sotto).")

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=16, pady=(12, 2))
        tk.Label(hdr, text="🛠 PC Repair Sicuro", font=("Segoe UI", 16, "bold"),
                 bg=BG, fg=TEXT).pack(side="left")
        state = "● Amministratore" if is_admin() else "● Utente normale"
        tk.Label(hdr, text=state, font=("Segoe UI", 9), bg=BG,
                 fg=SUCCESS if is_admin() else DIM).pack(side="left", padx=10)
        if not is_admin():
            b = tk.Button(hdr, text="Riavvia come amministratore",
                          font=("Segoe UI", 9), bg=BTN, fg=TEXT, relief="flat",
                          cursor="hand2", command=self._restart_admin)
            b.pack(side="right")
            self.buttons.append(b)

        tk.Label(self,
                 text="DISM, SFC, reset Windows Update e punto di ripristino "
                      "richiedono l'amministratore: senza, il programma te "
                      "lo dice e non parte.",
                 font=("Segoe UI", 8), bg=BG, fg=DIM).pack(anchor="w", padx=16)

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=10)

        left_outer = tk.Frame(body, bg=PANEL, width=348)
        left_outer.pack(side="left", fill="y", padx=(0, 12))
        left_outer.pack_propagate(False)
        canvas = tk.Canvas(left_outer, bg=PANEL, highlightthickness=0)
        scrollbar = tk.Scrollbar(left_outer, orient="vertical",
                                 command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        left = tk.Frame(canvas, bg=PANEL, width=330)
        win = canvas.create_window((0, 0), window=left, anchor="nw",
                                   width=330)
        left.bind("<Configure>",
                  lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind_all("<MouseWheel>",
                        lambda e: canvas.yview_scroll(
                            int(-e.delta / 120), "units"))

        # Punto di ripristino ben visibile in alto
        b = tk.Button(left, text="🛡 Crea punto di ripristino",
                      font=("Segoe UI", 11, "bold"), bg="#1e3a2a", fg=SUCCESS,
                      relief="flat", cursor="hand2",
                      command=self._restore_point)
        b.pack(fill="x", padx=10, pady=(12, 2), ipady=9)
        self.buttons.append(b)
        tk.Label(left, text="Fotografia di Windows a cui tornare indietro "
                            "se qualcosa va storto. Consigliato prima delle "
                            "operazioni delicate.",
                 font=("Segoe UI", 8), bg=PANEL, fg=DIM, wraplength=300,
                 justify="left").pack(anchor="w", padx=12, pady=(0, 10))

        operations = [
            ("✅ Riparazione completa: DISM poi SFC",
             "Consigliata se Windows dà errori strani. Lunga (anche "
             "20-40 minuti) e richiede internet. [Amministratore]",
             self._full_repair),
            ("🔍 DISM: controllo rapido (CheckHealth)",
             "Dice in pochi secondi se l'immagine di Windows risulta "
             "danneggiata. Non ripara niente. [Amministratore]",
             self._dism_check),
            ("🧰 DISM: riparazione (RestoreHealth)",
             "Ripara l'immagine di Windows scaricando i file sani da "
             "Microsoft. Lungo, richiede internet. [Amministratore]",
             self._dism_restore),
            ("🛡 SFC: controllo file di sistema (/scannow)",
             "Controlla e ripara i file protetti di Windows. Da fare "
             "dopo DISM. [Amministratore]",
             self._sfc),
            ("🖼 Cache icone e miniature",
             "Se le icone sono bianche o sbagliate. Desktop e barra "
             "spariscono qualche secondo: è normale.",
             self._icon_cache),
            ("🏪 Microsoft Store: pulizia cache (wsreset)",
             "Prima cosa da provare se lo Store non si apre o non scarica.",
             self._wsreset),
            ("🔄 Reset Windows Update (sicuro)",
             "Se gli aggiornamenti sono bloccati da giorni. Rinomina le "
             "cartelle cache senza cancellare i backup e consiglia il "
             "riavvio. [Amministratore]",
             self._wu_reset),
            ("🌐 Svuota cache DNS",
             "Se un sito non si apre più. Innocuo.",
             self._flush_dns),
        ]
        for label, desc, cmd in operations:
            b = tk.Button(left, text=label, font=("Segoe UI", 10, "bold"),
                          bg=BTN, fg=TEXT, relief="flat", cursor="hand2",
                          wraplength=300, justify="left", anchor="w",
                          command=cmd)
            b.pack(fill="x", padx=10, pady=(6, 0), ipady=7)
            self.buttons.append(b)
            tk.Label(left, text=desc, font=("Segoe UI", 8), bg=PANEL, fg=DIM,
                     wraplength=300, justify="left").pack(
                         anchor="w", padx=12, pady=(1, 2))

        tk.Label(left, text="OPERAZIONI AVANZATE (solo se le basi non bastano)",
                 font=("Segoe UI", 8, "bold"), bg=PANEL, fg=WARNING).pack(
                     anchor="w", padx=12, pady=(12, 2))
        advanced = [
            ("⚠ Store: ri-registra il pacchetto",
             "Ultima spiaggia per lo Store. Viene proposto prima il "
             "punto di ripristino. [Amministratore]",
             self._store_reregister),
            ("⚠ Rete: reset Winsock/IP completo",
             "Può azzerare impostazioni di rete e VPN e richiede il "
             "riavvio. Solo se la rete è rotta davvero. [Amministratore]",
             self._network_reset),
        ]
        for label, desc, cmd in advanced:
            b = tk.Button(left, text=label, font=("Segoe UI", 10, "bold"),
                          bg="#4e2020", fg=DANGER, relief="flat",
                          cursor="hand2", wraplength=300, justify="left",
                          anchor="w", command=cmd)
            b.pack(fill="x", padx=10, pady=(6, 0), ipady=7)
            self.buttons.append(b)
            tk.Label(left, text=desc, font=("Segoe UI", 8), bg=PANEL, fg=DIM,
                     wraplength=300, justify="left").pack(
                         anchor="w", padx=12, pady=(1, 2))

        tk.Label(left, text="La pulizia dei file temporanei sta nel "
                            "programma PC_Cleaner_Sicuro.pyw.",
                 font=("Segoe UI", 8, "italic"), bg=PANEL, fg=DIM,
                 wraplength=300, justify="left").pack(anchor="w", padx=12,
                                                     pady=(12, 12))

        right = tk.Frame(body, bg=PANEL)
        right.pack(side="left", fill="both", expand=True)
        tk.Label(right, text="📋 Registro operazioni",
                 font=("Segoe UI", 9, "bold"), bg=BTN, fg=TEXT).pack(
                     fill="x", ipady=6)
        self.log_box = scrolledtext.ScrolledText(
            right, font=("Consolas", 9), bg=LOG_BG, fg=TEXT, relief="flat",
            bd=0, wrap=tk.WORD, state="disabled", padx=10, pady=8)
        self.log_box.pack(fill="both", expand=True)

        self.status = tk.StringVar(value="Pronto.")
        tk.Label(self, textvariable=self.status, font=("Segoe UI", 9),
                 bg=BG, fg=DIM).pack(anchor="w", padx=16, pady=(0, 8))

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
                    "Un'operazione è ancora in corso (DISM/SFC possono "
                    "durare molti minuti).\nChiudere comunque? Il comando "
                    "di Windows potrebbe continuare in sottofondo o "
                    "restare incompleto."):
                return
        self.destroy()

    def _restart_admin(self):
        if self.busy:
            return
        if not messagebox.askyesno(
                "Riavvia come amministratore",
                "Il programma verrà chiuso e riaperto con i permessi di "
                "amministratore (Windows ti chiederà conferma).\n\nProcedere?"):
            return
        script = os.path.abspath(sys.argv[0])
        ret = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, f'"{script}"', None, 1)
        if ret > 32:
            self.destroy()
        else:
            messagebox.showwarning(
                "Non riavviato",
                "Windows non ha concesso i permessi di amministratore.")

    def _require_admin(self, what):
        if is_admin():
            return True
        messagebox.showwarning(
            "Serve l'amministratore",
            f"«{what}» richiede i permessi di amministratore e non è "
            "partita.\nUsa il pulsante «Riavvia come amministratore» "
            "in alto a destra.")
        self.log(f"«{what}» non avviata: mancano i permessi di amministratore.")
        return False

    def _confirm(self, title, text):
        if messagebox.askyesno(title, text):
            return True
        self.log(f"«{title}» annullata da te: niente eseguito.")
        return False

    def _ask_restore_first(self, title, text):
        """Tre vie: Sì = punto di ripristino poi operazione,
        No = operazione senza, Annulla = niente.
        Restituisce 'restore', 'plain' oppure None."""
        answer = messagebox.askyesnocancel(
            title,
            text + "\n\nVuoi creare prima un punto di ripristino?\n"
                   "• Sì = crea il punto di ripristino e poi continua\n"
                   "• No = continua senza punto di ripristino\n"
                   "• Annulla = non fare niente")
        if answer is None:
            self.log(f"«{title}» annullata da te: niente eseguito.")
            return None
        return "restore" if answer else "plain"

    def _run_worker(self, status, fn):
        if self.busy:
            return
        self.set_busy(True, status)

        def worker():
            try:
                fn()
            except Exception as e:
                self.log(f"✗ Errore imprevisto: {e}")
            finally:
                self.after(0, lambda: self.set_busy(False, "Pronto."))

        threading.Thread(target=worker, daemon=True).start()

    def run_cmd(self, cmd, timeout=None):
        """Esegue un comando leggendo l'output a blocchi.
        Restituisce (codice uscita, testo output completo)."""
        self.log("  > " + " ".join(cmd))
        output_parts = []
        try:
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW)
        except FileNotFoundError:
            self.log(f"  ✗ Comando non trovato: {cmd[0]}")
            return -1, ""
        # SFC scrive in UTF-16 quando l'output e' rediretto: senza
        # riconoscimento il log mostra le lettere spaziate.
        decoder = None
        last_line = ""
        start = time.monotonic()
        try:
            while True:
                if timeout and (time.monotonic() - start) > timeout:
                    proc.kill()
                    self.log("  ⚠ Tempo massimo superato: comando interrotto. "
                             "Windows potrebbe comunque completare il lavoro "
                             "in sottofondo.")
                    break
                chunk = proc.stdout.read(4096)
                if not chunk:
                    break
                if decoder is None:
                    encoding = "utf-16le" if b"\x00" in chunk else "cp850"
                    decoder = codecs.getincrementaldecoder(encoding)(
                        errors="replace")
                text = decoder.decode(chunk).replace("\x00", "")
                output_parts.append(text)
                for line in text.replace("\r", "\n").split("\n"):
                    line = line.strip()
                    if line and line != last_line:
                        self.log("    " + line)
                        last_line = line
            proc.wait()
        except Exception as e:
            self.log(f"  ✗ Errore durante il comando: {e}")
            return -1, "".join(output_parts)
        return proc.returncode, "".join(output_parts)

    # ------------------------------------------------------- punto ripristino
    def _create_restore_point(self):
        """Da chiamare dentro un worker. True se creato."""
        self.log("Creazione punto di ripristino in corso…")
        script = (
            "$ErrorActionPreference='Stop';"
            "try { Checkpoint-Computer -Description 'PC Repair Sicuro' "
            "-RestorePointType 'MODIFY_SETTINGS'; 'OK' } "
            "catch { 'ERRORE: ' + $_.Exception.Message }"
        )
        rc, out = self.run_cmd(
            ["powershell", "-NoProfile", "-NonInteractive",
             "-Command", script], timeout=300)
        if "OK" in out and "ERRORE" not in out:
            self.log("✓ Punto di ripristino creato.")
            return True
        self.log("⚠ Punto di ripristino NON creato.")
        self.log("  Possibili motivi: protezione sistema disattivata per "
                 "il disco C:, oppure Windows ha già creato un punto di "
                 "ripristino nelle ultime 24 ore.")
        self.log("  Per controllare: cerca «Crea un punto di ripristino» "
                 "nel menu Start e verifica che la protezione su C: sia attiva.")
        return False

    def _restore_point(self):
        if self.busy or not self._require_admin("Crea punto di ripristino"):
            return
        if not self._confirm(
                "Crea punto di ripristino",
                "Viene salvata una fotografia delle impostazioni di "
                "Windows a cui tornare indietro se qualcosa va storto.\n"
                "Non tocca documenti, foto o giochi.\n\nProcedere?"):
            return
        self._run_worker("Creazione punto di ripristino…",
                         self._create_restore_point)

    def _with_optional_restore(self, choice, operation):
        def fn():
            if choice == "restore":
                if not self._create_restore_point():
                    self.log("Operazione NON eseguita perché il punto di "
                             "ripristino non è stato creato. Se vuoi "
                             "procedere comunque, ripeti e scegli «No».")
                    return
            operation()
        return fn

    # ------------------------------------------------------------- DISM/SFC
    def _interpret_dism(self, out, rc):
        low = out.lower()
        if "no component store corruption detected" in low or \
                "nessun danneggiamento" in low:
            self.log("✓ DISM: nessun danneggiamento rilevato nell'immagine "
                     "di Windows.")
        elif "the restore operation completed successfully" in low or \
                "operazione di ripristino completata" in low:
            self.log("✓ DISM: ripristino completato con successo.")
        elif "component store is repairable" in low or \
                "riparabile" in low:
            self.log("⚠ DISM: l'immagine risulta danneggiata ma riparabile. "
                     "Usa «DISM: riparazione (RestoreHealth)».")
        elif rc == 0:
            self.log("DISM terminato senza errori evidenti (codice 0), ma "
                     "leggi le righe qui sopra per l'esito preciso.")
        else:
            self.log(f"⚠ DISM terminato con codice {rc}: potrebbe non aver "
                     "riparato tutto. Dettagli in C:\\Windows\\Logs\\DISM\\dism.log")

    def _interpret_sfc(self, out, rc):
        low = out.lower()
        if "did not find any integrity violations" in low or \
                "non ha rilevato violazioni" in low or \
                "nessuna violazione" in low:
            self.log("✓ SFC: nessuna violazione di integrità trovata.")
        elif "found corrupt files and successfully repaired" in low or \
                "file danneggiati e li ha ripristinati" in low:
            self.log("✓ SFC: trovati file danneggiati e ripristinati. "
                     "Riavvia il PC.")
        elif "unable to fix" in low or "impossibile ripristinare" in low:
            self.log("⚠ SFC: alcuni file danneggiati non sono stati "
                     "ripristinati. Prova prima DISM RestoreHealth, poi "
                     "di nuovo SFC. Dettagli in C:\\Windows\\Logs\\CBS\\CBS.log")
        elif rc == 0:
            self.log("SFC terminato (codice 0): leggi le righe qui sopra "
                     "per l'esito preciso, il solo codice non basta a "
                     "dire che è tutto a posto.")
        else:
            self.log(f"⚠ SFC terminato con codice {rc}. Dettagli in "
                     "C:\\Windows\\Logs\\CBS\\CBS.log")

    def _do_dism_check(self):
        self.log("━━ DISM CheckHealth (controllo rapido) ━━")
        rc, out = self.run_cmd(
            ["DISM", "/Online", "/Cleanup-Image", "/CheckHealth"], timeout=600)
        self._interpret_dism(out, rc)

    def _do_dism_restore(self):
        self.log("━━ DISM RestoreHealth (riparazione, richiede internet) ━━")
        rc, out = self.run_cmd(
            ["DISM", "/Online", "/Cleanup-Image", "/RestoreHealth"],
            timeout=3600)
        self._interpret_dism(out, rc)

    def _do_sfc(self):
        self.log("━━ SFC /scannow ━━")
        rc, out = self.run_cmd(["sfc", "/scannow"], timeout=3600)
        self._interpret_sfc(out, rc)

    def _dism_check(self):
        if self.busy or not self._require_admin("DISM controllo rapido"):
            return
        if not self._confirm(
                "DISM controllo rapido",
                "Controlla in pochi secondi se l'immagine di Windows "
                "risulta danneggiata. Non ripara e non cancella niente."
                "\n\nProcedere?"):
            return
        self._run_worker("DISM CheckHealth in corso…", self._do_dism_check)

    def _dism_restore(self):
        if self.busy or not self._require_admin("DISM riparazione"):
            return
        if not self._confirm(
                "DISM riparazione (RestoreHealth)",
                "Ripara l'immagine di Windows scaricando i file sani da "
                "Microsoft.\nPuò durare da pochi minuti a oltre mezz'ora "
                "e richiede la connessione a internet.\n"
                "Non tocca documenti, foto o giochi.\n\nProcedere?"):
            return
        self._run_worker("DISM RestoreHealth in corso…", self._do_dism_restore)

    def _sfc(self):
        if self.busy or not self._require_admin("SFC"):
            return
        if not self._confirm(
                "SFC controllo file di sistema",
                "Controlla e ripara i file protetti di Windows.\n"
                "Può durare diversi minuti. Se non l'hai ancora fatto, "
                "è meglio eseguire prima DISM.\n\nProcedere?"):
            return
        self._run_worker("SFC /scannow in corso…", self._do_sfc)

    def _full_repair(self):
        if self.busy or not self._require_admin("Riparazione completa"):
            return
        if not self._confirm(
                "Riparazione completa: DISM poi SFC",
                "Verranno eseguiti in ordine:\n"
                "1. DISM RestoreHealth (ripara l'immagine di Windows, "
                "richiede internet)\n"
                "2. SFC /scannow (ripara i file di sistema)\n\n"
                "Durata totale possibile: 20-40 minuti. Non spegnere il "
                "PC durante il lavoro.\n\nProcedere?"):
            return

        def fn():
            self._do_dism_restore()
            self._do_sfc()
            self.log("Riparazione completa terminata. Se sono stati "
                     "ripristinati file, riavvia il PC.")

        self._run_worker("Riparazione completa in corso…", fn)

    # ------------------------------------------------------------ cache icone
    def _icon_cache(self):
        if self.busy:
            return
        if not self._confirm(
                "Cache icone e miniature",
                "Explorer (desktop e barra delle applicazioni) verrà "
                "chiuso e riavviato: sparisce per qualche secondo, è "
                "normale. Le finestre aperte di Esplora file si chiudono."
                "\n\nProcedere?"):
            return

        def fn():
            local = os.environ.get("LOCALAPPDATA", "")
            patterns = [
                os.path.join(local, "IconCache.db"),
                os.path.join(local, "Microsoft", "Windows", "Explorer",
                             "iconcache_*.db"),
                os.path.join(local, "Microsoft", "Windows", "Explorer",
                             "thumbcache_*.db"),
            ]
            files = []
            for pat in patterns:
                files.extend(glob.glob(pat))
            removed = skipped = 0
            explorer_closed = False
            try:
                self.log("Chiusura Explorer…")
                subprocess.run(["taskkill", "/F", "/IM", "explorer.exe"],
                               capture_output=True, timeout=20,
                               creationflags=subprocess.CREATE_NO_WINDOW)
                explorer_closed = True
                time.sleep(1)
                for fp in files:
                    try:
                        os.remove(fp)
                        removed += 1
                    except OSError:
                        skipped += 1
            finally:
                if explorer_closed:
                    self.log("Riavvio Explorer…")
                    try:
                        subprocess.Popen(["explorer.exe"])
                    except OSError:
                        self.log("⚠ Explorer non si è riavviato da solo: "
                                 "premi Ctrl+Maiusc+Esc, poi File > Esegui "
                                 "nuova attività e scrivi explorer.exe")
            self.log(f"✓ Cache icone: {removed} file eliminati, "
                     f"{skipped} saltati. Windows la ricrea da solo.")

        self._run_worker("Pulizia cache icone…", fn)

    # ------------------------------------------------------------------ Store
    def _wsreset(self):
        if self.busy:
            return
        if not self._confirm(
                "Microsoft Store: pulizia cache",
                "Viene eseguito wsreset, lo strumento ufficiale Microsoft "
                "che svuota la cache dello Store. Alla fine lo Store "
                "potrebbe aprirsi da solo.\n\nProcedere?"):
            return

        def fn():
            self.log("━━ wsreset (cache Microsoft Store) ━━")
            rc, _ = self.run_cmd(["wsreset.exe"], timeout=180)
            if rc == 0:
                self.log("✓ Cache dello Store svuotata. Prova ad aprirlo.")
            else:
                self.log(f"⚠ wsreset terminato con codice {rc}. Se lo "
                         "Store continua a non funzionare, valuta "
                         "l'operazione avanzata qui sotto.")

        self._run_worker("Pulizia cache Store…", fn)

    def _store_reregister(self):
        if self.busy or not self._require_admin("Ri-registrazione Store"):
            return
        choice = self._ask_restore_first(
            "⚠ Store: ri-registra il pacchetto",
            "Operazione avanzata: ri-registra Microsoft Store per tutti "
            "gli utenti. Da usare solo se wsreset non è bastato.")
        if choice is None:
            return

        def operation():
            self.log("━━ Ri-registrazione Microsoft Store ━━")
            script = (
                "Get-AppXPackage -AllUsers -Name Microsoft.WindowsStore "
                "| ForEach { Add-AppxPackage -DisableDevelopmentMode "
                "-Register \"$($_.InstallLocation)\\AppXManifest.xml\" }"
            )
            rc, _ = self.run_cmd(
                ["powershell", "-NoProfile", "-NonInteractive",
                 "-Command", script], timeout=600)
            if rc == 0:
                self.log("✓ Store ri-registrato. Riavvia il PC e riprova.")
            else:
                self.log(f"⚠ Ri-registrazione terminata con codice {rc}.")

        self._run_worker("Ri-registrazione Store…",
                         self._with_optional_restore(choice, operation))

    # --------------------------------------------------------- Windows Update
    def _service_running(self, name):
        try:
            r = subprocess.run(["sc.exe", "query", name],
                               capture_output=True, text=True, timeout=20,
                               creationflags=subprocess.CREATE_NO_WINDOW)
            return "RUNNING" in r.stdout.upper()
        except Exception:
            return False

    def _wu_reset(self):
        if self.busy or not self._require_admin("Reset Windows Update"):
            return
        if not self._confirm(
                "Reset Windows Update (sicuro)",
                "Verrà fatto solo questo:\n"
                "• fermati i servizi Windows Update, BITS e crittografia\n"
                "• rinominate le cartelle SoftwareDistribution e catroot2 "
                "con data e ora (i backup precedenti NON vengono cancellati)\n"
                "• riavviati solo i servizi che erano attivi\n\n"
                "La cronologia degli aggiornamenti installati potrebbe "
                "non vedersi più, ma gli aggiornamenti restano installati.\n"
                "Alla fine è consigliato riavviare il PC.\n\nProcedere?"):
            return

        def fn():
            services = ["wuauserv", "bits", "cryptSvc"]
            was_running = {s: self._service_running(s) for s in services}
            active = ", ".join(s for s, v in was_running.items() if v)
            self.log("Servizi attivi prima del reset: "
                     + (active if active else "nessuno"))
            for svc in services:
                if was_running[svc]:
                    self.run_cmd(["net", "stop", svc, "/y"], timeout=120)
            windir = os.environ.get("SystemRoot", r"C:\Windows")
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            folders = [
                os.path.join(windir, "SoftwareDistribution"),
                os.path.join(windir, "System32", "catroot2"),
            ]
            for src in folders:
                if not os.path.isdir(src):
                    self.log(f"  Cartella non trovata (ok): {src}")
                    continue
                dst = f"{src}.old-{stamp}"
                try:
                    os.rename(src, dst)
                    self.log(f"  Rinominata: {os.path.basename(src)} → "
                             f"{os.path.basename(dst)}")
                except OSError as e:
                    self.log(f"  ⚠ Non rinominata {src}: {e} "
                             "(forse un servizio la sta ancora usando)")
            for svc in services:
                if was_running[svc]:
                    self.run_cmd(["net", "start", svc], timeout=120)
            self.log("✓ Reset Windows Update completato. Riavvia il PC, "
                     "poi cerca di nuovo gli aggiornamenti.")

        self._run_worker("Reset Windows Update…", fn)

    # ------------------------------------------------------------------- rete
    def _flush_dns(self):
        if self.busy:
            return
        if not self._confirm(
                "Svuota cache DNS",
                "Svuota la memoria degli indirizzi dei siti visitati. "
                "Innocuo: Windows la ricrea da solo.\n\nProcedere?"):
            return

        def fn():
            rc, _ = self.run_cmd(["ipconfig", "/flushdns"], timeout=30)
            self.log("✓ Cache DNS svuotata." if rc == 0
                     else f"⚠ Cache DNS non svuotata (codice {rc}).")

        self._run_worker("Svuotamento cache DNS…", fn)

    def _network_reset(self):
        if self.busy or not self._require_admin("Reset rete completo"):
            return
        choice = self._ask_restore_first(
            "⚠ Rete: reset Winsock/IP completo",
            "ATTENZIONE: azzera le impostazioni di rete di Windows.\n"
            "Possono smettere di funzionare VPN, IP fissi e altre "
            "impostazioni personalizzate, che andranno reimpostate.\n"
            "Richiede il riavvio del PC.\n"
            "Usalo solo se la rete è rotta davvero e le prove semplici "
            "(riavvio PC e router, cache DNS) non sono bastate.")
        if choice is None:
            return

        def operation():
            self.log("━━ Reset Winsock/IP ━━")
            self.run_cmd(["netsh", "winsock", "reset"], timeout=120)
            self.run_cmd(["netsh", "int", "ip", "reset"], timeout=120)
            self.log("✓ Reset rete eseguito. RIAVVIA il PC per applicarlo.")

        self._run_worker("Reset rete in corso…",
                         self._with_optional_restore(choice, operation))


if __name__ == "__main__":
    app = RepairApp()
    app.mainloop()
