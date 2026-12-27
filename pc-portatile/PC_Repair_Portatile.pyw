"""
PC Repair Sicuro - Portatile - riparazione prudente per Windows 11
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


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


class RepairApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PC Repair Sicuro - Portatile")
        self.geometry("1020x760")
        self.minsize(840, 580)
        self.configure(bg=BG)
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
        tk.Label(hdr, text="🛠 PC Repair Sicuro - Portatile", font=("Segoe UI", 16, "bold"),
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
            "try { Checkpoint-Computer -Description 'PC Repair Sicuro - Portatile' "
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
