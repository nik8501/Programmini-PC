# -*- coding: utf-8 -*-
"""Test Schermo Portatile - tempo di risposta, ghosting e fluidita.
Non modifica nessuna impostazione: mostra solo schermate di prova.
ESC per uscire dai test a tutto schermo.
"""
import tkinter as tk
from tkinter import ttk
import ctypes
import time

class DEVMODE(ctypes.Structure):
    _fields_ = [("dmDeviceName", ctypes.c_wchar*32),("dmSpecVersion",ctypes.c_ushort),
    ("dmDriverVersion",ctypes.c_ushort),("dmSize",ctypes.c_ushort),("dmDriverExtra",ctypes.c_ushort),
    ("dmFields",ctypes.c_uint),("dmOrientation",ctypes.c_short),("dmPaperSize",ctypes.c_short),
    ("dmPaperLength",ctypes.c_short),("dmPaperWidth",ctypes.c_short),("dmScale",ctypes.c_short),
    ("dmCopies",ctypes.c_short),("dmDefaultSource",ctypes.c_short),("dmPrintQuality",ctypes.c_short),
    ("dmColor",ctypes.c_short),("dmDuplex",ctypes.c_short),("dmYResolution",ctypes.c_short),
    ("dmTTOption",ctypes.c_short),("dmCollate",ctypes.c_short),("dmFormName",ctypes.c_wchar*32),
    ("dmLogPixels",ctypes.c_ushort),("dmBitsPerPel",ctypes.c_uint),("dmPelsWidth",ctypes.c_uint),
    ("dmPelsHeight",ctypes.c_uint),("dmDisplayFlags",ctypes.c_uint),("dmDisplayFrequency",ctypes.c_uint)]

