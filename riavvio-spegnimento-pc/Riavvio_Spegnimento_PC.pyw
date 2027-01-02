#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Riavvio / Spegnimento PC v1.0.0 — by Nicola
App portatile Windows (Python + Tkinter, nessuna installazione).

Finestra moderna scura, centrata e sempre in primo piano, con conto alla
rovescia grande al centro dello schermo, pulsante Annulla ben visibile,
"Esegui ora" ed Esc per annullare. Nessuna azione senza conferma iniziale:
il PC si riavvia/spegne solo dopo che premi "Conferma e avvia countdown"
e il conto alla rovescia arriva a zero (o premi "Esegui ora").

Uso:
    Riavvio_Spegnimento_PC.pyw              -> scelta libera Riavvia/Spegni
    Riavvio_Spegnimento_PC.pyw --riavvia    -> preseleziona Riavvia
    Riavvio_Spegnimento_PC.pyw --spegni     -> preseleziona Spegni

Non servono privilegi di amministratore per riavviare/spegnere il proprio
PC: nessuna auto-elevazione, nessun VBS, nessun cacls.
"""
import argparse
import math
import os
import subprocess
import sys
import time
import tkinter as tk

APP_VERSION = "1.0.0"
COUNTDOWN_CHOICES = (3, 5, 10, 30, 60)
DEFAULT_COUNTDOWN = 10

# Palette scura moderna
BG = "#0f172a"          # sfondo finestra
CARD = "#1e293b"        # card / pulsanti non selezionati
CARD_HOVER = "#334155"
TEXT = "#f1f5f9"
MUTED = "#94a3b8"
BLUE = "#0284c7"        # Riavvia
BLUE_LIGHT = "#38bdf8"
RED = "#dc2626"         # Spegni
RED_LIGHT = "#f87171"
GREEN = "#059669"       # Conferma / Esegui ora
AMBER = "#f59e0b"
FONT = "Segoe UI"


def build_command(action, force):
    """Comando shutdown per l'azione scelta. action: 'riavvia' | 'spegni'."""
    flag = "/r" if action == "riavvia" else "/s"
    cmd = ["shutdown", flag]
    if force:
        cmd.append("/f")
    cmd += ["/t", "0"]
    return cmd


def run_shutdown(action, force):
    """Esegue davvero il riavvio/spegnimento. Separata per i test mock."""
    cmd = build_command(action, force)
    kwargs = {}
    if sys.platform.startswith("win"):
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.Popen(cmd, **kwargs)
    return cmd


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Riavvio / Spegnimento PC")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--riavvia", action="store_true",
                       help="Preseleziona il riavvio (conferma comunque richiesta)")
    group.add_argument("--spegni", action="store_true",
                       help="Preseleziona lo spegnimento (conferma comunque richiesta)")
    args = parser.parse_args(argv)
    if args.riavvia:
        return "riavvia"
    if args.spegni:
        return "spegni"
    return None


