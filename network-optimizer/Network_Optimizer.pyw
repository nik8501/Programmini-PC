"""
Network Optimizer for Gaming — by Nicola
Versione 1.3.3

PROFILI:
  🚀  Fibra FTTH 1 Gbps Ethernet — profilo Gaming v1.2.2 invariato
      nei valori efficaci, calibrato per Fibra TIM 1 Gbps via Ethernet.
      È il profilo per fibra FTTH fino a 1 Gbps via Ethernet.
  ⚡  Fibra FTTH 2,5 Gbps Ethernet — stessa latenza, RSC/URO più
      orientati a throughput/CPU e adapter 2.5GbE sempre pronto.
  🛣️  FTTC/VDSL Ethernet  — valori intermedi e più prudenti per
      linea in rame e latenza di base maggiore.
  📶  Wi-Fi Gaming         — stabilità prima di tutto, niente tweak
      aggressivi da cavo; per multiplayer resta preferito Ethernet.
  🪟  Windows 11 Default   — valori standard Windows 11.

Scegli il profilo giusto per la tua connessione: applicarne uno
sbagliato non rompe la rete, ma può dare benefici minori o più jitter.
Verifica v1.3.3: controllo in sola lettura specifico per il profilo
selezionato/attivo, con valore atteso e trovato. Lettura strutturata
PowerShell (Get-NetTCPSetting/Get-NetOffloadGlobalSetting/adapter)
con fallback parser netsh italiano/inglese; riepilogo su totale controlli.
Nessuna modifica.
Correzione v1.2.1: il profilo già attivo si può riapplicare con
  conferma e backup, senza dover passare dall'altro profilo.
Modernizzazione v1.2.0:
  Rimossi perché deprecati/ignorati o non gaming su Windows 11:
  DCA, NetDMA, TCP Chimney, GlobalMaxTcpWindowSize, TcpWindowSize,
  DefaultTTL, MaxUserPort, TcpTimedWaitDelay. Tcp1323Opts non è
  legacy da rimuovere: Windows lo ricrea per timestamps/scaling.
  Mantenuti perché verificati in uso reale: Nagle OFF,
  Auto-Tuning normal, RSS, ECN disabled, Timestamps enabled,
  NetworkThrottling OFF, SystemResponsiveness 0, QoS Games High,
  DNS Cloudflare.
  Aggiunti/aggiornati supportati e reversibili: InitialRTO 1000,
  RSC disabled (latenza), Fast Open + fallback, HyStart, PRR,
  Pacing initialwindow, template supplemental Internet
  (CUBIC, RACK, Tail Loss Probe, Delayed ACK 40 ms, MinRTO 300),
  UDP USO se supportato, URO OFF in Gaming (coalescenza UDP può
  aggiungere latenza/jitter ai pacchetti piccoli multiplayer),
  Selective Suspend + D0 Packet Coalescing OFF sull'adapter.

Criterio multiplayer: latenza bassa, jitter/packet loss minimi,
pacchetti piccoli immediati; niente tweak solo banda/download che
aumentano bufferbloat. Pacing initialwindow (non always: non ritarda
i pacchetti piccoli a regime), HyStart ON (slow start esce prima,
meno coda), RSC OFF (niente consegna a raffica coalesciata),
ECN resta OFF come già verificato (default Windows; il traffico
UDP dei giochi non dipende da questa impostazione TCP).
"""

import tkinter as tk
from tkinter import ttk, messagebox
import winreg
import subprocess
import threading
import ctypes
import json
import os
import sys
import re
import base64
import unicodedata
from datetime import datetime
from typing import Optional

APP_VERSION = "1.3.3"
# Icona finestra incorporata (PNG 96x96), così l'app resta un singolo file.
ICON_PNG_BASE64 = (
    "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"
    "IlbuVG8sC7zlFgwcEMFJJ52CYi5Xrv7/F3HQCrX3TFaGiaM2y109ydgX753uXdS8Un3wjKXhSe8Zo6ZNjjt3/75RtpeKpfNn"
    "vLLitkemrnnuidTQqTMKR37yutYLf/DD1nWvbrIPa1tTP/vi6dHzMvdghemEFQKXHTkLj937Mzr2w1cWmhtSuejjS0eybYEC"
    "Td55018T7ZmIjg0abv3uU5h19FSiLTdAULnzpDYGVsrg8z+swiMLYqirNAhC4KZfp5H8fUVfIl3Zwv3exzIYOWAnWL2KY4+b"
    "i3t+9at3JAH/nmYdfe1iyA/t2M+fmRIu39LsXXrKqzx1Vo3/ucuGi02th5hofqOdjC2Wdzw/aeszz8Q3tq1O1V9+3rbjeocM"
    "u/zqs+TY9pvRHOyC/Uw3TFMStx36GI+pq6JbfvWjzjPO+2C91ZGzwsqY8s4//DV9yklRKxsf649oUPXItQzSaEBpnUXE0Bqw"
    "qgzueLACtzxcgfpKg7Cv8ftLq92+VUhCqUD42TVdOGSYRthNsIsr0DRsKqRjvyNz9N/WLQWmvHjDUrC9aMMQufb2unD2ok3B"
    "ObOXmNGTquFXDg1nvzeiqitfcxZsGRbbka1tWbOysz3WUViWGVvdHM2x88dOEp+ZB2t0FYLfnED3p1fh+701jeTUSu+0Mb3h"
    "EUM2mOlH18JKNeh6vRGr57Wnl6xP21+cKWGKMAaQSY1Hn4nj8h9UIeowevMEywJcm5GMljMaMwXgVzd04eIzcjBZB0IwEOYQ"
    "ibiwpHxHdtC/jwHA7gAacdRmKgau+9Disdb81QV9xKgdwSkzXzFjJ1bw9CNi/pRRq8KCVU05DA4GVrckLZfhM2FwAjQsBRpd"
    "DRMTSAUCum6A4RsvWBdUina20tUoekVau2Sp+9SiNM9feVghFMncZwO4Ti2EBXR2WbjzqQSOHu/DtRgQQHu3RHOHhGsDHRmB"
    "717eg4vPyEH1CFhWX8urSB0y2SyCUCFKhH+1v8q/lwG7YZggCWzZLHqLcfn4K4fa81ZpNaS6wxw+pic8bHiCG9NtqKtpf7GQ"
    "t9Pxmd0XiKnV9014lnH/bEJcAlLx9emT8WJr2zp0rtvhrDPVZtUWy355TUps7Rwl8r4NS6LD+Ny8o42qG2aCm+9FZQR45Msd"
    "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"
)

# ─────────────────────────────────────────────
#  PALETTE
# ─────────────────────────────────────────────
BG        = "#0d0f14"
PANEL     = "#13161e"
CARD      = "#1a1d27"
CARD2     = "#1e2130"
BORDER    = "#252836"
ACCENT    = "#00b894"
ACCENT2   = "#00cec9"
RED       = "#ff1744"
YELLOW    = "#ffd740"
GREEN     = "#00e676"
BLUE      = "#448aff"
TEXT      = "#e8eaf6"
TEXT_DIM  = "#6b7280"
TEXT_MID  = "#9ca3af"

STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "netopt_state.json")
BACKUP_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "backup-rete")

# ─────────────────────────────────────────────
#  ADMIN
# ─────────────────────────────────────────────
def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        return False

def request_admin():
    if not is_admin():
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable,
            f'"{os.path.abspath(__file__)}"', None, 1
        )
        sys.exit()