def display_info():
    try:
        dm = DEVMODE(); dm.dmSize = ctypes.sizeof(DEVMODE)
        if ctypes.windll.user32.EnumDisplaySettingsW(None, -1, ctypes.byref(dm)):
            return dm.dmPelsWidth, dm.dmPelsHeight, dm.dmDisplayFrequency
    except Exception:
        pass
    return None, None, None

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Test Schermo Portatile - risposta e ghosting")
        self.geometry("900x680"); self.minsize(820,620)
        self.configure(bg="#1b1e24")
        w,h,hz = display_info()
        self.info = (w,h,hz)
        style = ttk.Style(self); style.theme_use("clam")
        style.configure("TButton", font=("Segoe UI",12), padding=10)
        tk.Label(self, text="Test schermo del portatile", font=("Segoe UI",20,"bold"),
                 bg="#1b1e24", fg="white").pack(pady=(18,4))
        txt = (f"Schermo rilevato: {w} x {h} a {hz} Hz" if w else "Schermo non rilevato")
        if hz:
            txt += f"  -  un fotogramma ogni {1000/hz:.1f} ms"
        tk.Label(self, text=txt, font=("Segoe UI",12), bg="#1b1e24", fg="#cfd6e4").pack(pady=2)
        tk.Label(self, text="Questo programma non cambia nessuna impostazione: mostra solo prove visive.\n"
                            "Il vero tempo di risposta in ms si misura solo con un sensore ottico;\n"
                            "qui vedi ghosting, scie e fluidita, che e' quello che conta giocando.\n"
                            "Nei test a tutto schermo premi ESC per uscire.",
                 font=("Segoe UI",11), bg="#1b1e24", fg="#9aa6bb", justify="center").pack(pady=10)
        frame = tk.Frame(self, bg="#1b1e24"); frame.pack(pady=8)
        tests = [
            ("1. Scie e ghosting (quadrato in movimento)", self.test_ghosting),
            ("2. Testo in movimento (leggibilita)", self.test_text),
            ("3. Fluidita e fotogrammi persi", self.test_frames),
            ("4. Colori e pixel morti", self.test_colors),
            ("5. Grigi e neri (contrasto)", self.test_grey),
        ]
        for label, fn in tests:
            ttk.Button(frame, text=label, width=52, command=fn).pack(pady=5)
        tk.Label(self, text="Consiglio: fai i test con il portatile collegato alla corrente e luminosita normale.\n"
                            "Se vedi scie lunghe dietro il quadrato, il pannello e' lento: nei giochi veloci\n"
                            "conviene abbassare i dettagli per tenere gli FPS alti e stabili.",
                 font=("Segoe UI",11), bg="#1b1e24", fg="#9aa6bb", justify="center").pack(pady=12)
        self.test_win = None

    def open_full(self, title):
        if self.test_win: self.test_win.destroy()
        win = tk.Toplevel(self); win.title(title)
        win.attributes("-fullscreen", True); win.configure(bg="black")
        win.bind("<Escape>", lambda e: win.destroy())
        win.focus_force(); self.test_win = win
        return win

    def hint(self, win, text):
        tk.Label(win, text=text+"   (ESC per uscire)", font=("Segoe UI",13),
                 bg="black", fg="white").place(x=20,y=16)

    def test_ghosting(self):
        win = self.open_full("Ghosting")
        cv = tk.Canvas(win, bg="#20242c", highlightthickness=0); cv.pack(fill="both", expand=True)
        self.hint(win, "Segui il quadrato: scie lunghe = pannello lento. Frecce su/giu = velocita, B = sfondo")
        state = {"x":100,"dir":1,"speed":14,"bg":0}
        bgs = ["#20242c","#808080","#e8e8e8","#101820"]
        box = cv.create_rectangle(0,0,90,90, fill="white", outline="")
        label = cv.create_text(0,0, text="", fill="white", font=("Segoe UI",14))
        def key(e):
            if e.keysym=="Up": state["speed"]=min(40,state["speed"]+2)
            if e.keysym=="Down": state["speed"]=max(2,state["speed"]-2)
            if e.keysym.lower()=="b":
                state["bg"]=(state["bg"]+1)%len(bgs); cv.configure(bg=bgs[state["bg"]])
        win.bind("<Key>", key)
        def step():
            if not win.winfo_exists(): return
            W,H = win.winfo_width(), win.winfo_height()
            state["x"] += state["dir"]*state["speed"]
            if state["x"]>W-110 or state["x"]<20: state["dir"]*=-1
            y = H//2-45
            cv.coords(box, state["x"], y, state["x"]+90, y+90)
            cv.coords(label, W//2, 70)
            cv.itemconfig(label, text=f"Velocita: {state['speed']} px per fotogramma")
            win.after(16, step)
        step()

    def test_text(self):
        win = self.open_full("Testo in movimento")
        cv = tk.Canvas(win, bg="white", highlightthickness=0); cv.pack(fill="both", expand=True)
        self.hint(win, "Se riesci a leggere il testo mentre si muove, la risposta e' buona. Frecce = velocita")
        state={"x":0,"speed":8}
        rows=[]
        for i in range(6):
            rows.append(cv.create_text(0,0,text="GAMING  TEST  SCHERMO  1234567890",
                        font=("Segoe UI",26,"bold"), fill="black", anchor="w"))
        def key(e):
            if e.keysym=="Up": state["speed"]=min(30,state["speed"]+1)
            if e.keysym=="Down": state["speed"]=max(1,state["speed"]-1)
        win.bind("<Key>", key)
        def step():
            if not win.winfo_exists(): return
            W,H = win.winfo_width(), win.winfo_height()
            state["x"] = (state["x"]+state["speed"]) % (W+700)
            for i,r in enumerate(rows):
                cv.coords(r, state["x"]-700, 160+i*110)
            win.after(16, step)
        step()

    def test_frames(self):
        win = self.open_full("Fluidita")
        cv = tk.Canvas(win, bg="#101216", highlightthickness=0); cv.pack(fill="both", expand=True)
        self.hint(win, "I quadrati devono lampeggiare in sequenza regolare, senza salti")
        cells=[]; state={"i":0,"last":time.perf_counter(),"fps":0,"n":0,"t0":time.perf_counter()}
        fps_label = cv.create_text(0,0,text="",fill="white",font=("Segoe UI",16))
        for r in range(4):
            for c in range(8):
                cells.append(cv.create_rectangle(0,0,0,0,fill="#2a2f3a",outline="#454d5e"))
        def step():
            if not win.winfo_exists(): return
            W,H = win.winfo_width(), win.winfo_height()
            cw,ch = (W-200)//8, (H-260)//4
            for idx,cell in enumerate(cells):
                r,c = divmod(idx,8)
                x,y = 100+c*cw, 130+r*ch
                cv.coords(cell,x+4,y+4,x+cw-4,y+ch-4)
                cv.itemconfig(cell, fill="#ffd23f" if idx==state["i"]%32 else "#2a2f3a")
            state["i"]+=1; state["n"]+=1
            now=time.perf_counter()
            if now-state["t0"]>=1:
                state["fps"]=state["n"]/(now-state["t0"]); state["n"]=0; state["t0"]=now
            cv.coords(fps_label,W//2,80)
            cv.itemconfig(fps_label,text=f"Fotogrammi al secondo mostrati: {state['fps']:.0f}")
            win.after(16, step)
        step()

    def test_colors(self):
        win = self.open_full("Colori")
        colors=["black","white","red","green","blue","yellow","cyan","magenta","gray"]
        state={"i":0}
        lbl=tk.Label(win,text="",font=("Segoe UI",16),bg="black",fg="white")
        lbl.pack(expand=True)
        self.hint(win,"Clicca o premi SPAZIO per cambiare colore: cerca puntini sempre accesi o spenti")
        def show():
            c=colors[state["i"]%len(colors)]; win.configure(bg=c); lbl.configure(bg=c,text=c.upper(),
                fg="black" if c in ("white","yellow","cyan") else "white")
        def nxt(e=None): state["i"]+=1; show()
        win.bind("<Button-1>",nxt); win.bind("<space>",nxt); show()

    def test_grey(self):
        win = self.open_full("Grigi")
        cv=tk.Canvas(win,bg="black",highlightthickness=0); cv.pack(fill="both",expand=True)
        self.hint(win,"Devi distinguere quasi tutti i gradini, soprattutto quelli scuri")
        def draw(e=None):
            cv.delete("all"); W,H=win.winfo_width(),win.winfo_height()
            n=16; cw=(W-160)//n
            for i in range(n):
                v=int(i*255/(n-1)); col=f"#{v:02x}{v:02x}{v:02x}"
                cv.create_rectangle(80+i*cw,H//2-160,80+(i+1)*cw,H//2+160,fill=col,outline="")
                cv.create_text(80+i*cw+cw//2,H//2+195,text=str(i),fill="white",font=("Segoe UI",12))
        win.bind("<Configure>",draw); win.after(100,draw)

if __name__=="__main__":
    App().mainloop()