class App(tk.Tk):
    def __init__(self, preselected=None):
        super().__init__()
        self.title(f"Riavvio / Spegnimento PC v{APP_VERSION}")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.attributes("-topmost", True)

        self.action = tk.StringVar(value=preselected or "riavvia")
        self.seconds = tk.IntVar(value=DEFAULT_COUNTDOWN)
        # Originale .bat usava /f: opzione attiva di default, ma ben visibile
        # e disattivabile; l'avviso ricorda di salvare il lavoro.
        self.force = tk.BooleanVar(value=True)

        self._counting = False
        self._deadline = None
        self._total = DEFAULT_COUNTDOWN
        self._after_id = None
        self._executed = False

        self._set_icon(preselected)
        self._build_main()
        self._build_countdown()
        self.show_main()

        self.bind("<Escape>", self._on_escape)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._center(560, 660)
        self.lift()
        self.focus_force()

    # ---------- utilita' ----------
    def _center(self, width, height):
        self.update_idletasks()
        x = (self.winfo_screenwidth() - width) // 2
        y = (self.winfo_screenheight() - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _set_icon(self, preselected):
        name = ("icona-spegnimento.ico" if preselected == "spegni"
                else "icona-riavvio.ico")
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
        if os.path.exists(path):
            try:
                self.iconbitmap(path)
            except tk.TclError:
                pass

    def _button(self, parent, text, command, bg, fg="white",
                font_size=15, bold=True, pady=14):
        btn = tk.Button(
            parent, text=text, command=command, bg=bg, fg=fg,
            activebackground=bg, activeforeground=fg,
            font=(FONT, font_size, "bold" if bold else "normal"),
            relief="flat", bd=0, cursor="hand2", pady=pady,
        )
        return btn

    # ---------- schermata principale ----------
    def _build_main(self):
        f = tk.Frame(self, bg=BG)
        self.main_frame = f

        tk.Label(f, text="Riavvio / Spegnimento PC", bg=BG, fg=TEXT,
                 font=(FONT, 24, "bold")).pack(pady=(26, 2))
        tk.Label(f, text=f"by Nicola  •  v{APP_VERSION}  •  nessuna azione senza la tua conferma",
                 bg=BG, fg=MUTED, font=(FONT, 10)).pack(pady=(0, 20))

        # Due grandi pulsanti di scelta
        row = tk.Frame(f, bg=BG)
        row.pack(fill="x", padx=28)
        self.btn_restart = self._button(row, "⟳\nRIAVVIA", lambda: self._select("riavvia"),
                                        CARD, font_size=19, pady=18)
        self.btn_restart.pack(side="left", expand=True, fill="x", padx=(0, 8))
        self.btn_shutdown = self._button(row, "⏻\nSPEGNI", lambda: self._select("spegni"),
                                         CARD, font_size=19, pady=18)
        self.btn_shutdown.pack(side="left", expand=True, fill="x", padx=(8, 0))

        # Scelta conto alla rovescia
        tk.Label(f, text="Conto alla rovescia", bg=BG, fg=TEXT,
                 font=(FONT, 13, "bold")).pack(pady=(24, 8))
        seg = tk.Frame(f, bg=BG)
        seg.pack()
        self.seg_buttons = {}
        for sec in COUNTDOWN_CHOICES:
            b = self._button(seg, f"{sec} sec", lambda s=sec: self._select_seconds(s),
                             CARD, font_size=12, pady=9)
            b.configure(width=8)
            b.pack(side="left", padx=4)
            self.seg_buttons[sec] = b

        # Chiusura forzata
        chk = tk.Checkbutton(
            f, text="Chiudi forzatamente le app (come i vecchi .bat con /f)",
            variable=self.force, bg=BG, fg=TEXT, selectcolor=CARD,
            activebackground=BG, activeforeground=TEXT,
            font=(FONT, 11), cursor="hand2", command=self._refresh,
        )
        chk.pack(pady=(22, 2))
        self.warn_label = tk.Label(f, text="", bg=BG, fg=AMBER,
                                   font=(FONT, 10), wraplength=480, justify="center")
        self.warn_label.pack(padx=28)

        self.confirm_btn = self._button(f, "", self.start_countdown, GREEN,
                                        font_size=16, pady=16)
        self.confirm_btn.pack(fill="x", padx=28, pady=(20, 8))
        tk.Label(f, text="Durante il conto alla rovescia puoi annullare in qualsiasi momento (Esc).",
                 bg=BG, fg=MUTED, font=(FONT, 10)).pack(pady=(0, 20))

    def _select(self, action):
        self.action.set(action)
        self._refresh()

    def _select_seconds(self, sec):
        self.seconds.set(sec)
        self._refresh()

    def _refresh(self):
        action = self.action.get()
        self.btn_restart.configure(bg=BLUE if action == "riavvia" else CARD)
        self.btn_shutdown.configure(bg=RED if action == "spegni" else CARD)
        for sec, b in self.seg_buttons.items():
            b.configure(bg=BLUE if sec == self.seconds.get() else CARD)
        verb = "riavvierà" if action == "riavvia" else "spegnerà"
        self.confirm_btn.configure(
            text=f"✔  Conferma: il PC si {verb} tra {self.seconds.get()} secondi")
        if self.force.get():
            self.warn_label.configure(
                text="⚠ Con la chiusura forzata le app vengono chiuse subito: "
                     "salva prima il lavoro aperto, le modifiche non salvate vanno perse.")
        else:
            self.warn_label.configure(
                text="Senza chiusura forzata Windows chiede alle app di chiudersi: "
                     "se un programma blocca, il riavvio/spegnimento può fermarsi.")

    # ---------- schermata conto alla rovescia ----------
    def _build_countdown(self):
        f = tk.Frame(self, bg=BG)
        self.count_frame = f

        self.count_title = tk.Label(f, text="", bg=BG, fg=TEXT,
                                    font=(FONT, 22, "bold"))
        self.count_title.pack(pady=(30, 4))
        tk.Label(f, text="Salva il lavoro aperto, poi lascia fare a lui.",
                 bg=BG, fg=MUTED, font=(FONT, 11)).pack()

        # Anello + numero grande al centro
        self.canvas = tk.Canvas(f, width=300, height=300, bg=BG,
                                highlightthickness=0)
        self.canvas.pack(pady=16)
        self.ring_bg = self.canvas.create_arc(
            18, 18, 282, 282, start=90, extent=-359.9, style="arc",
            outline=CARD, width=16)
        self.ring = self.canvas.create_arc(
            18, 18, 282, 282, start=90, extent=-359.9, style="arc",
            outline=BLUE_LIGHT, width=16)
        self.number = self.canvas.create_text(
            150, 142, text="", fill=TEXT, font=(FONT, 96, "bold"))
        self.canvas.create_text(150, 212, text="secondi", fill=MUTED,
                                font=(FONT, 14))

        # Barra di avanzamento
        self.bar_bg = tk.Frame(f, bg=CARD, height=12)
        self.bar_bg.pack(fill="x", padx=40)
        self.bar = tk.Frame(self.bar_bg, bg=BLUE_LIGHT, height=12)
        self.bar.place(x=0, y=0, relwidth=1.0, height=12)

        row = tk.Frame(f, bg=BG)
        row.pack(fill="x", padx=28, pady=(26, 20))
        self.cancel_btn = self._button(row, "✖  ANNULLA", self.cancel_countdown,
                                       RED, font_size=17, pady=16)
        self.cancel_btn.pack(side="left", expand=True, fill="x", padx=(0, 8))
        self.now_btn = self._button(row, "⏩  Esegui ora", self.execute_now,
                                    GREEN, font_size=17, pady=16)
        self.now_btn.pack(side="left", expand=True, fill="x", padx=(8, 0))
        tk.Label(f, text="Premi Esc per annullare", bg=BG, fg=MUTED,
                 font=(FONT, 10)).pack(pady=(0, 16))

    # ---------- logica ----------
    def show_main(self):
        self.count_frame.pack_forget()
        self.main_frame.pack(fill="both", expand=True)
        self._refresh()

    def start_countdown(self):
        """Conferma iniziale data: parte il conto alla rovescia annullabile."""
        self._total = self.seconds.get()
        self._deadline = time.monotonic() + self._total
        self._counting = True
        self._executed = False
        action = self.action.get()
        verb = "riavvierà" if action == "riavvia" else "spegnerà"
        self.count_title.configure(text=f"Il PC si {verb} tra…")
        color = BLUE_LIGHT if action == "riavvia" else RED_LIGHT
        self.canvas.itemconfigure(self.ring, outline=color)
        self.bar.configure(bg=color)
        self.main_frame.pack_forget()
        self.count_frame.pack(fill="both", expand=True)
        self.lift()
        self.focus_force()
        self._tick()

    def _tick(self):
        if not self._counting:
            return
        remaining = self._deadline - time.monotonic()
        if remaining <= 0:
            self.execute_now()
            return
        shown = int(math.ceil(remaining))
        self.canvas.itemconfigure(self.number, text=str(shown))
        fraction = max(0.0, min(1.0, remaining / self._total))
        self.canvas.itemconfigure(self.ring, extent=-359.9 * fraction)
        self.bar.place_configure(relwidth=fraction)
        self._after_id = self.after(50, self._tick)

    def cancel_countdown(self):
        """Annulla: nessun comando shutdown viene eseguito."""
        if self._after_id is not None:
            self.after_cancel(self._after_id)
            self._after_id = None
        self._counting = False
        self.show_main()

    def execute_now(self):
        if self._executed:
            return
        self._executed = True
        self._counting = False
        if self._after_id is not None:
            self.after_cancel(self._after_id)
            self._after_id = None
        run_shutdown(self.action.get(), self.force.get())
        self.destroy()

    def _on_escape(self, _event=None):
        if self._counting:
            self.cancel_countdown()
        else:
            self.destroy()

    def _on_close(self):
        if self._counting:
            self.cancel_countdown()
        else:
            self.destroy()


def main(argv=None):
    preselected = parse_args(argv)
    app = App(preselected)
    app.mainloop()


if __name__ == "__main__":
    main()