# ─────────────────────────────────────────────
#  REGISTRY HELPERS
# ─────────────────────────────────────────────
def _reg_write(hive, path, name, value, reg_type=winreg.REG_DWORD):
    try:
        with winreg.CreateKeyEx(hive, path, 0,
                                winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as k:
            winreg.SetValueEx(k, name, 0, reg_type, value)
        return True
    except Exception:
        return False

def _reg_delete(hive, path, name):
    """Elimina un valore. Se chiave/valore non esistono, lo stato voluto
    (valore assente) è già raggiunto: conta come successo."""
    try:
        with winreg.OpenKey(hive, path, 0,
                            winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as k:
            try:
                winreg.DeleteValue(k, name)
            except FileNotFoundError:
                pass
        return True
    except FileNotFoundError:
        return True
    except Exception:
        return False

def _reg_read(hive, path, name):
    """Legge un valore per il backup JSON. Ritorna dict o None se assente."""
    try:
        with winreg.OpenKey(hive, path, 0,
                            winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            value, reg_type = winreg.QueryValueEx(k, name)
        if isinstance(value, bytes):
            value = {"hex": value.hex()}
        elif isinstance(value, (list, tuple)):
            value = list(value)
        return {"value": value, "type": reg_type}
    except FileNotFoundError:
        return None
    except Exception as e:
        return {"error": str(e)}

def _run(cmd):
    """Esegue un comando SOLO come lista di argomenti (niente shell,
    niente injection dal nome adapter). Ritorna (ok, output)."""
    if not isinstance(cmd, (list, tuple)):
        return False, "Comando non valido (richiesta lista argomenti)."
    try:
        kwargs = {}
        if hasattr(subprocess, "CREATE_NO_WINDOW"):
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        result = subprocess.run(list(cmd), shell=False, capture_output=True,
                                text=True, timeout=15, **kwargs)
        return result.returncode == 0, (result.stdout or "") + (result.stderr or "")
    except Exception as e:
        return False, str(e)

def _brief_detail(output, limit=180):
    for line in (output or "").splitlines():
        line = line.strip()
        if line:
            return line[:limit]
    return "nessun dettaglio dal comando"

def _log_result_group(log_fn, desc, results):
    """Log onesto: ✔ solo se TUTTI i risultati sono riusciti."""
    results = list(results)
    ok_count = sum(1 for r in results if r)
    if results and ok_count == len(results):
        log_fn(f"  ✔ {desc}", "ok")
    else:
        log_fn(f"  ⚠ {desc}: {ok_count}/{len(results)} riusciti", "warn")
    return len(results) - ok_count

# ─────────────────────────────────────────────
#  PING
# ─────────────────────────────────────────────
PING_TARGETS = {
    "Cloudflare":   "1.1.1.1",
    "Google DNS":   "8.8.8.8",
    "DNS TIM":      "151.99.125.1",
    "Steam EU":     "155.133.248.40",
    "EA/Origin EU": "159.153.234.1",
    "Riot EU":      "5.42.158.6",
    "Blizzard EU":  "185.60.112.157",
}

def ping_ms(host: str, timeout: float = 2.0) -> Optional[float]:
    try:
        result = subprocess.run(
            ["ping", "-n", "1", "-w", str(int(timeout * 1000)), host],
            capture_output=True, text=True, timeout=timeout + 2
        )
        match = re.search(r'(?:durata|tempo|time)[=<](\d+(?:\.\d+)?)',
                          result.stdout.lower())
        return float(match.group(1)) if match else None
    except Exception:
        return None

def ping_stats(host: str, samples: int = 4):
    """Media/min/max/jitter su più ping. Jitter = variazione media
    assoluta tra ping consecutivi riusciti. None se tutti persi."""
    values = []
    for _ in range(samples):
        ms = ping_ms(host)
        if ms is not None:
            values.append(ms)
    if not values:
        return None
    jitter = 0.0
    if len(values) > 1:
        jitter = sum(abs(b - a) for a, b in zip(values, values[1:])) / (len(values) - 1)
    return {
        "avg": sum(values) / len(values),
        "min": min(values),
        "max": max(values),
        "jitter": jitter,
        "lost": samples - len(values),
        "samples": samples,
    }

# ─────────────────────────────────────────────
#  COSTANTI REGISTRY
# ─────────────────────────────────────────────
TCP_PARAMS  = r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters"
MULTIMEDIA  = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"
SCHED_GAMES = (r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
               r"\Multimedia\SystemProfile\Tasks\Games")

def get_network_adapters():
    adapters = []
    base = r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as k:
            i = 0
            while True:
                try:
                    adapters.append(f"{base}\\{winreg.EnumKey(k, i)}")
                    i += 1
                except OSError:
                    break
    except Exception:
        pass
    return adapters

# ─────────────────────────────────────────────
#  BACKUP REGISTRO / DNS (prima di ogni profilo)
# ─────────────────────────────────────────────
_REGISTRY_VALUES = {
    TCP_PARAMS: ["TcpAckFrequency", "TCPNoDelay", "TcpDelAckTicks",
                 "GlobalMaxTcpWindowSize", "TcpWindowSize", "Tcp1323Opts",
                 "DefaultTTL", "MaxUserPort", "TcpTimedWaitDelay"],
    MULTIMEDIA: ["NetworkThrottlingIndex", "SystemResponsiveness"],
    SCHED_GAMES: ["Affinity", "Background Only", "Priority",
                  "Scheduling Category", "SFIO Priority"],
}
_INTERFACE_VALUES = ["TcpAckFrequency", "TCPNoDelay", "TcpDelAckTicks"]

def _registry_snapshot(adapter):
    snapshot = {}
    for path, names in _REGISTRY_VALUES.items():
        snapshot[path] = {name: _reg_read(winreg.HKEY_LOCAL_MACHINE, path, name)
                          for name in names}
    interfaces = {}
    for path in get_network_adapters():
        interfaces[path] = {name: _reg_read(winreg.HKEY_LOCAL_MACHINE, path, name)
                            for name in _INTERFACE_VALUES}
    snapshot["Interfaces"] = interfaces
    return snapshot

def create_network_backup(adapter, log_fn, profile_label="profilo"):
    """Esporta .reg delle chiavi toccate + JSON valori/DNS/TCP global.

    Ritorna la cartella backup, oppure None se qualcosa fallisce.
    Non modifica nessuna impostazione.
    """
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder = os.path.join(BACKUP_ROOT, f"{stamp}_{profile_label}")
    try:
        os.makedirs(folder, exist_ok=False)
    except FileExistsError:
        folder = os.path.join(
            BACKUP_ROOT,
            f"{stamp}_{datetime.now().strftime('%f')}_{profile_label}")
        try:
            os.makedirs(folder, exist_ok=False)
        except Exception as e:
            log_fn(f"  ⚠ Backup: impossibile creare cartella: {e}", "warn")
            return None
    except Exception as e:
        log_fn(f"  ⚠ Backup: impossibile creare cartella: {e}", "warn")
        return None

    failures = []
    exports = [
        (TCP_PARAMS, "Tcpip_Parameters.reg"),
        (MULTIMEDIA, "Multimedia_SystemProfile.reg"),
    ]
    for path, filename in exports:
        dest = os.path.join(folder, filename)
        ok, output = _run(["reg", "export", f"HKLM\\{path}", dest, "/y"])
        if not ok or not os.path.isfile(dest):
            failures.append(f"{filename}: {_brief_detail(output)}")

    try:
        dns_ok, dns_output = _run(
            ["netsh", "interface", "ip", "show", "dns", f"name={adapter}"])
        tcp_ok, tcp_output = _run(["netsh", "int", "tcp", "show", "global"])
        supp_ok, supp_output = _run(
            ["netsh", "int", "tcp", "show", "supplemental", "template=internet"])
        udp_ok, udp_output = _run(["netsh", "int", "udp", "show", "global"])
        ps_adapter = adapter.replace("'", "''")
        power_ok, power_output = _run([
            "powershell", "-NoProfile", "-Command",
            "Get-NetAdapterPowerManagement -Name '" + ps_adapter +
            "' -ErrorAction SilentlyContinue | Format-List *",
        ])
        data = {
            "app": "Network Optimizer",
            "version": APP_VERSION,
            "created": datetime.now().isoformat(timespec="seconds"),
            "profile_about_to_apply": profile_label,
            "adapter": adapter,
            "registry": _registry_snapshot(adapter),
            "dns_show_ok": dns_ok,
            "dns_show_output": dns_output,
            "tcp_global_show_ok": tcp_ok,
            "tcp_global_show_output": tcp_output,
            "tcp_supplemental_internet_show_ok": supp_ok,
            "tcp_supplemental_internet_show_output": supp_output,
            "udp_global_show_ok": udp_ok,
            "udp_global_show_output": udp_output,
            "adapter_power_management_ok": power_ok,
            "adapter_power_management_output": power_output,
            "reg_files": [name for _path, name in exports],
            "note": ("Default Windows 11 applica valori standard, non è un "
                     "ripristino esatto: per tornare ai valori precedenti "
                     "usa i file .reg di questa cartella."),
        }
        with open(os.path.join(folder, "valori-prima.json"), "w",
                  encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        failures.append(f"valori-prima.json: {e}")

    if failures:
        log_fn("  ⚠ Backup registro NON completo:", "warn")
        for failure in failures:
            log_fn(f"      {failure}", "warn")
        log_fn(f"  ⚠ Cartella backup parziale: {folder}", "warn")
        return None
    log_fn(f"  ✔ Backup registro creato: {folder}", "ok")
    return folder

# ─────────────────────────────────────────────
#  NOMI ADAPTER REALI
# ─────────────────────────────────────────────
def parse_netsh_interfaces(output):
    """Estrae i nomi interfaccia da `netsh interface show interface`
    (funziona con intestazioni localizzate: salta fino alla riga ---)."""
    names = []
    in_table = False
    for line in (output or "").splitlines():
        stripped = line.strip()
        if set(stripped) == {"-"} and len(stripped) >= 10:
            in_table = True
            continue
        if not in_table or not stripped:
            continue
        parts = stripped.split(None, 3)
        if len(parts) == 4:
            name = parts[3].strip()
            if name and name not in names:
                names.append(name)
    return names

def get_adapter_names():
    """Nomi adapter reali: prima PowerShell Get-NetAdapter,
    poi netsh, infine fallback Ethernet/Wi-Fi."""
    ok, output = _run([
        "powershell", "-NoProfile", "-Command",
        "Get-NetAdapter -ErrorAction SilentlyContinue | "
        "Select-Object -ExpandProperty Name",
    ])
    if ok:
        names = []
        for line in output.splitlines():
            name = line.strip()
            if name and name not in names:
                names.append(name)
        if names:
            return names
    ok, output = _run(["netsh", "interface", "show", "interface"])
    if ok:
        names = parse_netsh_interfaces(output)
        if names:
            return names
    return ["Ethernet", "Wi-Fi"]

# ─────────────────────────────────────────────
#  STATO
# ─────────────────────────────────────────────
def save_state(profile: str):
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({"profile": profile}, f)
    except Exception:
        pass

def load_state() -> str:
    try:
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return normalize_profile(json.load(f).get("profile", "unknown"))
    except Exception:
        pass
    return "unknown"

# ─────────────────────────────────────────────
#  PROFILI WINDOWS 11 MODERNI (TIM FTTH 1 Gbps)
# ─────────────────────────────────────────────
_LEGACY_TCP_VALUES = [
    "GlobalMaxTcpWindowSize", "TcpWindowSize",
    "DefaultTTL", "MaxUserPort", "TcpTimedWaitDelay",
]
# Tcp1323Opts: bit0=window scaling, bit1=timestamps. Con timestamps
# enabled Windows lo ricrea (visto 2 in uso reale); 2/3 sono coerenti,
# assente è accettabile prima del riavvio. Non va cancellato.

# Profili v1.3.3 (valori invariati da v1.3.0). Fibra conserva esattamente i valori efficaci v1.2.2.
# FTTC è intermedio; Wi-Fi privilegia stabilità e valori default dove
# i tweak aggressivi da Ethernet possono aumentare jitter/airtime.
PROFILES = {
    "fibra": {
        "label": "Fibra FTTH 1 Gbps Ethernet", "emoji": "🚀", "color": ACCENT,
        "subtitle": "FTTH via cavo — latenza minima, fibra fino a 1 Gbps",
        "who": "Fibra ottica FTTH fino a 1 Gbps collegata via Ethernet",
        "nagle_off": True, "initial_rto": 1000, "min_rto": 300,
        "delayed_ack": 40, "rsc": "disabled", "uro": "disabled",
        "uso": "enabled", "ecn": "disabled", "timestamps": "enabled",
        "fastopen": "enabled", "fastopenfallback": "enabled",
        "hystart": "enabled", "prr": "enabled",
        "pacing": "initialwindow", "rss": "enabled",
        "system_responsiveness": 0, "qos": "high",
        "selective_suspend": False, "dns_cloudflare": True,
    },
    "fibra25": {
        "label": "Fibra FTTH 2,5 Gbps Ethernet", "emoji": "⚡",
        "color": "#69f0ae",
        "subtitle": "FTTH 2,5 Gbps via cavo — latenza + throughput/CPU",
        "who": "Fibra ottica FTTH 2,5 Gbps con adapter/scheda 2.5GbE via Ethernet",
        "nagle_off": True, "initial_rto": 1000, "min_rto": 300,
        "delayed_ack": 40, "rsc": "enabled", "uro": "enabled",
        "uso": "enabled", "ecn": "disabled", "timestamps": "enabled",
        "fastopen": "enabled", "fastopenfallback": "enabled",
        "hystart": "enabled", "prr": "enabled",
        "pacing": "initialwindow", "rss": "enabled",
        "system_responsiveness": 0, "qos": "high",
        "selective_suspend": False, "dns_cloudflare": True,
    },
    "fttc": {
        "label": "FTTC/VDSL Ethernet", "emoji": "🛣️", "color": "#ffb74d",
        "subtitle": "Linea rame via cavo — valori intermedi e prudenti",
        "who": "FTTC/VDSL collegata via Ethernet",
        "nagle_off": True, "initial_rto": 2000, "min_rto": 400,
        "delayed_ack": 40, "rsc": "disabled", "uro": "disabled",
        "uso": "enabled", "ecn": "disabled", "timestamps": "enabled",
        "fastopen": "enabled", "fastopenfallback": "enabled",
        "hystart": "enabled", "prr": "enabled",
        "pacing": "initialwindow", "rss": "enabled",
        "system_responsiveness": 10, "qos": "high",
        "selective_suspend": False, "dns_cloudflare": True,
    },
    "wifi": {
        "label": "Wi-Fi Gaming", "emoji": "📶", "color": "#ba68c8",
        "subtitle": "Stabilità prima di tutto — per multiplayer meglio Ethernet",
        "who": "PC collegato in Wi-Fi (5/6 GHz, segnale buono)",
        "nagle_off": False, "initial_rto": 3000, "min_rto": 500,
        "delayed_ack": 40, "rsc": "default", "uro": "default",
        "uso": "default", "ecn": "default", "timestamps": "default",
        "fastopen": "default", "fastopenfallback": "default",
        "hystart": "enabled", "prr": "enabled",
        "pacing": "default", "rss": "default",
        "system_responsiveness": 10, "qos": "high",
        "selective_suspend": True, "dns_cloudflare": True,
    },
    "default": {
        "label": "Default Windows 11", "emoji": "🪟", "color": BLUE,
        "subtitle": "Valori standard Windows 11 (non ripristino esatto originale)",
        "who": "Ripristino standard Windows 11",
        "nagle_off": False, "initial_rto": 3000, "min_rto": 300,
        "delayed_ack": 40, "rsc": "default", "uro": "default",
        "uso": "default", "ecn": "default", "timestamps": "default",
        "fastopen": "default", "fastopenfallback": "default",
        "hystart": "default", "prr": "default",
        "pacing": "default", "rss": "default",
        "system_responsiveness": 20, "qos": "medium",
        "selective_suspend": True, "dns_cloudflare": False,
    },
}
PROFILE_ORDER = ("fibra", "fibra25", "fttc", "wifi", "default")

def normalize_profile(profile):
    """Compatibilità stato v1.2.x: gaming == Fibra FTTH Ethernet."""
    if profile == "gaming":
        return "fibra"
    return profile if profile in PROFILES else "unknown"

def _prepare_backup(adapter, log_fn, profile_label, backup_dir,
                    allow_without_backup):
    """True se si può procedere (backup ok o scelta esplicita senza)."""
    if backup_dir:
        log_fn(f"  ✔ Backup registro già creato: {backup_dir}", "ok")
        return True
    created = create_network_backup(adapter, log_fn, profile_label)
    if created:
        return True
    if allow_without_backup:
        log_fn("  ⚠ Procedo SENZA backup completo, come scelto dall'utente.", "warn")
        return True
    log_fn("  ✖ Operazione annullata: backup non riuscito, nessuna modifica applicata.", "err")
    return False

def _run_commands(log_fn, commands, optional=False):
    """Esegue comandi lista; log onesto. Ritorna numero fallimenti
    (0 se optional: avvisa ma non conta come errore del profilo)."""
    failures = 0
    for cmd, desc in commands:
        ok, output = _run(cmd)
        if ok:
            log_fn(f"  ✔ {desc}", "ok")
        elif optional:
            log_fn(f"  ⚠ {desc}: non supportato su questo Windows/adapter "
                   f"({_brief_detail(output)})", "warn")
        else:
            failures += 1
            log_fn(f"  ⚠ {desc}: {_brief_detail(output)}", "warn")
    return failures

def _delete_legacy_tcp_values(log_fn, profile="fibra"):
    """Rimuove solo legacy veri; Tcp1323Opts resta se coerente.

    Con timestamps enabled (Fibra/FTTC) Windows ricrea Tcp1323Opts=2
    (o 3 con scaling): cancellarlo creava un falso avviso in verifica.
    """
    results = [_reg_delete(winreg.HKEY_LOCAL_MACHINE, TCP_PARAMS, name)
               for name in _LEGACY_TCP_VALUES]
    return _log_result_group(
        log_fn,
        "Pulizia valori legacy ignorati da Win11 "
        "(TCP Window/TTL/MaxUserPort/TcpTimedWaitDelay; "
        "Tcp1323Opts conservato per timestamps/scaling)",
        results)

def _supplemental_current_values(runner=None):
    """Valori template Internet leggibili, per non forzare set non supportati."""
    runner = runner or _run
    values = {}
    try:
        values.update(_powershell_verification_values("", runner))
    except Exception:
        pass
    ok, output = runner(["netsh", "int", "tcp", "show", "supplemental",
                         "template=internet"])
    supp = parse_key_value_output(output if ok else "")
    rack = _find_parsed_value(supp, ["rack"])
    if rack is not None:
        values["Rack"] = rack
    return values

def _supplemental_already_correct(profile, runner=None):
    cfg = PROFILES.get(profile or "fibra", PROFILES["fibra"])
    values = _supplemental_current_values(runner)
    expected = {
        "CongestionProvider": "cubic",
        "DelayedAckTimeout": str(cfg["delayed_ack"]),
        "DelayedAckFrequency": "2",
        "MinRto": str(cfg["min_rto"]),
        "InitialCongestionWindow": "10",
        "CwndRestart": "disabled",
        "Rack": "enabled",
    }
    readable = {k: v for k, v in values.items()
                if k in expected and v is not None and str(v).strip() != ""}
    if len(readable) < 4:
        return False, values
    for key, found in readable.items():
        exp = expected[key]
        if exp.isdigit():
            m = re.search(r"\d+", str(found))
            found_norm = m.group(0) if m else str(found)
        else:
            found_norm = _normalize_setting_value(found)
        if found_norm != exp:
            return False, values
    # CUBIC/RACK/DelayedAck/MinRTO sono il nucleo verificato.
    core = ("CongestionProvider", "Rack", "DelayedAckTimeout", "MinRto")
    return all(k in readable for k in core), values

def _apply_supplemental_internet(profile, log_fn, runner=None):
    """Template Internet senza falso ⚠ se già corretto/non supportato.

    Su alcuni Win11 `netsh set supplemental` risponde "richiesta non
    supportata" anche con valori già giusti: in quel caso salta il set
    e logga ℹ. Altrimenti prova Set-NetTCPSetting (supportato) e solo
    dopo il vecchio netsh; fallimento vero = 1 avviso onesto.
    """
    runner = runner or _run
    cfg = PROFILES.get(profile or "fibra", PROFILES["fibra"])
    desc = ("Template TCP Internet: CUBIC, RACK + Tail Loss Probe, "
            f"Delayed ACK {cfg['delayed_ack']} ms, MinRTO {cfg['min_rto']}")
    already, _values = _supplemental_already_correct(profile, runner)
    if already:
        log_fn(f"  ℹ {desc}: valori già corretti, "
               "set supplemental non necessario.", "info")
        return 0
    ps_cmd = (
        "Set-NetTCPSetting -SettingName Internet "
        "-CongestionProvider CUBIC "
        f"-DelayedAckTimeoutMs {cfg['delayed_ack']} "
        "-DelayedAckFrequency 2 "
        f"-MinRtoMs {cfg['min_rto']} "
        "-InitialCongestionWindowMss 10 "
        "-CwndRestart Disabled -ErrorAction Stop")
    ok, output = runner(["powershell", "-NoProfile", "-Command", ps_cmd])
    if ok:
        log_fn(f"  ✔ {desc} (Set-NetTCPSetting)", "ok")
        return 0
    cmd, _desc = _supplemental_internet_command(profile)
    ok2, output2 = runner(cmd)
    if ok2:
        log_fn(f"  ✔ {desc}", "ok")
        return 0
    # Se dopo i tentativi i valori risultano corretti, non è un errore.
    already, _values = _supplemental_already_correct(profile, runner)
    if already:
        log_fn(f"  ℹ {desc}: set non supportato, "
               "ma valori già corretti.", "info")
        return 0
    log_fn(f"  ⚠ {desc}: {_brief_detail(output2 or output)}", "warn")
    return 1

def _supplemental_internet_command(profile=None):
    # Template Internet moderno: CUBIC + recupero perdita RACK/TLP.
    # MinRTO/Delayed ACK cambiano con prudenza secondo il profilo.
    cfg = PROFILES.get(profile or "fibra", PROFILES["fibra"])
    return (["netsh", "int", "tcp", "set", "supplemental",
             "template=internet", f"minrto={cfg['min_rto']}", "icw=10",
             "congestionprovider=cubic", "enablecwndrestart=disabled",
             f"delayedacktimeout={cfg['delayed_ack']}",
             "delayedackfrequency=2",
             "rack=enabled", "taillossprobe=enabled"],
            "Template TCP Internet: CUBIC, RACK + Tail Loss Probe, "
            f"Delayed ACK {cfg['delayed_ack']} ms, MinRTO {cfg['min_rto']}")

def _set_selective_suspend(adapter, enabled, log_fn):
    """Selective Suspend OFF in Gaming (adapter sempre pronto, Ethernet),
    ON in Default. -NoRestart: niente disconnessione immediata, effetto
    completo dopo riavvio adapter/PC. Opzionale se non supportato."""
    cmdlet = ("Enable-NetAdapterPowerManagement" if enabled
              else "Disable-NetAdapterPowerManagement")
    ps_adapter = adapter.replace("'", "''")
    desc = (f"Selective Suspend + D0 Packet Coalescing "
            f"{'ON (default)' if enabled else 'OFF'} su {adapter}")
    return _run_commands(log_fn, [(
        ["powershell", "-NoProfile", "-Command",
         f"{cmdlet} -Name '{ps_adapter}' -SelectiveSuspend "
         "-D0PacketCoalescing -NoRestart -ErrorAction Stop"],
        desc)], optional=True)

def _apply_qos(log_fn, profile="fibra"):
    # Compatibilità: True/False delle vecchie chiamate.
    if profile is True:
        profile = "fibra"
    elif profile is False:
        profile = "default"
    cfg = PROFILES[profile]
    high = cfg["qos"] == "high"
    throttling = 0xFFFFFFFF if high else 10
    responsiveness = cfg["system_responsiveness"]
    results = [
        _reg_write(winreg.HKEY_LOCAL_MACHINE, MULTIMEDIA,
                   "NetworkThrottlingIndex", throttling),
        _reg_write(winreg.HKEY_LOCAL_MACHINE, MULTIMEDIA,
                   "SystemResponsiveness", responsiveness),
    ]
    values = [("Affinity", winreg.REG_DWORD, 0),
              ("Background Only", winreg.REG_SZ, "False" if high else "True"),
              ("Priority", winreg.REG_DWORD, 6 if high else 2),
              ("Scheduling Category", winreg.REG_SZ, "High" if high else "Medium"),
              ("SFIO Priority", winreg.REG_SZ, "High" if high else "Normal")]
    desc = (f"Network Throttling {'OFF' if high else 'ON'}  |  "
            f"SystemResponsiveness {responsiveness}  |  "
            f"QoS Games {'High' if high else 'Medium'}")
    try:
        with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, SCHED_GAMES, 0,
                                winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as k:
            for name, reg_type, value in values:
                try:
                    winreg.SetValueEx(k, name, 0, reg_type, value)
                    results.append(True)
                except Exception:
                    results.append(False)
    except Exception as e:
        results.append(False)
        log_fn(f"  ⚠ QoS Games: {e}", "warn")
    return _log_result_group(log_fn, desc, results)

def apply_profile(profile, adapter: str, log_fn, backup_dir=None,
                  allow_without_backup=False):
    """Applica un profilo v1.3.3 con backup, log onesto e stato salvato."""
    profile = normalize_profile(profile)
    if profile == "unknown":
        log_fn("✖ Profilo sconosciuto: nessuna modifica applicata.", "err")
        return False
    cfg = PROFILES[profile]
    log_fn(f"── Profilo {cfg['label']} ──", "info")
    log_fn(f"  Per: {cfg['who']}. Scegli il profilo giusto per la linea; "
           "per multiplayer Ethernet resta preferito.", "dim")
    if profile == "default":
        log_fn("  Nota: applica valori standard Windows, non è un ripristino "
               "esatto dei valori originali. Per quelli usa il backup .reg.", "warn")
    if not _prepare_backup(adapter, log_fn, profile, backup_dir,
                           allow_without_backup):
        return False
    failures = 0

    # Nagle: OFF Fibra/FTTC; ON/default Wi-Fi e Default (in Wi-Fi molti
    # pacchetti minuscoli consumano airtime e possono aumentare jitter).
    results = []
    complete_count = 0
    for path in get_network_adapters():
        if cfg["nagle_off"]:
            r = [_reg_write(winreg.HKEY_LOCAL_MACHINE, path, "TcpAckFrequency", 1),
                 _reg_write(winreg.HKEY_LOCAL_MACHINE, path, "TCPNoDelay", 1),
                 _reg_write(winreg.HKEY_LOCAL_MACHINE, path, "TcpDelAckTicks", 0)]
        else:
            r = [_reg_delete(winreg.HKEY_LOCAL_MACHINE, path, name)
                 for name in _INTERFACE_VALUES]
        results.extend(r)
        complete_count += 1 if all(r) else 0
    if cfg["nagle_off"]:
        results.extend([
            _reg_write(winreg.HKEY_LOCAL_MACHINE, TCP_PARAMS, "TcpAckFrequency", 1),
            _reg_write(winreg.HKEY_LOCAL_MACHINE, TCP_PARAMS, "TCPNoDelay", 1),
            _reg_write(winreg.HKEY_LOCAL_MACHINE, TCP_PARAMS, "TcpDelAckTicks", 0),
        ])
        nagle_desc = f"Nagle Algorithm OFF  ({complete_count} adapter completi)"
    else:
        results.extend([
            _reg_delete(winreg.HKEY_LOCAL_MACHINE, TCP_PARAMS, name)
            for name in _INTERFACE_VALUES])
        nagle_desc = "Nagle Algorithm → ON/default Windows"
    failures += _log_result_group(log_fn, nagle_desc, results)
    failures += _delete_legacy_tcp_values(log_fn, profile)

    failures += _run_commands(log_fn, [
        (["netsh", "int", "tcp", "set", "global", "autotuninglevel=normal"],
         "Auto-Tuning = normal"),
        (["netsh", "int", "tcp", "set", "global", f"rss={cfg['rss']}"],
         f"RSS = {cfg['rss']}"),
        (["netsh", "int", "tcp", "set", "global",
          f"ecncapability={cfg['ecn']}"], f"ECN = {cfg['ecn']}"),
        (["netsh", "int", "tcp", "set", "global",
          f"timestamps={cfg['timestamps']}"],
         f"Timestamps = {cfg['timestamps']}"),
        (["netsh", "int", "tcp", "set", "global",
          f"initialrto={cfg['initial_rto']}"],
         f"Initial RTO = {cfg['initial_rto']} ms"),
        (["netsh", "int", "tcp", "set", "global", f"rsc={cfg['rsc']}"],
         f"RSC = {cfg['rsc']}"),
        (["netsh", "int", "tcp", "set", "global",
          "nonsackrttresiliency=" +
          ("disabled" if profile in ("fibra", "fibra25", "fttc") else "default")],
         "Non-SACK RTT Resiliency = " +
         ("disabled" if profile in ("fibra", "fibra25", "fttc") else "default")),
        (["netsh", "int", "tcp", "set", "global",
          f"fastopen={cfg['fastopen']}"], f"TCP Fast Open = {cfg['fastopen']}"),
        (["netsh", "int", "tcp", "set", "global",
          f"fastopenfallback={cfg['fastopenfallback']}"],
         f"TCP Fast Open Fallback = {cfg['fastopenfallback']}"),
        (["netsh", "int", "tcp", "set", "global",
          f"hystart={cfg['hystart']}"], f"HyStart = {cfg['hystart']}"),
        (["netsh", "int", "tcp", "set", "global", f"prr={cfg['prr']}"],
         f"Proportional Rate Reduction = {cfg['prr']}"),
        (["netsh", "int", "tcp", "set", "global",
          f"pacingprofile={cfg['pacing']}"], f"Pacing = {cfg['pacing']}"),
    ])
    failures += _apply_supplemental_internet(profile, log_fn)

    _run_commands(log_fn, [
        (["netsh", "int", "udp", "set", "global", f"uro={cfg['uro']}"],
         f"UDP URO = {cfg['uro']}"),
        (["netsh", "int", "udp", "set", "global", f"uso={cfg['uso']}"],
         f"UDP USO = {cfg['uso']} (se supportato)"),
    ], optional=True)

    failures += _apply_qos(log_fn, profile)
    _set_selective_suspend(adapter, enabled=cfg["selective_suspend"],
                           log_fn=log_fn)

    if cfg["dns_cloudflare"]:
        dns_commands = [
            (["netsh", "interface", "ip", "set", "dns", f"name={adapter}",
              "static", "1.1.1.1"], "DNS primario Cloudflare 1.1.1.1"),
            (["netsh", "interface", "ip", "add", "dns", f"name={adapter}",
              "1.0.0.1", "index=2"], "DNS secondario Cloudflare 1.0.0.1"),
            (["ipconfig", "/flushdns"], "Flush DNS"),
        ]
    else:
        dns_commands = [
            (["netsh", "interface", "ip", "set", "dns", f"name={adapter}",
              "dhcp"], "DNS → Automatico DHCP (router/ISP)"),
            (["ipconfig", "/flushdns"], "Flush DNS"),
        ]
    failures += _run_commands(log_fn, dns_commands)
    save_state(profile)
    if failures:
        log_fn(f"\n⚠  Profilo {cfg['label']} applicato con {failures} avvisi "
               "(vedi sopra). Riavvia il PC per completare.", "warn")
    else:
        log_fn(f"\n✔  Profilo {cfg['label']} applicato! "
               "Riavvia il PC per completare.", "ok")
    return True


def apply_gaming_profile(adapter: str, log_fn, backup_dir=None,
                         allow_without_backup=False):
    """Compatibilità v1.2.x: Gaming == Fibra FTTH Ethernet."""
    return apply_profile("fibra", adapter, log_fn, backup_dir,
                         allow_without_backup)


def apply_default_profile(adapter: str, log_fn, backup_dir=None,
                          allow_without_backup=False):
    return apply_profile("default", adapter, log_fn, backup_dir,
                         allow_without_backup)


# ─────────────────────────────────────────────
#  VERIFICA TWEAK GAMING (SOLA LETTURA)
# ─────────────────────────────────────────────
def _normalize_text(value):
    """Minuscole senza accenti, per parser netsh italiano/inglese."""
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text.strip().lower())


def _normalize_setting_value(value):
    text = _normalize_text(value)
    replacements = {
        "abilitato": "enabled", "abilitata": "enabled",
        "disabilitato": "disabled", "disabilitata": "disabled",
        "predefinito": "default", "predefinita": "default",
        "normale": "normal", "initial window": "initialwindow",
        "finestra iniziale": "initialwindow",
        "non supportato": "unsupported", "non supportata": "unsupported",
        "unsupported": "unsupported", "not supported": "unsupported",
        "vero": "true", "falso": "false", "allowed": "enabled",
        "attivato": "enabled", "attivata": "enabled",
        "disattivato": "disabled", "disattivata": "disabled",
        "initialcwnd": "initialwindow", "initial cwnd": "initialwindow",
    }
    return replacements.get(text, text)


def parse_key_value_output(output):
    """Estrae righe 'Etichetta : valore' da netsh/PowerShell.

    Le etichette sono normalizzate senza accenti; in caso di duplicati
    resta il primo valore, come nelle sezioni principali di netsh.
    """
    values = {}
    for line in (output or "").splitlines():
        if ":" not in line:
            continue
        label, value = line.split(":", 1)
        label = _normalize_text(label)
        value = value.strip()
        if label and value and label not in values:
            values[label] = value
    return values


def _find_parsed_value(parsed, aliases):
    """Cerca etichette esatte o contenute, italiano e inglese.

    Ignora punteggiatura/trattini/parentesi: le etichette netsh italiane
    variano per build (es. "Profilo di pacing", "(msec)", "lato-ricezione").
    """
    def canon(value):
        return re.sub(r"[^a-z0-9]+", " ", _normalize_text(value)).strip()
    canonical = {canon(label): value for label, value in parsed.items()}
    normalized_aliases = [canon(a) for a in aliases]
    for alias in normalized_aliases:
        if alias in canonical:
            return canonical[alias]
    for alias in normalized_aliases:
        for label, value in canonical.items():
            if alias and alias in label:
                return value
    return None


def _first_value(*values):
    for value in values:
        if value is not None and str(value).strip() != "":
            return value
    return None


def _parse_json_object(output):
    """Estrae il primo oggetto JSON da output PowerShell."""
    text = output or ""
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        return {}
    try:
        data = json.loads(text[start:end + 1])
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _powershell_verification_values(adapter, runner):
    """Valori strutturati indipendenti dalla lingua di Windows.

    Sola lettura: Get-NetTCPSetting (template Internet),
    Get-NetOffloadGlobalSetting e, come fallback adapter,
    Get-NetAdapterRsc/Rss/Uro/Uso se presenti. Ritorna dict canonico;
    chiavi assenti = fallback netsh IT/EN nel chiamante.
    """
    ps_adapter = str(adapter).replace("'", "''")
    script = (
        "$ErrorActionPreference='SilentlyContinue';"
        "function V($o,$names){if($null -eq $o){return $null};"
        "foreach($n in $names){$p=$o.PSObject.Properties[$n];"
        "if($null -ne $p -and $null -ne $p.Value -and [string]$p.Value -ne '')"
        "{return [string]$p.Value}};return $null};"
        "function BoolState($o){if($null -eq $o){return $null};"
        "$s4=V $o @('IPv4Supported');$s6=V $o @('IPv6Supported');"
        "if($s4 -eq 'False' -and $s6 -eq 'False'){return 'Unsupported'};"
        "$e4=V $o @('IPv4Enabled','Enabled');$e6=V $o @('IPv6Enabled');"
        "if($e4 -eq 'True' -or $e6 -eq 'True'){return 'Enabled'};"
        "if($e4 -eq 'False' -or $e6 -eq 'False'){return 'Disabled'};"
        "return $null};"
        "$o=[ordered]@{};"
        "$t=Get-NetTCPSetting -SettingName Internet -ErrorAction SilentlyContinue;"
        "if($null -eq $t){$t=Get-NetTCPSetting -SettingName InternetCustom "
        "-ErrorAction SilentlyContinue};"
        "$o.AutoTuning=V $t @('AutoTuningLevelLocal','AutoTuningLevel');"
        "$o.ECN=V $t @('EcnCapability');"
        "$o.Timestamps=V $t @('Timestamps','Timestamp');"
        "$o.InitialRto=V $t @('InitialRto','InitialRtoMs','InitialRTO');"
        "$o.NonSack=V $t @('NonSackRttResiliency','NonSackRTTResiliency');"
        "$o.CongestionProvider=V $t @('CongestionProvider');"
        "$o.DelayedAckTimeout=V $t @('DelayedAckTimeout','DelayedAckTimeoutMs');"
        "$o.DelayedAckFrequency=V $t @('DelayedAckFrequency');"
        "$o.MinRto=V $t @('MinRto','MinRtoMs','MinimumRto');"
        "$o.InitialCongestionWindow=V $t "
        "@('InitialCongestionWindow','InitialCongestionWindowMss');"
        "$o.CwndRestart=V $t @('CwndRestart','CongestionWindowRestart');"
        "$o.PacingProfile=V $t @('PacingProfile','Pacing');"
        "$g=Get-NetOffloadGlobalSetting -ErrorAction SilentlyContinue;"
        "$o.RSS=V $g @('ReceiveSideScaling');"
        "$o.RSC=V $g @('ReceiveSegmentCoalescing');"
        f"$name='{ps_adapter}';"
        "if(Get-Command Get-NetAdapterRsc -ErrorAction SilentlyContinue)"
        "{$o.AdapterRSC=BoolState (Get-NetAdapterRsc -Name $name "
        "-ErrorAction SilentlyContinue)};"
        "if(Get-Command Get-NetAdapterRss -ErrorAction SilentlyContinue)"
        "{$r=Get-NetAdapterRss -Name $name -ErrorAction SilentlyContinue;"
        "$o.AdapterRSS=V $r @('Enabled')};"
        "if(Get-Command Get-NetAdapterUro -ErrorAction SilentlyContinue)"
        "{$o.AdapterURO=BoolState (Get-NetAdapterUro -Name $name "
        "-ErrorAction SilentlyContinue)};"
        "if(Get-Command Get-NetAdapterUso -ErrorAction SilentlyContinue)"
        "{$o.AdapterUSO=BoolState (Get-NetAdapterUso -Name $name "
        "-ErrorAction SilentlyContinue)};"
        "$o | ConvertTo-Json -Compress"
    )
    ok, output = runner(["powershell", "-NoProfile", "-Command", script])
    if not ok:
        return {}
    values = _parse_json_object(output)
    # BoolState/adapter RSS possono arrivare come True/False.
    for key in ("AdapterRSS",):
        if str(values.get(key)).lower() == "true":
            values[key] = "Enabled"
        elif str(values.get(key)).lower() == "false":
            values[key] = "Disabled"
    if str(values.get("CwndRestart")).lower() == "true":
        values["CwndRestart"] = "Enabled"
    elif str(values.get("CwndRestart")).lower() == "false":
        values["CwndRestart"] = "Disabled"
    return {k: v for k, v in values.items()
            if v is not None and str(v).strip() != ""}


def parse_dns_servers(output):
    """Ritorna (server DNS, statico?) da netsh show dns IT/EN."""
    text = output or ""
    servers = []
    for ip in re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", text):
        if ip not in servers:
            servers.append(ip)
    normalized = _normalize_text(text)
    static_markers = (
        "statically configured dns", "server dns configurati staticamente",
        "dns configurati staticamente", "configurati staticamente",
        "configurazione statica", "statically configured",
        "dns statici", "server dns statici",
    )
    dhcp_markers = (
        "configured through dhcp", "configurati tramite dhcp",
        "configurato tramite dhcp",
    )
    is_static = any(marker in normalized for marker in static_markers)
    if re.search(r"dns[^\n]{0,60}static|static[^\n]{0,60}dns", normalized):
        is_static = True
    if any(marker in normalized for marker in dhcp_markers):
        is_static = False
    # netsh IT/EN: DHCP enabled/abilitato No = DNS statico.
    if re.search(r"dhcp[^:\n]*:\s*(no|false)\b", normalized):
        is_static = True
    return servers, is_static


def _make_check(name, expected, found, status, default_match=False,
                optional=False):
    return {
        "name": name,
        "expected": str(expected),
        "found": "non leggibile" if found is None else str(found),
        "status": status,  # ok / warn / info
        "default_match": bool(default_match),
        "optional": bool(optional),
    }


def _setting_check(name, expected, found, default_values=(), optional=False):
    """Confronto normalizzato; assente/non supportato = info se optional."""
    if found is None:
        return _make_check(name, expected, None, "info", optional=optional)
    found_norm = _normalize_setting_value(found)
    expected_values = expected if isinstance(expected, (list, tuple)) else (expected,)
    expected_norms = {_normalize_setting_value(v) for v in expected_values}
    default_match = found_norm in {
        _normalize_setting_value(v) for v in default_values}
    if found_norm in expected_norms:
        status = "ok"
    elif optional and found_norm in ("unsupported", "not supported"):
        status = "info"
    else:
        status = "warn"
    expected_label = " / ".join(str(v) for v in expected_values)
    return _make_check(name, expected_label, found, status,
                       default_match=default_match, optional=optional)


def _registry_value(reg_reader, path, name):
    """(valore, presente, errore) usando il formato di _reg_read."""
    result = reg_reader(winreg.HKEY_LOCAL_MACHINE, path, name)
    if result is None:
        return None, False, None
    if isinstance(result, dict) and "error" in result:
        return None, False, result["error"]
    if isinstance(result, dict) and "value" in result:
        return result["value"], True, None
    return result, True, None


def _registry_check(name, expected, path, value_name, reg_reader,
                    default_values=(), absent_is_default=False):
    value, present, error = _registry_value(reg_reader, path, value_name)
    if error:
        return _make_check(name, expected, f"errore lettura: {error}", "info")
    if not present:
        return _make_check(name, expected, "assente", "warn",
                           default_match=absent_is_default)
    found_norm = _normalize_setting_value(value)
    expected_norm = _normalize_setting_value(expected)
    # 0xFFFFFFFF può essere letto come -1 da alcune API/registry.
    equivalent = (
        (expected_norm == "4294967295" and found_norm == "-1") or
        (expected_norm == "-1" and found_norm == "4294967295"))
    status = "ok" if found_norm == expected_norm or equivalent else "warn"
    default_match = found_norm in {
        _normalize_setting_value(v) for v in default_values}
    return _make_check(name, expected, value, status,
                       default_match=default_match)


def _nagle_values(reg_reader, path):
    values = {}
    errors = []
    for name in _INTERFACE_VALUES:
        value, present, error = _registry_value(reg_reader, path, name)
        values[name] = value if present else None
        if error:
            errors.append(error)
    complete = (values["TcpAckFrequency"] == 1 and
                values["TCPNoDelay"] == 1 and
                values["TcpDelAckTicks"] == 0)
    absent = all(value is None for value in values.values())
    found = ", ".join(
        f"{name}={'assente' if values[name] is None else values[name]}"
        for name in _INTERFACE_VALUES)
    return complete, absent, found, errors


def _dns_adapter_state(adapter, runner):
    """(servers, is_static|None) via PowerShell, fallback netsh.

    Get-DnsClientServerAddress dà gli IP reali; Get-NetIPInterface
    Dhcp Enabled/Disabled dice la sorgente. Se la sorgente resta
    incerta ritorna None: gli IP corretti bastano per ✔ Cloudflare.
    """
    ps_adapter = str(adapter).replace("'", "''")
    script = (
        "$ErrorActionPreference='SilentlyContinue';"
        f"$name='{ps_adapter}';"
        "$dns=Get-DnsClientServerAddress -InterfaceAlias $name "
        "-AddressFamily IPv4 -ErrorAction SilentlyContinue;"
        "$ip=Get-NetIPInterface -InterfaceAlias $name "
        "-AddressFamily IPv4 -ErrorAction SilentlyContinue | "
        "Select-Object -First 1;"
        "[ordered]@{Servers=@($dns.ServerAddresses);"
        "Dhcp=[string]$ip.Dhcp} | ConvertTo-Json -Compress")
    ok, output = runner(["powershell", "-NoProfile", "-Command", script])
    if ok:
        data = _parse_json_object(output)
        servers = data.get("Servers") or []
        if isinstance(servers, str):
            servers = [servers]
        servers = [str(x) for x in servers if x]
        dhcp = _normalize_text(data.get("Dhcp"))
        if servers:
            if dhcp in ("disabled", "disabilitato"):
                return servers, True
            if dhcp in ("enabled", "abilitato"):
                return servers, False
            return servers, None
    dns_ok, dns_output = runner([
        "netsh", "interface", "ip", "show", "dns", f"name={adapter}"])
    if not dns_ok:
        return [], None
    servers, is_static = parse_dns_servers(dns_output)
    # parse_dns_servers non distingue incerto: se nessun marker DHCP
    # esplicito e IP presenti, sorgente incerta (None), non DHCP certo.
    normalized = _normalize_text(dns_output)
    dhcp_explicit = any(m in normalized for m in (
        "configured through dhcp", "configurati tramite dhcp",
        "configurato tramite dhcp"))
    if servers and not is_static and not dhcp_explicit:
        return servers, None
    return servers, is_static


def verify_profile_tweaks(adapter, profile="fibra", runner=None,
                          reg_reader=None, adapter_paths_provider=None):
    """Controllo COMPLETAMENTE in sola lettura per un profilo v1.3.3.

    Usa solo comandi show/Get-* e letture registro. Non crea backup,
    non modifica valori e non richiede riavvio.
    """
    profile = normalize_profile(profile)
    if profile == "unknown":
        profile = "fibra"
    cfg = PROFILES[profile]
    runner = runner or _run
    reg_reader = reg_reader or _reg_read
    adapter_paths_provider = adapter_paths_provider or get_network_adapters
    checks = []

    # Nagle: adapter selezionato tramite GUID, più riepilogo tutti.
    ps_adapter = str(adapter).replace("'", "''")
    guid_ok, guid_output = runner([
        "powershell", "-NoProfile", "-Command",
        "Get-NetAdapter -Name '" + ps_adapter +
        "' -ErrorAction SilentlyContinue | "
        "Select-Object -ExpandProperty InterfaceGuid",
    ])
    guid_match = re.search(
        r"\{[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
        r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\}", guid_output or "")
    interface_paths = list(adapter_paths_provider() or [])
    if guid_ok and guid_match:
        selected_path = (
            r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"
            "\\" + guid_match.group(0))
        complete, absent, found, errors = _nagle_values(
            reg_reader, selected_path)
        nagle_name = f"Nagle {'OFF' if cfg['nagle_off'] else 'ON/default'} adapter {adapter}"
        nagle_expected = ("TcpAckFrequency=1, TCPNoDelay=1, TcpDelAckTicks=0"
                          if cfg["nagle_off"] else "valori custom assenti")
        nagle_ok = complete if cfg["nagle_off"] else absent
        if errors:
            checks.append(_make_check(
                nagle_name, nagle_expected,
                "errore lettura registro", "info"))
        else:
            checks.append(_make_check(
                nagle_name, nagle_expected,
                found, "ok" if nagle_ok else "warn",
                default_match=absent))
    else:
        checks.append(_make_check(
            f"Nagle {'OFF' if cfg['nagle_off'] else 'ON/default'} adapter {adapter}",
            "TcpAckFrequency=1, TCPNoDelay=1, TcpDelAckTicks=0"
            if cfg["nagle_off"] else "valori custom assenti",
            "GUID adapter non leggibile", "info"))

    if interface_paths:
        complete_count = 0
        absent_count = 0
        error_count = 0
        for path in interface_paths:
            complete, absent, _found, errors = _nagle_values(
                reg_reader, path)
            complete_count += 1 if complete else 0
            absent_count += 1 if absent else 0
            error_count += 1 if errors else 0
        good_count = complete_count if cfg["nagle_off"] else absent_count
        good_label = "completi" if cfg["nagle_off"] else "senza valori custom"
        if error_count == len(interface_paths):
            checks.append(_make_check(
                f"Nagle {'OFF' if cfg['nagle_off'] else 'ON/default'} tutti gli adapter",
                f"tutti {good_label}", "registro non leggibile", "info"))
        else:
            checks.append(_make_check(
                f"Nagle {'OFF' if cfg['nagle_off'] else 'ON/default'} tutti gli adapter",
                f"{len(interface_paths)}/{len(interface_paths)} {good_label}",
                f"{good_count}/{len(interface_paths)} {good_label}",
                "ok" if good_count == len(interface_paths) else "warn",
                default_match=absent_count == len(interface_paths)))
    else:
        checks.append(_make_check(
            f"Nagle {'OFF' if cfg['nagle_off'] else 'ON/default'} tutti gli adapter",
            "adapter verificabili", "nessun adapter nel registro", "info"))

    complete, absent, found, errors = _nagle_values(reg_reader, TCP_PARAMS)
    checks.append(_make_check(
        f"Nagle {'OFF' if cfg['nagle_off'] else 'ON/default'} parametri TCP globali",
        "TcpAckFrequency=1, TCPNoDelay=1, TcpDelAckTicks=0"
        if cfg["nagle_off"] else "valori custom assenti",
        "errore lettura registro" if errors else found,
        "info" if errors else
        ("ok" if (complete if cfg["nagle_off"] else absent) else "warn"),
        default_match=absent and not errors))

    # Legacy veri assenti; Tcp1323Opts coerente col profilo.
    legacy_present = []
    legacy_errors = []
    for name in _LEGACY_TCP_VALUES:
        value, present, error = _registry_value(
            reg_reader, TCP_PARAMS, name)
        if error:
            legacy_errors.append(name)
        elif present:
            legacy_present.append(f"{name}={value}")
    tcp1323_value, tcp1323_present, tcp1323_error = _registry_value(
        reg_reader, TCP_PARAMS, "Tcp1323Opts")
    if tcp1323_error:
        legacy_errors.append("Tcp1323Opts")
        tcp1323_label = "Tcp1323Opts non leggibile"
        tcp1323_ok = False
    elif not tcp1323_present:
        tcp1323_label = "Tcp1323Opts assente (ok, Windows lo ricrea)"
        tcp1323_ok = True
    elif cfg["timestamps"] == "enabled":
        tcp1323_ok = tcp1323_value in (2, 3)
        tcp1323_label = (f"Tcp1323Opts={tcp1323_value} "
                         "(coerente timestamps/scaling)" if tcp1323_ok
                         else f"Tcp1323Opts={tcp1323_value} incoerente")
        if not tcp1323_ok:
            legacy_present.append(tcp1323_label)
    else:
        tcp1323_ok = tcp1323_value in (0, 1)
        tcp1323_label = (f"Tcp1323Opts={tcp1323_value} "
                         "(coerente timestamps default)" if tcp1323_ok
                         else f"Tcp1323Opts={tcp1323_value} incoerente")
        if not tcp1323_ok:
            legacy_present.append(tcp1323_label)
    legacy_expected = ("legacy assenti; Tcp1323Opts assente/2/3 "
                       "se timestamps enabled" if cfg["timestamps"] == "enabled"
                       else "legacy assenti; Tcp1323Opts assente/0/1")
    if legacy_errors and not legacy_present:
        checks.append(_make_check(
            "Valori legacy rimossi", legacy_expected,
            "errore lettura: " + ", ".join(legacy_errors), "info"))
    else:
        found_legacy = []
        if legacy_present:
            found_legacy.append("presenti: " + ", ".join(legacy_present))
        else:
            found_legacy.append("legacy assenti")
        found_legacy.append(tcp1323_label)
        checks.append(_make_check(
            "Valori legacy rimossi", legacy_expected,
            "; ".join(found_legacy),
            "ok" if not legacy_present and tcp1323_ok else "warn"))

    # QoS / throttling.
    qos_high = cfg["qos"] == "high"
    checks.append(_registry_check(
        "NetworkThrottlingIndex", 0xFFFFFFFF if qos_high else 10, MULTIMEDIA,
        "NetworkThrottlingIndex", reg_reader, default_values=(10,)))
    checks.append(_registry_check(
        "SystemResponsiveness", cfg["system_responsiveness"], MULTIMEDIA,
        "SystemResponsiveness", reg_reader, default_values=(20,)))
    checks.append(_registry_check(
        "QoS Games Priority", 6 if qos_high else 2, SCHED_GAMES, "Priority",
        reg_reader, default_values=(2,), absent_is_default=True))
    checks.append(_registry_check(
        "QoS Games Scheduling Category", "High" if qos_high else "Medium",
        SCHED_GAMES, "Scheduling Category", reg_reader,
        default_values=("Medium",), absent_is_default=True))
    checks.append(_registry_check(
        "QoS Games SFIO Priority", "High" if qos_high else "Normal",
        SCHED_GAMES, "SFIO Priority", reg_reader,
        default_values=("Normal",), absent_is_default=True))
    checks.append(_registry_check(
        "QoS Games Background Only", "False" if qos_high else "True",
        SCHED_GAMES, "Background Only", reg_reader,
        default_values=("True",), absent_is_default=True))

    # Lettura strutturata PowerShell (indipendente dalla lingua), poi
    # fallback netsh italiano/inglese per Fast Open/HyStart/PRR/RACK/TLP/UDP.
    ps_values = _powershell_verification_values(adapter, runner)

    # TCP globale netsh.
    tcp_ok, tcp_output = runner(["netsh", "int", "tcp", "show", "global"])
    tcp = parse_key_value_output(tcp_output if tcp_ok else "")
    tcp_specs = [
        ("Auto-Tuning TCP", "normal",
         ["receive window auto-tuning level",
          "livello di ottimizzazione automatica finestra di ricezione",
          "livello di regolazione automatica finestra di ricezione",
          "ottimizzazione automatica finestra di ricezione",
          "regolazione automatica finestra di ricezione",
          "auto-tuning", "autotuning"], ("normal",)),
        ("RSS", (cfg["rss"], "enabled") if cfg["rss"] == "default" else cfg["rss"],
         ["receive-side scaling state", "receive side scaling state",
          "stato scalabilita lato ricezione",
          "stato ridimensionamento lato ricezione",
          "scalabilita lato ricezione", "ridimensionamento lato ricezione",
          "rss"], ("enabled", "default")),
        ("ECN", (cfg["ecn"], "disabled") if cfg["ecn"] == "default" else cfg["ecn"],
         ["ecn capability", "funzionalita ecn", "ecn"],
         ("disabled", "default")),
        ("TCP Timestamps", (cfg["timestamps"], "disabled") if cfg["timestamps"] == "default" else cfg["timestamps"],
         ["rfc 1323 timestamps", "timestamp rfc 1323", "timestamps",
          "timestamp"], ("disabled", "default")),
        ("Initial RTO", str(cfg["initial_rto"]),
         ["initial rto", "rto iniziale"], ("3000",)),
        ("RSC", (cfg["rsc"], "enabled") if cfg["rsc"] == "default" else cfg["rsc"],
         ["receive segment coalescing state",
          "stato coalescenza segmenti di ricezione",
          "stato coalescenza segmento di ricezione",
          "coalescenza segmenti ricezione", "coalescenza segmenti",
          "receive segment coalescing", "rsc"], ("enabled", "default")),
        ("Non-SACK RTT Resiliency",
         "disabled" if profile in ("fibra", "fibra25", "fttc") else ("default", "disabled"),
         ["non sack rtt resiliency", "non-sack rtt resiliency",
          "resilienza rtt non sack"], ("disabled", "default")),
        ("TCP Fast Open", (cfg["fastopen"], "enabled") if cfg["fastopen"] == "default" else cfg["fastopen"],
         ["fast open", "apertura rapida"], ("disabled", "default")),
        ("TCP Fast Open Fallback", (cfg["fastopenfallback"], "enabled") if cfg["fastopenfallback"] == "default" else cfg["fastopenfallback"],
         ["fast open fallback", "fallback fast open",
          "fallback apertura rapida"], ("disabled", "default")),
        ("HyStart", (cfg["hystart"], "enabled") if cfg["hystart"] == "default" else cfg["hystart"], ["hystart"], ("disabled", "default")),
        ("Proportional Rate Reduction", (cfg["prr"], "enabled") if cfg["prr"] == "default" else cfg["prr"],
         ["proportional rate reduction",
          "riduzione proporzionale della frequenza",
          "riduzione proporzionale della velocita",
          "riduzione proporzionale frequenza",
          "riduzione proporzionale", "prr"], ("disabled", "default")),
        ("Pacing Profile", (cfg["pacing"], "off") if cfg["pacing"] == "default" else cfg["pacing"],
         ["pacing profile", "profilo di pacing", "profilo pacing",
          "profilo di regolazione del ritmo", "pacing"],
         ("off", "default")),
    ]
    # Fast Open Fallback contiene "fast open": cercarlo prima evitando
    # che l'alias generico Fast Open legga la riga Fallback.
    tcp_values = {}
    for name, _expected, aliases, _defaults in reversed(tcp_specs):
        tcp_values[name] = _find_parsed_value(tcp, aliases)
    ps_tcp_keys = {
        "Auto-Tuning TCP": ("AutoTuning",),
        "RSS": ("RSS", "AdapterRSS"),
        "ECN": ("ECN",),
        "TCP Timestamps": ("Timestamps",),
        "Initial RTO": ("InitialRto",),
        "RSC": ("RSC", "AdapterRSC"),
        "Non-SACK RTT Resiliency": ("NonSack",),
        "Pacing Profile": ("PacingProfile",),
    }
    for name, expected, _aliases, defaults in tcp_specs:
        found = _first_value(
            *[ps_values.get(k) for k in ps_tcp_keys.get(name, ())],
            tcp_values.get(name))
        if name == "Initial RTO" and found is not None:
            number = re.search(r"\d+", str(found))
            found = number.group(0) if number else found
        checks.append(_setting_check(name, expected, found, defaults))

    # Template supplemental Internet.
    supp_ok, supp_output = runner([
        "netsh", "int", "tcp", "show", "supplemental",
        "template=internet"])
    supp = parse_key_value_output(supp_output if supp_ok else "")
    supp_specs = [
        ("Template TCP congestion provider", "cubic",
         ["congestion control provider",
          "provider di controllo della congestione",
          "provider controllo congestione", "controllo della congestione",
          "congestion provider"]),
        ("RACK", "enabled", ["rack"]),
        ("Tail Loss Probe", "enabled",
         ["enable tail loss probe", "tail loss probe",
          "abilita tail loss probe", "sonda perdita coda",
          "probe perdita finale", "tail loss"]),
        ("Delayed ACK Timeout", str(cfg["delayed_ack"]),
         ["delayed ack timeout", "timeout ack ritardato",
          "delayed ack timeout (ms)"]),
        ("Delayed ACK Frequency", "2",
         ["delayed ack frequency", "frequenza ack ritardato"]),
        ("MinRTO template", str(cfg["min_rto"]),
         ["minimum rto", "rto minimo", "minrto", "minimum rto (ms)"]),
        ("Initial Congestion Window", "10",
         ["initial congestion window",
          "finestra di congestione iniziale",
          "finestra congestione iniziale",
          "initial congestion window (mss)"]),
        ("Congestion Window Restart", "disabled",
         ["enable congestion window restart",
          "abilita riavvio finestra di congestione",
          "riavvio della finestra di congestione",
          "riavvio finestra di congestione",
          "riavvio finestra congestione",
          "congestion window restart"]),
    ]
    ps_supp_keys = {
        "Template TCP congestion provider": "CongestionProvider",
        "Delayed ACK Timeout": "DelayedAckTimeout",
        "Delayed ACK Frequency": "DelayedAckFrequency",
        "MinRTO template": "MinRto",
        "Initial Congestion Window": "InitialCongestionWindow",
        "Congestion Window Restart": "CwndRestart",
    }
    for name, expected, aliases in supp_specs:
        found = _first_value(ps_values.get(ps_supp_keys.get(name, "")),
                             _find_parsed_value(supp, aliases))
        if found is not None and str(expected).isdigit():
            number = re.search(r"\d+", str(found))
            found = number.group(0) if number else found
        checks.append(_setting_check(name, expected, found))

    # UDP globale: USO è opzionale/non sempre supportato.
    udp_ok, udp_output = runner(["netsh", "int", "udp", "show", "global"])
    udp = parse_key_value_output(udp_output if udp_ok else "")
    uro = _find_parsed_value(udp, [
        "receive offload state", "uro state", "udp receive offload state",
        "stato offload di ricezione", "stato offload ricezione",
        "offload di ricezione", "offload ricezione",
        "stato uro", "udp receive offload", "uro"])
    uso = _find_parsed_value(udp, [
        "send offload state", "uso state", "udp send offload state",
        "stato offload di invio", "stato offload invio",
        "offload di invio", "offload invio",
        "stato offload di trasmissione", "offload trasmissione",
        "stato uso", "udp send offload", "uso"])
    if uro is None and uso is None:
        # Output UDP globale con sole due righe stato (ricezione, invio),
        # anche se le etichette localizzate cambiano per build.
        states = [v for v in udp.values()
                  if _normalize_setting_value(v) in ("enabled", "disabled")]
        if len(states) == 2:
            uro, uso = states
    uro = _first_value(uro, ps_values.get("AdapterURO"))
    uso = _first_value(uso, ps_values.get("AdapterUSO"))
    checks.append(_setting_check(
        "UDP URO",
        (cfg["uro"], "enabled") if cfg["uro"] == "default" else cfg["uro"],
        uro, ("enabled", "default"), optional=True))
    uso_expected = ((cfg["uso"], "enabled") if cfg["uso"] == "default"
                    else cfg["uso"])
    uso_check = _setting_check(
        "UDP USO (se supportato)", uso_expected, uso,
        ("disabled", "default"), optional=True)
    if uso_check["status"] == "warn" and cfg["uso"] == "enabled":
        # Se il comando di applicazione era opzionale, un USO non attivo
        # può significare hardware/driver non compatibile: non farlo
        # risultare come tweak Gaming mancante certo.
        uso_check["status"] = "info"
        uso_check["found"] += " (non attivo o non supportato)"
    checks.append(uso_check)

    # DNS adapter selezionato: IP reali prima, sorgente dopo.
    servers, is_static = _dns_adapter_state(adapter, runner)
    if servers:
        found_dns = ", ".join(servers)
        if is_static is True:
            found_dns += " (statici)"
        elif is_static is False:
            found_dns += " (DHCP/automatico)"
        else:
            found_dns += " (sorgente non certa)"
        if cfg["dns_cloudflare"]:
            # IP Cloudflare corretti = ✔ anche se Windows/netsh
            # etichetta male la sorgente come DHCP/automatico.
            dns_ok = servers[:2] == ["1.1.1.1", "1.0.0.1"]
            if dns_ok and is_static is not True:
                found_dns += " — IP Cloudflare corretti"
            dns_name = f"DNS Cloudflare adapter {adapter}"
            dns_expected = "1.1.1.1, 1.0.0.1"
        else:
            dns_ok = is_static is False
            dns_name = f"DNS automatico adapter {adapter}"
            dns_expected = "DHCP/automatico"
        checks.append(_make_check(
            dns_name, dns_expected, found_dns,
            "ok" if dns_ok else "warn",
            default_match=is_static is False))
    else:
        checks.append(_make_check(
            f"DNS adapter {adapter}",
            "1.1.1.1, 1.0.0.1" if cfg["dns_cloudflare"]
            else "DHCP/automatico",
            "DNS non leggibile", "info"))

    # Risparmio energetico adapter selezionato.
    power_ok, power_output = runner([
        "powershell", "-NoProfile", "-Command",
        "Get-NetAdapterPowerManagement -Name '" + ps_adapter +
        "' -ErrorAction SilentlyContinue | "
        "Select-Object SelectiveSuspend,D0PacketCoalescing | Format-List",
    ])
    power = parse_key_value_output(power_output if power_ok else "")
    power_expected = "enabled" if cfg["selective_suspend"] else "disabled"
    checks.append(_setting_check(
        f"Selective Suspend adapter {adapter}", power_expected,
        _find_parsed_value(power, ["selectivesuspend", "selective suspend"]),
        ("enabled",), optional=True))
    checks.append(_setting_check(
        f"D0 Packet Coalescing adapter {adapter}", power_expected,
        _find_parsed_value(power, ["d0packetcoalescing",
                                   "d0 packet coalescing"]),
        ("enabled",), optional=True))

    readable = [c for c in checks if c["status"] in ("ok", "warn")]
    ok_count = sum(1 for c in readable if c["status"] == "ok")
    warn_count = sum(1 for c in readable if c["status"] == "warn")
    info_count = sum(1 for c in checks if c["status"] == "info")
    default_count = sum(1 for c in checks if c["default_match"])
    legacy_present = any(
        c["name"] == "Valori legacy rimossi" and c["status"] == "warn"
        for c in checks)
    by_name = {c["name"]: c for c in checks}
    gaming_basics = sum(
        1 for name in (
            "NetworkThrottlingIndex", "SystemResponsiveness",
            "QoS Games Priority")
        if by_name.get(name, {}).get("status") == "ok")
    new_tweaks_missing = sum(
        1 for name in ("RSC", "TCP Fast Open", "HyStart", "Pacing Profile")
        if by_name.get(name, {}).get("status") == "warn")

    label = cfg["label"]
    if readable and warn_count == 0:
        conclusion = f"{label} completo per i controlli verificabili"
    elif (profile == "fibra" and legacy_present and gaming_basics >= 2
          and new_tweaks_missing >= 2):
        conclusion = "Profilo Gaming vecchio/legacy"
    elif (profile != "default" and default_count >= 5
          and ok_count <= max(4, len(readable) // 3)):
        conclusion = "Default Windows 11"
    else:
        conclusion = f"{label} parziale"

    return {
        "adapter": adapter,
        "profile": profile,
        "profile_label": label,
        "checks": checks,
        "ok": ok_count,
        "warn": warn_count,
        "info": info_count,
        "readable": len(readable),
        "total": len(checks),
        "conclusion": conclusion,
    }


def verify_gaming_tweaks(adapter, runner=None, reg_reader=None,
                         adapter_paths_provider=None):
    """Compatibilità v1.2.x: verifica Fibra FTTH 1 Gbps."""
    return verify_profile_tweaks(adapter, "fibra", runner, reg_reader,
                                 adapter_paths_provider)


def format_verification_report(result):
    """Righe semplici per il Log: atteso vs trovato per ogni controllo."""
    icons = {"ok": "✔", "warn": "⚠", "info": "ℹ"}
    lines = [
        (f"── Verifica tweak {result.get('profile_label', 'Fibra')} "
         f"su {result['adapter']} (sola lettura, nessuna modifica) ──", "info"),
    ]
    for check in result["checks"]:
        tag = {"ok": "ok", "warn": "warn", "info": "dim"}[check["status"]]
        lines.append((
            f"  {icons[check['status']]} {check['name']}: "
            f"atteso {check['expected']} | trovato {check['found']}",
            tag))
    summary_tag = "ok" if "completo" in result["conclusion"] else "warn"
    lines.append((
        f"  Riepilogo su {result['total']} controlli: "
        f"{result['ok']} applicati, "
        f"{result['warn']} diversi/non applicati, "
        f"{result['info']} non leggibili/non supportati.",
        summary_tag))
    lines.append((f"  Conclusione: {result['conclusion']}.", summary_tag))
    if "completo per i controlli verificabili" in result["conclusion"]:
        lines.append((
            "  Nessun tweak diverso: i controlli non leggibili/non supportati "
            "non richiedono di riapplicare il profilo.", "ok"))
    elif result["conclusion"] == "Profilo Gaming vecchio/legacy":
        lines.append((
            "  Sembra il vecchio profilo: riapplica Fibra FTTH 1 Gbps v"
            f"{APP_VERSION} per aggiornare i tweak Windows 11.", "warn"))
    elif result["conclusion"].endswith("parziale"):
        lines.append((
            "  Alcuni tweak mancano o sono diversi: puoi riapplicare "
            f"{result.get('profile_label', 'il profilo')} v{APP_VERSION} "
            "con backup, poi riavviare.", "warn"))
    return lines


# ─────────────────────────────────────────────
#  FLUSH DNS
# ─────────────────────────────────────────────
def flush_dns(log_fn):
    ok, output = _run(["ipconfig", "/flushdns"])
    if ok:
        log_fn("  ✔ DNS cache svuotata.", "ok")
    else:
        log_fn(f"  ✖ Flush DNS: {_brief_detail(output)}", "err")

# ─────────────────────────────────────────────
#  APP
# ─────────────────────────────────────────────
class NetworkOptimizer(tk.Tk):

    PARAM_TABLE = [
        ("Nagle", "OFF", "OFF", "OFF", "ON/default", "ON/default", "Piccoli pacchetti TCP"),
        ("Auto-Tuning / RSS", "Normal / ON", "Normal / ON", "Normal / ON", "Normal / Default", "Normal / Default", "Finestra TCP e CPU multicore"),
        ("Initial RTO / MinRTO", "1000 / 300", "1000 / 300", "2000 / 400", "3000 / 500", "3000 / 300", "Retry TCP secondo linea"),
        ("Delayed ACK", "40 ms", "40 ms", "40 ms", "40 ms", "40 ms", "Conferme TCP"),
        ("RSC", "OFF", "ON", "OFF", "Default", "Default", "1G latenza; 2,5G throughput/CPU"),
        ("UDP URO / USO", "OFF / ON*", "ON / ON*", "OFF / ON*", "Default", "Default", "*USO se supportato"),
        ("ECN / Timestamps", "OFF / ON", "OFF / ON", "OFF / ON", "Default", "Default", "TCP moderno prudente"),
        ("Fast Open", "ON", "ON", "ON", "Default", "Default", "Connessioni ripetute"),
        ("HyStart / PRR", "ON", "ON", "ON", "ON", "Default", "Meno coda, recupero perdita"),
        ("Pacing", "InitialWindow", "InitialWindow", "InitialWindow", "Default", "Default", "Burst iniziale regolare"),
        ("Template TCP", "CUBIC/RACK", "CUBIC/RACK", "CUBIC/RACK", "CUBIC/RACK", "CUBIC/RACK", "Tail Loss Probe incluso"),
        ("Selective Suspend", "OFF", "OFF", "OFF", "ON/default", "ON", "Adapter pronto o risparmio"),
        ("Throttling / Respons.", "OFF / 0", "OFF / 0", "OFF / 10", "OFF / 10", "ON / 20", "Priorità giochi/sistema"),
        ("QoS Games", "High", "High", "High", "High", "Medium", "Categoria Games"),
        ("DNS", "Cloudflare", "Cloudflare", "Cloudflare", "Cloudflare", "DHCP", "Server DNS adapter"),
        ("Valori legacy", "Rimossi*", "Rimossi*", "Rimossi*", "Rimossi*", "Rimossi*", "*Tcp1323Opts coerente timestamps"),
    ]
    def __init__(self):
        super().__init__()
        self.title(f"Network Optimizer v{APP_VERSION} — Fibra / FTTC / Wi-Fi")
        self.geometry("840x840")
        self.minsize(700, 720)
        self.configure(bg=BG)
        self.resizable(True, True)
        try:
            self._icon_img = tk.PhotoImage(data=base64.b64decode(ICON_PNG_BASE64))
            self.iconphoto(True, self._icon_img)
        except Exception:
            self._icon_img = None
        self._adapter_names    = get_adapter_names()
        default_adapter = ("Ethernet" if "Ethernet" in self._adapter_names
                           else (self._adapter_names[0] if self._adapter_names
                                 else "Ethernet"))
        self._adapter_var      = tk.StringVar(value=default_adapter)
        self._current_profile  = load_state()
        initial_verify = (self._current_profile
                          if self._current_profile in PROFILES else "fibra")
        self._verify_profile_var = tk.StringVar(
            value=PROFILES[initial_verify]["label"])
        self._verify_running   = False
        self._cards = {}
        self._build_ui()
        threading.Thread(target=self._ping_all, daemon=True).start()
        # Controllo leggero in sola lettura all'avvio, senza bloccare UI.
        threading.Thread(target=self._run_verification,
                         args=(default_adapter, initial_verify),
                         daemon=True).start()

    # ────────────────────────────────────────
    def _build_ui(self):
        # Header
        hdr = tk.Frame(self, bg=PANEL, height=64)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="🌐", font=("Segoe UI Emoji", 22),
                 bg=PANEL, fg=ACCENT).pack(side="left", padx=(18, 6), pady=10)
        vb = tk.Frame(hdr, bg=PANEL)
        vb.pack(side="left", pady=10)
        tk.Label(vb, text="NETWORK OPTIMIZER",
                 font=("Consolas", 16, "bold"), bg=PANEL, fg=TEXT).pack(anchor="w")
        tk.Label(vb, text=f"Fibra 1/2,5 Gbps · FTTC · Wi-Fi  |  by Nicola  |  v{APP_VERSION}",
                 font=("Consolas", 8), bg=PANEL, fg=TEXT_DIM).pack(anchor="w")
        adm = is_admin()
        tk.Label(hdr, text="● ADMIN" if adm else "● NO ADMIN",
                 font=("Consolas", 9, "bold"),
                 bg=PANEL, fg=GREEN if adm else RED).pack(side="right", padx=18)
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

        # Profilo attivo
        pbar = tk.Frame(self, bg=CARD, pady=7)
        pbar.pack(fill="x", padx=14, pady=(10, 0))
        tk.Label(pbar, text="Profilo attivo:",
                 font=("Consolas", 9), bg=CARD, fg=TEXT_DIM).pack(side="left", padx=(12, 6))
        self._profile_lbl = tk.Label(pbar, text="",
                                      font=("Consolas", 10, "bold"), bg=CARD)
        self._profile_lbl.pack(side="left")
        self._update_profile_label()

        # Ping panel
        po = tk.Frame(self, bg=CARD, pady=10)
        po.pack(fill="x", padx=14, pady=(8, 0))
        tk.Label(po, text="📡  PING LIVE  (media 4 ping · jitter · max)",
                 font=("Consolas", 9, "bold"), bg=CARD, fg=TEXT_MID).pack(anchor="w", padx=10)
        pf = tk.Frame(po, bg=CARD)
        pf.pack(fill="x", padx=10, pady=(4, 0))
        self._ping_labels = {}
        for col, name in enumerate(PING_TARGETS):
            cell = tk.Frame(pf, bg=CARD2, padx=8, pady=5)
            cell.grid(row=0, column=col, padx=3, pady=2, sticky="ew")
            pf.columnconfigure(col, weight=1)
            tk.Label(cell, text=name, font=("Consolas", 7),
                     bg=CARD2, fg=TEXT_DIM, wraplength=80).pack()
            lbl = tk.Label(cell, text="...", font=("Consolas", 10, "bold"),
                           bg=CARD2, fg=TEXT_MID)
            lbl.pack()
            self._ping_labels[name] = lbl
        tk.Button(po, text="↻ Aggiorna Ping",
                  font=("Consolas", 8), bg=CARD, fg=ACCENT,
                  activebackground=BORDER, bd=0, cursor="hand2",
                  command=lambda: threading.Thread(
                      target=self._ping_all, daemon=True).start()
                  ).pack(anchor="e", padx=10, pady=(6, 0))
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=14, pady=(8, 0))

        # Adapter
        af = tk.Frame(self, bg=BG, pady=6)
        af.pack(fill="x", padx=14)
        tk.Label(af, text="Adapter di rete:",
                 font=("Consolas", 9), bg=BG, fg=TEXT_MID).pack(side="left")
        self._adapter_combo = ttk.Combobox(
            af, textvariable=self._adapter_var,
            values=self._adapter_names, width=24,
            font=("Consolas", 10),
        )
        self._adapter_combo.pack(side="left", padx=(8, 0), ipady=3)
        tk.Button(af, text="↻ Rileva",
                  font=("Consolas", 8), bg=CARD, fg=ACCENT,
                  activebackground=BORDER, bd=0, padx=8, pady=3, cursor="hand2",
                  command=self._refresh_adapters
                  ).pack(side="left", padx=6)
        tk.Label(af, text="(nomi reali rilevati da Windows)",
                 font=("Consolas", 7), bg=BG, fg=TEXT_DIM).pack(side="left", padx=2)
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=14, pady=(4, 0))

        # Tabs
        nb = ttk.Notebook(self)
        self._notebook = nb
        nb.pack(fill="both", expand=True, padx=14, pady=(8, 0))
        s = ttk.Style()
        s.theme_use("default")
        s.configure("TNotebook",     background=BG,    borderwidth=0)
        s.configure("TNotebook.Tab", background=CARD,  foreground=TEXT_DIM,
                    font=("Consolas", 10), padding=[14, 6])
        s.map("TNotebook.Tab",
              background=[("selected", PANEL)],
              foreground=[("selected", TEXT)])

        self._tab_p = tk.Frame(nb, bg=BG)
        self._tab_t = tk.Frame(nb, bg=BG)
        self._tab_l = tk.Frame(nb, bg=BG)
        nb.add(self._tab_p, text="🎮  Profili")
        nb.add(self._tab_t, text="📋  Parametri")
        nb.add(self._tab_l, text="📄  Log")

        self._build_tab_profiles()
        self._build_tab_table()
        self._build_tab_log()
        try:
            s.configure("TCombobox", fieldbackground=CARD, background=CARD,
                        foreground=ACCENT, arrowcolor=ACCENT)
            s.map("TCombobox",
                  fieldbackground=[("readonly", CARD), ("!disabled", CARD)],
                  foreground=[("readonly", ACCENT), ("!disabled", ACCENT)])
        except Exception:
            pass

    # ── TAB PROFILI ─────────────────────────
    def _build_tab_profiles(self):
        f = self._tab_p
        # Area scorrevole: 5 profili senza rendere la finestra enorme.
        canvas = tk.Canvas(f, bg=BG, bd=0, highlightthickness=0)
        scrollbar = tk.Scrollbar(f, orient="vertical", command=canvas.yview,
                                 bg=PANEL, troughcolor=BORDER)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y", pady=8)
        canvas.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(canvas, bg=BG)
        window_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda _e: canvas.configure(
            scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(
            window_id, width=e.width))
        def _wheel(e):
            if e.delta:
                canvas.yview_scroll(int(-e.delta / 120), "units")
        canvas.bind("<Enter>", lambda _e: canvas.bind_all("<MouseWheel>", _wheel))
        canvas.bind("<Leave>", lambda _e: canvas.unbind_all("<MouseWheel>"))

        tk.Label(
            inner,
            text=("⚠ Scegli il profilo giusto per la tua linea. "
                  "Con fibra fino a 1 Gbps usa Fibra FTTH 1 Gbps Ethernet. "
                  "Per multiplayer il cavo Ethernet è sempre preferito."),
            font=("Consolas", 8, "bold"), bg=CARD, fg=YELLOW,
            wraplength=720, justify="left", padx=12, pady=8,
        ).pack(fill="x", padx=10, pady=(10, 8))

        features = {
            "fibra": ["Nagle OFF, RTO 1000/300", "RSC/URO OFF: latenza minima",
                      "QoS High, Responsiveness 0", "DNS Cloudflare, backup prima"],
            "fibra25": ["Nagle OFF, RTO 1000/300", "RSC/URO ON: throughput/CPU 2,5G",
                        "RSS + pacing InitialWindow", "Adapter 2.5GbE sempre pronto"],
            "fttc": ["Nagle OFF, RTO 2000/400", "RSC/URO OFF, valori intermedi",
                     "QoS High, Responsiveness 10", "DNS Cloudflare, backup prima"],
            "wifi": ["Nagle/default, RTO 3000/500", "RSC/URO/pacing default: stabilità",
                     "QoS High, Responsiveness 10", "Selective Suspend default"],
            "default": ["Nagle/default Windows", "Valori TCP/UDP standard",
                        "QoS Medium, Responsiveness 20", "DNS DHCP, backup prima"],
        }
        for profile in PROFILE_ORDER:
            cfg = PROFILES[profile]
            card = self._make_card(
                inner, emoji=cfg["emoji"], title=cfg["label"],
                color=cfg["color"], subtitle=cfg["subtitle"],
                features=features[profile],
                btn_text=f"{cfg['emoji']}  APPLICA {cfg['label'].upper()}",
                btn_color=cfg["color"],
                btn_fg="#ffffff" if profile == "default" else "#000000",
                command=lambda p=profile: self._apply_profile(p),
            )
            card.pack(fill="x", padx=10, pady=(0, 8))
            self._cards[profile] = card
        # Compatibilità nomi interni precedenti.
        self._card_gaming = self._cards["fibra"]
        self._card_default = self._cards["default"]

        fr = tk.Frame(inner, bg=BG)
        fr.pack(fill="x", padx=10, pady=(0, 10))
        tk.Label(fr, text="Verifica profilo:", font=("Consolas", 8),
                 bg=BG, fg=TEXT_MID).pack(side="left")
        self._verify_combo = ttk.Combobox(
            fr, textvariable=self._verify_profile_var, state="readonly",
            values=[PROFILES[p]["label"] for p in PROFILE_ORDER],
            width=28, font=("Consolas", 9))
        self._verify_combo.pack(side="left", padx=(6, 8), ipady=3)
        self._verify_btn = tk.Button(
            fr, text="🔍  Verifica tweak applicati",
            font=("Consolas", 9, "bold"), bg=ACCENT, fg="#000000",
            activebackground=ACCENT2, bd=0, padx=12, pady=7,
            cursor="hand2", command=self._verify_tweaks_manual)
        self._verify_btn.pack(side="left")
        tk.Button(fr, text="🔄  Flush DNS",
                  font=("Consolas", 9), bg=CARD, fg=ACCENT2,
                  activebackground=BORDER, bd=0, padx=12, pady=7,
                  cursor="hand2",
                  command=lambda: threading.Thread(
                      target=lambda: flush_dns(self._log_write),
                      daemon=True).start()).pack(side="left", padx=(8, 0))
        tk.Button(fr, text="📁  Backup",
                  font=("Consolas", 9), bg=CARD, fg=ACCENT2,
                  activebackground=BORDER, bd=0, padx=12, pady=7,
                  cursor="hand2", command=self._open_backup_folder,
                  ).pack(side="left", padx=(8, 0))
        tk.Label(inner, text="Verifica in sola lettura: nessuna modifica. "
                             "Dopo ogni applicazione riavvia il PC.",
                 font=("Consolas", 8), bg=BG, fg=TEXT_DIM,
                 ).pack(anchor="w", padx=12, pady=(0, 10))
        self._update_cards()

    def _make_card(self, parent, emoji, title, color, subtitle,
                   features, btn_text, btn_color, btn_fg, command):
        outer = tk.Frame(parent, bg=CARD, pady=9, padx=14)
        # Titolo
        hdr = tk.Frame(outer, bg=CARD)
        hdr.pack(fill="x")
        tk.Label(hdr, text=emoji, font=("Segoe UI Emoji", 18),
                 bg=CARD, fg=color).pack(side="left", padx=(0, 8))
        vb = tk.Frame(hdr, bg=CARD)
        vb.pack(side="left")
        tk.Label(vb, text=title, font=("Consolas", 12, "bold"),
                 bg=CARD, fg=color).pack(anchor="w")
        tk.Label(vb, text=subtitle, font=("Consolas", 8),
                 bg=CARD, fg=TEXT_DIM).pack(anchor="w")
        # Features
        ff = tk.Frame(outer, bg=CARD)
        ff.pack(fill="x", pady=(8, 0))
        for i, feat in enumerate(features):
            tk.Label(ff, text=f"  ▸  {feat}",
                     font=("Consolas", 8), bg=CARD, fg=TEXT_MID, anchor="w"
                     ).grid(row=i // 2, column=i % 2, sticky="w", pady=1, padx=4)
        ff.columnconfigure(0, weight=1)
        ff.columnconfigure(1, weight=1)
        # Bottone
        btn = tk.Button(outer, text=btn_text,
                        font=("Consolas", 11, "bold"),
                        bg=btn_color, fg=btn_fg,
                        activebackground=btn_color,
                        bd=0, padx=16, pady=8, cursor="hand2",
                        command=command)
        btn.pack(fill="x", pady=(9, 0))
        outer._btn        = btn
        outer._btn_text   = btn_text
        outer._btn_color  = btn_color
        outer._btn_fg     = btn_fg
        return outer

    # ── TAB PARAMETRI ───────────────────────
    def _build_tab_table(self):
        f = self._tab_t
        cols = ("Parametro", "🚀 Fibra 1G", "⚡ Fibra 2,5G", "🛣️ FTTC",
                "📶 Wi-Fi", "🪟 Default", "Descrizione")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=16)
        s = ttk.Style()
        s.configure("Treeview",
                    background=CARD, foreground=TEXT,
                    fieldbackground=CARD, rowheight=28,
                    font=("Consolas", 9))
        s.configure("Treeview.Heading",
                    background=PANEL, foreground=ACCENT,
                    font=("Consolas", 9, "bold"))
        s.map("Treeview", background=[("selected", BORDER)])
        for col, w in zip(cols, [125, 95, 105, 95, 95, 95, 170]):
            tree.heading(col, text=col)
            tree.column(col, width=w, anchor="w" if col in ("Parametro", "Descrizione") else "center")
        tree.tag_configure("better", foreground=GREEN)
        tree.tag_configure("equal",  foreground=TEXT_MID)

        gaming_better = {
            "Nagle", "RSC", "Fast Open", "HyStart / PRR", "Pacing",
            "Selective Suspend", "Throttling / Respons.", "QoS Games",
            "DNS", "Initial RTO / MinRTO",
        }
        for row in self.PARAM_TABLE:
            tag = "better" if row[0] in gaming_better else "equal"
            tree.insert("", "end", values=row, tags=(tag,))

        vsb = tk.Scrollbar(f, orient="vertical", command=tree.yview,
                           bg=PANEL, troughcolor=BORDER)
        tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y", pady=8)
        tree.pack(fill="both", expand=True, padx=(8, 0), pady=8)
        tk.Label(f, text="  🟢 Verde = parametri chiave gaming; scegli la colonna della tua linea",
                 font=("Consolas", 8), bg=BG, fg=GREEN).pack(anchor="w", padx=12, pady=(0, 6))

    # ── TAB LOG ─────────────────────────────
    def _build_tab_log(self):
        f = self._tab_l
        self._log = tk.Text(f, bg=PANEL, fg=TEXT, font=("Consolas", 9),
                            bd=0, state="disabled",
                            insertbackground=ACCENT, wrap="word")
        self._log.pack(fill="both", expand=True, padx=8, pady=8)
        for tag, color in [("ok", GREEN), ("warn", YELLOW), ("err", RED),
                           ("info", ACCENT), ("dim", TEXT_DIM)]:
            self._log.tag_config(tag, foreground=color)
        self._log_write(f"Network Optimizer v{APP_VERSION} pronto. Ping in corso...", "info")
        self._log_write(f"Adapter rilevati: {', '.join(self._adapter_names)}", "dim")
        self._log_write(f"Backup registro in: {BACKUP_ROOT}", "dim")

    # ── LOG ─────────────────────────────────
    def _log_write(self, msg: str, tag: str = ""):
        def _w():
            self._log.config(state="normal")
            self._log.insert("end", msg + "\n", tag)
            self._log.see("end")
            self._log.config(state="disabled")
        self.after(0, _w)

    # ── ADAPTER / BACKUP ────────────────────
    def _refresh_adapters(self):
        names = get_adapter_names()
        self._adapter_names = names
        self._adapter_combo.configure(values=names)
        if self._adapter_var.get() not in names:
            self._adapter_var.set(
                "Ethernet" if "Ethernet" in names else names[0])
        self._log_write(f"Adapter rilevati: {', '.join(names)}", "info")

    def _open_backup_folder(self):
        try:
            os.makedirs(BACKUP_ROOT, exist_ok=True)
            os.startfile(BACKUP_ROOT)
        except Exception as e:
            messagebox.showerror(
                "Cartella backup",
                f"Non riesco ad aprire la cartella backup:\n{BACKUP_ROOT}\n\n{e}")

    # ── PING ────────────────────────────────
    def _ping_all(self):
        # 4 ping per destinazione, in parallelo tra destinazioni:
        # media + jitter + max, più utili del singolo ping per il gaming.
        def _one(name, host):
            stats = ping_stats(host, samples=4)
            try:
                self.after(0, self._update_ping_label, name, stats)
            except Exception:
                pass
        for name, host in PING_TARGETS.items():
            threading.Thread(target=_one, args=(name, host), daemon=True).start()

    def _update_ping_label(self, name, stats):
        lbl = self._ping_labels.get(name)
        if not lbl:
            return
        if stats is None:
            lbl.config(text="timeout", fg=TEXT_DIM, font=("Consolas", 10, "bold"))
            return
        if isinstance(stats, (int, float)):  # compatibilità vecchio formato
            stats = {"avg": stats, "min": stats, "max": stats,
                     "jitter": 0, "lost": 0, "samples": 1}
        avg, jitter, mx, lost = stats["avg"], stats["jitter"], stats["max"], stats["lost"]
        if avg < 20 and jitter < 5 and not lost:
            color = GREEN
        elif avg < 60 and jitter < 15:
            color = YELLOW
        else:
            color = RED
        extra = f"\npersi {lost}/{stats['samples']}" if lost else ""
        lbl.config(
            text=f"{avg:.0f} ms\njit {jitter:.0f} · max {mx:.0f}{extra}",
            fg=color, font=("Consolas", 8, "bold"))

    # ── PROFILO LABEL ───────────────────────
    def _update_profile_label(self):
        p = normalize_profile(self._current_profile)
        self._current_profile = p
        if p in PROFILES:
            cfg = PROFILES[p]
            self._profile_lbl.config(
                text=f"{cfg['emoji']}  {cfg['label']}", fg=cfg["color"])
        else:
            self._profile_lbl.config(text="⚪  Non configurato", fg=TEXT_DIM)

    def _selected_verify_profile(self):
        label = self._verify_profile_var.get()
        for profile in PROFILE_ORDER:
            if PROFILES[profile]["label"] == label:
                return profile
        return "fibra"

    def _update_cards(self):
        p = normalize_profile(self._current_profile)
        for profile, card in getattr(self, "_cards", {}).items():
            cfg = PROFILES[profile]
            text = (f"✔  RIAPPLICA {cfg['label'].upper()} v{APP_VERSION}"
                    if p == profile else card._btn_text)
            card._btn.config(state="normal", text=text,
                             bg=card._btn_color, fg=card._btn_fg)

    # ── VERIFICA TWEAK (SOLA LETTURA) ───────
    def _verify_tweaks_manual(self):
        try:
            self._notebook.select(self._tab_l)
        except Exception:
            pass
        if self._verify_running:
            self._log_write("Verifica tweak già in corso...", "info")
            return
        adapter = self._adapter_var.get().strip() or "Ethernet"
        profile = self._selected_verify_profile()
        threading.Thread(target=self._run_verification,
                         args=(adapter, profile), daemon=True).start()

    def _run_verification(self, adapter=None, profile="fibra"):
        if self._verify_running:
            return
        self._verify_running = True
        adapter = adapter or "Ethernet"
        try:
            self.after(0, lambda: self._verify_btn.config(
                text="⏳  Verifica in corso..."))
        except Exception:
            pass
        try:
            result = verify_profile_tweaks(adapter, profile)
            for line, tag in format_verification_report(result):
                self._log_write(line, tag)
        except Exception as e:
            self._log_write(
                f"ℹ Verifica tweak non riuscita in sola lettura: {e}",
                "warn")
        finally:
            self._verify_running = False
            try:
                self.after(0, lambda: self._verify_btn.config(
                    text="🔍  Verifica tweak applicati"))
            except Exception:
                pass

    # ── APPLICA PROFILO ─────────────────────
    def _apply_profile(self, profile):
        profile = normalize_profile(profile)
        cfg = PROFILES[profile]
        adapter = self._adapter_var.get().strip() or "Ethernet"
        adapter_lower = adapter.lower()
        warning = ""
        if profile == "wifi" and "wi" not in adapter_lower:
            warning = ("\n\n⚠ Hai scelto Wi-Fi Gaming ma l'adapter selezionato "
                       f"è {adapter}: controlla che sia quello giusto.")
        elif profile in ("fibra", "fibra25", "fttc") and "wi" in adapter_lower:
            warning = ("\n\n⚠ Hai scelto un profilo Ethernet ma l'adapter "
                       f"selezionato è {adapter}: per multiplayer usa il cavo.")
        if profile == "fibra25":
            warning += ("\n\n⚠ Fibra 2,5 Gbps richiede linea, router/switch e "
                        "scheda di rete 2.5GbE; RSC/URO sono ON per "
                        "throughput/CPU.")
        extra = ""
        if profile == "default":
            extra = ("\nAttenzione: NON è un ripristino esatto dei tuoi "
                     "valori originali.")
        if not messagebox.askyesno(
            f"Conferma {cfg['label']}",
            f"Verrà applicato il profilo {cfg['label']}.\n"
            f"Per: {cfg['who']}.\nAdapter: {adapter}{extra}{warning}\n\n"
            "Prima creo un backup del registro (.reg + valori JSON) in:\n"
            f"{BACKUP_ROOT}\n\n"
            "Le modifiche TCP/IP richiedono il riavvio del PC.\n\nContinuare?"
        ):
            return
        backup_dir = create_network_backup(adapter, self._log_write, profile)
        allow_without = False
        if not backup_dir:
            allow_without = messagebox.askyesno(
                "Backup non riuscito",
                "Il backup del registro non è riuscito (dettagli nel Log).\n\n"
                "Vuoi continuare SENZA backup completo?",
                icon="warning",
            )
            if not allow_without:
                self._log_write(
                    f"Profilo {cfg['label']} annullato: backup non riuscito.",
                    "warn")
                return
        card = self._cards[profile]
        card._btn.config(state="disabled", text="⏳  Applicazione...",
                         bg=BORDER, fg=cfg["color"])
        def _do():
            ok = apply_profile(profile, adapter, self._log_write,
                               backup_dir=backup_dir,
                               allow_without_backup=allow_without)
            if ok:
                self._current_profile = profile
                self.after(0, lambda: self._verify_profile_var.set(
                    cfg["label"]))
            self.after(0, self._update_profile_label)
            self.after(0, self._update_cards)
            self._run_verification(adapter, profile)
            threading.Thread(target=self._ping_all, daemon=True).start()
        threading.Thread(target=_do, daemon=True).start()

    def _apply_gaming(self):
        self._apply_profile("fibra")

    def _apply_default(self):
        self._apply_profile("default")

# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    request_admin()
    app = NetworkOptimizer()
    app.mainloop()
