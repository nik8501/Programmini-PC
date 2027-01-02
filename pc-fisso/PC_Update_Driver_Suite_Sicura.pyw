"""
PC Update & Driver Suite Sicura - Windows 11
- Nessuna elevazione automatica e nessuna scansione all'avvio.
- Aggiornamenti identificati con UpdateID + revisione, non solo titolo.
- Esiti onesti: un aggiornamento fallito resta in elenco e non viene
  contato come completato.
- Solo fonti ufficiali: Windows Update, NVIDIA, ASUS, winget (Microsoft).
- Niente installazioni in parallelo tra schede.
Richiede solo Python 3 con tkinter (libreria standard).
"""

import ctypes
import datetime
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
import urllib.parse
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET
from tkinter import messagebox, ttk

APP_VERSION = "2.1.1"
IGNORED_CONFIG_NAME = "pc-update-driver-suite-ignorati.json"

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


ASUS_URL = ("https://www.asus.com/supportonly/"
            "rog%20strix%20z390-e%20gaming/helpdesk_download/")
NVIDIA_APP_URL = "https://www.nvidia.com/en-us/software/nvidia-app/"
NVIDIA_DRIVERS_URL = "https://www.nvidia.com/en-us/drivers/"
NVIDIA_LOOKUP_URL = ("https://www.nvidia.com/Download/API/"
                     "lookupValueSearch.aspx?TypeID=3")
NVIDIA_AJAX_URL = ("https://gfwsl.geforce.com/services_toolkit/services/"
                   "com/nvidia/services/AjaxDriverService.php")
FALLBACK_NVIDIA_IDS = {"GeForce RTX 4070": ("127", "1015")}

RESULT_CODES = {
    0: "non avviato", 1: "in corso", 2: "riuscito",
    3: "riuscito solo in parte", 4: "fallito", 5: "annullato",
}

_log_queue = queue.Queue()


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def log_file_path():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "PCUpdateDriverSuiteSicura")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        folder = os.path.expanduser("~")
    return os.path.join(folder, "log.txt")


def log(msg):
    line = f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    _log_queue.put(line)
    try:
        path = log_file_path()
        if os.path.exists(path) and os.path.getsize(path) > 1024 * 1024:
            os.replace(path, path + ".old")  # rotazione semplice
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def open_official_url(url):
    """Apre solo URL https su domini ufficiali noti, tramite webbrowser."""
    try:
        parsed = urllib.parse.urlparse(url)
    except Exception:
        return False
    host = (parsed.hostname or "").lower()
    allowed = ("nvidia.com", "asus.com", "microsoft.com")
    if parsed.scheme != "https" or not any(
            host == d or host.endswith("." + d) for d in allowed):
        log(f"URL non aperto perché non ufficiale: {url}")
        return False
    webbrowser.open(url)
    return True


# ---------------------------------------------------------------------------
# PowerShell: errori JSON costruiti con ConvertTo-Json, stderr catturato
# ---------------------------------------------------------------------------
def run_powershell(script, timeout=300, heartbeat=None, timeout_message=None):
    full = ("[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;"
            "$OutputEncoding=[System.Text.Encoding]::UTF8;" + script)
    proc = subprocess.Popen(
        ["powershell", "-NoProfile", "-NonInteractive",
         "-ExecutionPolicy", "Bypass", "-Command", full],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        encoding="utf-8", errors="replace",
        creationflags=subprocess.CREATE_NO_WINDOW)
    start = time.monotonic()
    last_hb = start
    while True:
        if proc.poll() is not None:
            out, err = proc.communicate(timeout=10)
            out = (out or "").strip()
            if not out and err and err.strip():
                raise RuntimeError(err.strip()[:500])
            return out
        now = time.monotonic()
        if now - start > timeout:
            proc.kill()
            try:
                proc.communicate(timeout=5)
            except Exception:
                pass
            raise TimeoutError(timeout_message or (
                f"Tempo massimo superato ({timeout} secondi). "
                "Attenzione: l'operazione di Windows potrebbe comunque "
                "continuare in sottofondo: non spegnere il PC e controlla "
                "in Impostazioni > Windows Update."))
        if heartbeat and now - last_hb >= 20:
            last_hb = now
            log(f"{heartbeat} (trascorsi {int(now - start)}s, Windows sta lavorando…)")
        time.sleep(0.5)


def parse_ps_json(raw):
    if not raw:
        return []
    data = json.loads(raw)
    if isinstance(data, dict) and "error" in data:
        raise RuntimeError(str(data["error"]))
    if isinstance(data, dict):
        return [data]
    return data


def ps_search_updates(update_type, online=True):
    if online:
        try:
            cached = ps_search_updates(update_type, online=False)
            if cached:
                log("Proposte lette dalla cache di Windows Update "
                    "(dati gia' scaricati dal sistema).")
                return cached
        except Exception:
            pass
    script = r"""
try {
  $session = New-Object -ComObject Microsoft.Update.Session
  $searcher = $session.CreateUpdateSearcher()
  $searcher.Online = __ONLINE__
  try { $searcher.ServerSelection = 2 } catch {}
  $result = $searcher.Search("IsInstalled=0 and IsHidden=0")
  $updates = @()
  foreach ($u in $result.Updates) {
    if ([string]$u.Type -ne '__TYPE__') { continue }
    $kb = ""
    if ($u.KBArticleIDs -and $u.KBArticleIDs.Count -gt 0) { $kb = ($u.KBArticleIDs -join ',') }
    $sizeMB = 0
    if ($u.MaxDownloadSize -gt 0) { $sizeMB = [math]::Round($u.MaxDownloadSize / 1MB, 1) }
    $model = ""
    $curVer = ""; $newVer = ""; $newDate = ""
    try { $model = [string]$u.DriverModel } catch {}
    $hwid = ""
    try { $hwid = [string]$u.DriverHardwareID } catch {}
    try { $newVer = [string]$u.DriverVerVersion } catch {}
    try { if ($u.DriverVerDate) { $newDate = ([datetime]$u.DriverVerDate).ToString("yyyy-MM-dd") } } catch {}
    $updates += [PSCustomObject]@{
      Title = [string]$u.Title
      UpdateID = [string]$u.Identity.UpdateID
      Revision = [int]$u.Identity.RevisionNumber
      KB = $kb
      SizeMB = $sizeMB
      BrowseOnly = [bool]$u.BrowseOnly
      EulaAccepted = [bool]$u.EulaAccepted
      Model = $model
      HardwareID = $hwid
      CurrentVersion = $curVer
      NewVersion = $newVer
      NewDate = $newDate
    }
  }
  if ($updates.Count -eq 0) { "[]" }
  else { ConvertTo-Json -InputObject @($updates) -Compress -Depth 4 }
} catch {
  ConvertTo-Json -InputObject @{error = $_.Exception.Message} -Compress
}
""".replace("__TYPE__", update_type).replace(
        "__ONLINE__", "$true" if online else "$false")
    try:
        raw = run_powershell(
            script, timeout=240 if online else 60,
            heartbeat="Ricerca su Windows Update in corso",
            timeout_message=(
                "La ricerca su Windows Update non ha risposto in tempo. "
                "Era solo una ricerca: non è stato installato né "
                "modificato niente. Riavvia il PC e riprova; se si "
                "ripete, controlla in Impostazioni > Windows Update "
                "che non ci sia un aggiornamento bloccato."))
    except TimeoutError:
        if not online:
            raise
        log("Ricerca online senza risposta: provo la ricerca rapida "
            "nella cache di Windows Update (dati già scaricati).")
        return ps_search_updates(update_type, online=False)
    updates = parse_ps_json(raw)
    if update_type == "Driver":
        # Versione installata dall'elenco hardware SetupAPI (veloce,
        # niente WMI): corrispondenza sul nome del dispositivo.
        try:
            installed = scan_installed_hardware()
        except Exception:
            installed = []
        for u in updates:
            # Windows Update a volte non compila DriverVerVersion:
            # la versione proposta sta pero' quasi sempre nel titolo
            # (es. "Intel - Bluetooth - 24.80.0.3"). Se manca anche
            # li', lo diciamo chiaramente invece di lasciare vuoto.
            if not (u.get("NewVersion") or "").strip():
                m = re.search(r"\b\d+(?:\.\d+){2,3}\b",
                              u.get("Title") or "")
                if m:
                    u["NewVersion"] = m.group(0)
            model = (u.get("Model") or u.get("Title") or "").lower()
            hwid = (u.get("HardwareID") or "").strip().lower()
            best = None
            if hwid:
                for dev in installed:
                    if hwid in (dev.get("HardwareIDs") or []):
                        best = dev
                        break
            if best is None:
                # Codice dispositivo in coda al nome, es. "- A305":
                # se c'e', deve coincidere, altrimenti niente abbinamento.
                code_m = re.search(r"-\s*([0-9a-f]{4})\s*$", model)
                code = code_m.group(1) if code_m else ""
                def tokens(s):
                    return {w for w in re.findall(r"[a-z0-9]+", s)
                            if len(w) > 2 and w not in ("intel", "series")}
                model_tokens = tokens(model)
                best_score = 0.0
                for dev in installed:
                    name = (dev.get("Name") or "").lower()
                    if not name:
                        continue
                    if code and code not in name:
                        continue
                    if name in model or model in name:
                        best, best_score = dev, 1.0
                        break
                    dev_tokens = tokens(name)
                    if not dev_tokens or not model_tokens:
                        continue
                    score = (len(model_tokens & dev_tokens)
                             / min(len(model_tokens), len(dev_tokens)))
                    if score > best_score:
                        best, best_score = dev, score
                if best_score < 0.85:
                    best = None
            if best is not None:
                u["CurrentVersion"] = best.get("Version") or ""
                u["CurrentDate"] = best.get("Date") or ""
            else:
                u["CurrentVersion"] = ""
                u["CurrentDate"] = ""
            if not u["CurrentVersion"] and hwid:
                # Dispositivi chipset: versione dal registro per
                # codice hardware, stessa fonte di Gestione dispositivi.
                version, date = registry_installed_driver(hwid)
                if version:
                    u["CurrentVersion"] = version
                    u["CurrentDate"] = date
                else:
                    log("Versione installata non trovata nel registro "
                        f"per {u.get('Model') or u.get('Title')} "
                        f"(codice hardware {hwid}).")
    return updates


def ps_install_update(update_id, revision, update_type, label):
    # Identificazione per UpdateID + revisione, mai per solo titolo.
    script = r"""
try {
  $targetId = '__ID__'
  $targetRev = __REV__
  $session = New-Object -ComObject Microsoft.Update.Session
  $searcher = $session.CreateUpdateSearcher()
  $result = $searcher.Search("IsInstalled=0 and IsHidden=0 and Type='__TYPE__'")
  $target = $null
  foreach ($u in $result.Updates) {
    if ([string]$u.Identity.UpdateID -eq $targetId -and [int]$u.Identity.RevisionNumber -eq $targetRev) {
      $target = $u; break
    }
  }
  if (-not $target) {
    ConvertTo-Json -InputObject @{status = 'not_found'} -Compress
  } else {
    if (-not $target.EulaAccepted) { $target.AcceptEula() | Out-Null }
    $col = New-Object -ComObject Microsoft.Update.UpdateColl
    $col.Add($target) | Out-Null
    $downloader = $session.CreateUpdateDownloader()
    $downloader.Updates = $col
    $dl = $downloader.Download()
    $installer = $session.CreateUpdateInstaller()
    $installer.Updates = $col
    $inst = $installer.Install()
    ConvertTo-Json -InputObject @{
      status = 'done'
      downloadCode = [int]$dl.ResultCode
      resultCode = [int]$inst.ResultCode
      rebootRequired = [bool]$inst.RebootRequired
    } -Compress
  }
} catch {
  ConvertTo-Json -InputObject @{error = $_.Exception.Message} -Compress
}
""".replace("__ID__", update_id.replace("'", "''")) \
   .replace("__REV__", str(int(revision))) \
   .replace("__TYPE__", update_type)
    raw = run_powershell(script, timeout=1800,
                         heartbeat=f"Download/installazione «{label}» in corso")
    data = parse_ps_json(raw)
    return data[0] if data else {}


def create_restore_point():
    script = r"""
try {
  Checkpoint-Computer -Description 'PC Update Driver Suite Sicura' -RestorePointType 'MODIFY_SETTINGS'
  ConvertTo-Json -InputObject @{status = 'ok'} -Compress
} catch {
  ConvertTo-Json -InputObject @{error = $_.Exception.Message} -Compress
}
"""
    raw = run_powershell(script, timeout=300,
                         heartbeat="Creazione punto di ripristino in corso")
    data = parse_ps_json(raw)
    return bool(data and data[0].get("status") == "ok")


def registry_installed_driver(hardware_id):
    """Versione e data del driver installato dal registro di Windows.

    Cerca il dispositivo per codice hardware (es.
    PCI\\VEN_8086&DEV_A305) in Enum e legge la chiave Driver.
    Serve per i dispositivi chipset, che nell'elenco SetupAPI
    possono risultare senza versione.
    """
    import winreg
    if not hardware_id or "\\" not in hardware_id:
        return "", ""
    bus, rest = hardware_id.split("\\", 1)
    bus = bus.upper()
    wanted = rest.lower()
    base = "SYSTEM\\CurrentControlSet\\Enum\\" + bus
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as bus_key:
            index = 0
            while True:
                try:
                    device = winreg.EnumKey(bus_key, index)
                except OSError:
                    break
                index += 1
                if not device.lower().startswith(wanted):
                    continue
                with winreg.OpenKey(bus_key, device) as dev_key:
                    sub = 0
                    while True:
                        try:
                            instance = winreg.EnumKey(dev_key, sub)
                        except OSError:
                            break
                        sub += 1
                        try:
                            with winreg.OpenKey(dev_key, instance) as inst:
                                driver_key, _ = winreg.QueryValueEx(
                                    inst, "Driver")
                        except OSError:
                            continue
                        path = (r"SYSTEM\CurrentControlSet\Control"
                                "\\Class\\" + str(driver_key))
                        version = date = ""
                        try:
                            with winreg.OpenKey(
                                    winreg.HKEY_LOCAL_MACHINE, path) as key:
                                for value_name in ("DriverVersion",
                                                   "DriverDate"):
                                    try:
                                        value, _ = winreg.QueryValueEx(
                                            key, value_name)
                                    except OSError:
                                        value = ""
                                    if value_name == "DriverVersion":
                                        version = str(value)
                                    else:
                                        parts = str(value).split("-")
                                        if len(parts) == 3:
                                            date = (f"{parts[2]}-"
                                                    f"{parts[0].zfill(2)}-"
                                                    f"{parts[1].zfill(2)}")
                                        else:
                                            date = str(value)
                        except OSError:
                            pass
                        if version:
                            return version, date
    except OSError:
        pass
    return "", ""


def scan_installed_hardware():
    """Elenco dispositivi presenti e driver installati.

    Usa direttamente l'API dispositivi di Windows (SetupAPI) e il
    registro per versione/data del driver. Niente PowerShell e
    niente WMI/CIM: su alcuni PC quelle query restano appese
    per minuti (prove del 2026-12-26), mentre questa lettura e'
    immediata ed e' la stessa lista che mostra Gestione dispositivi.
    """
    import winreg
    from ctypes import wintypes

    classi = {"SYSTEM", "MEDIA", "NET", "DISPLAY", "BLUETOOTH",
              "HDC", "SCSIADAPTER", "USB"}

    class GUID(ctypes.Structure):
        _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                    ("Data3", wintypes.WORD),
                    ("Data4", ctypes.c_ubyte * 8)]

    class SP_DEVINFO_DATA(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("ClassGuid", GUID),
                    ("DevInst", wintypes.DWORD),
                    ("Reserved", ctypes.c_void_p)]

    setupapi = ctypes.windll.setupapi
    setupapi.SetupDiGetClassDevsW.restype = ctypes.c_void_p
    setupapi.SetupDiGetClassDevsW.argtypes = [
        ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_void_p, wintypes.DWORD]
    setupapi.SetupDiEnumDeviceInfo.argtypes = [
        ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(SP_DEVINFO_DATA)]
    setupapi.SetupDiGetDeviceRegistryPropertyW.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(SP_DEVINFO_DATA), wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD)]
    setupapi.SetupDiDestroyDeviceInfoList.argtypes = [ctypes.c_void_p]

    DIGCF_PRESENT = 0x00000002
    DIGCF_ALLCLASSES = 0x00000004
    SPDRP_DEVICEDESC = 0x00000000
    SPDRP_HARDWAREID = 0x00000001
    SPDRP_CLASS = 0x00000007
    SPDRP_DRIVER = 0x00000009
    SPDRP_MFG = 0x0000000B
    SPDRP_FRIENDLYNAME = 0x0000000C

    def prop(handle, data, which):
        needed = wintypes.DWORD(0)
        setupapi.SetupDiGetDeviceRegistryPropertyW(
            handle, ctypes.byref(data), which, None, None, 0,
            ctypes.byref(needed))
        if needed.value == 0:
            return ""
        buf = ctypes.create_unicode_buffer(needed.value // 2 + 1)
        ok = setupapi.SetupDiGetDeviceRegistryPropertyW(
            handle, ctypes.byref(data), which, None, buf,
            needed.value, ctypes.byref(needed))
        return buf.value.strip() if ok else ""

    def prop_multi(handle, data, which):
        needed = wintypes.DWORD(0)
        setupapi.SetupDiGetDeviceRegistryPropertyW(
            handle, ctypes.byref(data), which, None, None, 0,
            ctypes.byref(needed))
        if needed.value == 0:
            return []
        buf = ctypes.create_unicode_buffer(needed.value // 2 + 1)
        ok = setupapi.SetupDiGetDeviceRegistryPropertyW(
            handle, ctypes.byref(data), which, None, buf,
            needed.value, ctypes.byref(needed))
        if not ok:
            return []
        raw = ctypes.wstring_at(buf, needed.value // 2)
        return [s.strip().lower() for s in raw.split("\x00") if s.strip()]

    def driver_info(driver_key):
        """Versione, data e produttore dal registro, chiave Driver."""
        version = date = provider = ""
        if not driver_key:
            return version, date, provider
        path = ("SYSTEM\\CurrentControlSet\\Control\\Class\\"
                + driver_key)
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
                for value_name in ("DriverVersion", "DriverDate",
                                   "ProviderName"):
                    try:
                        value, _ = winreg.QueryValueEx(key, value_name)
                    except OSError:
                        value = ""
                    if value_name == "DriverVersion":
                        version = str(value)
                    elif value_name == "DriverDate":
                        # Formato registro: MM-GG-AAAA
                        parts = str(value).split("-")
                        if len(parts) == 3:
                            date = f"{parts[2]}-{parts[0].zfill(2)}-{parts[1].zfill(2)}"
                        else:
                            date = str(value)
                    else:
                        provider = str(value)
        except OSError:
            pass
        return version, date, provider

    handle = setupapi.SetupDiGetClassDevsW(
        None, None, None, DIGCF_PRESENT | DIGCF_ALLCLASSES)
    if not handle or handle == ctypes.c_void_p(-1).value:
        raise RuntimeError(
            "Windows non ha restituito l'elenco dei dispositivi. "
            "Non è stato modificato niente: puoi vedere i dispositivi "
            "in Gestione dispositivi dal pulsante qui sopra.")
    result = []
    seen = set()
    try:
        index = 0
        while True:
            data = SP_DEVINFO_DATA()
            data.cbSize = ctypes.sizeof(SP_DEVINFO_DATA)
            if not setupapi.SetupDiEnumDeviceInfo(
                    handle, index, ctypes.byref(data)):
                break
            index += 1
            device_class = prop(handle, data, SPDRP_CLASS).upper()
            if device_class not in classi:
                continue
            name = (prop(handle, data, SPDRP_FRIENDLYNAME)
                    or prop(handle, data, SPDRP_DEVICEDESC))
            if not name:
                continue
            version, date, provider = driver_info(
                prop(handle, data, SPDRP_DRIVER))
            manufacturer = provider or prop(handle, data, SPDRP_MFG)
            key = (name.lower(), version)
            if key in seen:
                continue
            seen.add(key)
            result.append({
                "HardwareIDs": prop_multi(handle, data, SPDRP_HARDWAREID),
                "Name": name,
                "Class": device_class,
                "Manufacturer": manufacturer,
                "Version": version,
                "Date": date,
            })
    finally:
        setupapi.SetupDiDestroyDeviceInfoList(handle)
    result.sort(key=lambda d: (d["Class"], d["Name"].lower()))
    return result


CLASS_LABELS = {
    "SYSTEM": "Sistema/Chipset", "MEDIA": "Audio", "NET": "Rete",
    "DISPLAY": "Scheda video", "BLUETOOTH": "Bluetooth",
    "HDC": "Controller dischi", "SCSIADAPTER": "Storage",
    "USB": "USB",
}


# ---------------------------------------------------------------------------
# NVIDIA
# ---------------------------------------------------------------------------
def get_installed_nvidia():
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,driver_version",
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=15,
            creationflags=subprocess.CREATE_NO_WINDOW)
        line = out.stdout.strip().splitlines()[0]
        name, version = [x.strip() for x in line.split(",", 1)]
        return name, version
    except Exception:
        return None


def http_get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def find_gpu_ids(gpu_name):
    clean = gpu_name.replace("NVIDIA", "").strip()
    try:
        root = ET.fromstring(http_get(NVIDIA_LOOKUP_URL))
        for lv in root.iter("LookupValue"):
            if (lv.findtext("Name") or "").strip().lower() == clean.lower():
                return lv.get("ParentID"), lv.findtext("Value")
    except Exception:
        pass
    return FALLBACK_NVIDIA_IDS.get(clean)


def version_tuple(v):
    return tuple(int(p) for p in str(v).split(".") if p.isdigit())


def get_latest_nvidia_driver(gpu_name):
    ids = find_gpu_ids(gpu_name)
    if not ids:
        return None
    psid, pfid = ids
    try:
        build = sys.getwindowsversion().build
    except Exception:
        build = 0
    os_id = "135" if build >= 22000 else "57"  # Windows 11 / Windows 10 64-bit
    url = (f"{NVIDIA_AJAX_URL}?func=DriverManualLookup&psid={psid}"
           f"&pfid={pfid}&osID={os_id}&languageCode=1040&isWHQL=1&dch=1"
           f"&sort1=0&numberOfResults=1")
    data = json.loads(http_get(url))
    info = data["IDS"][0]["downloadInfo"]
    return {"version": info.get("Version"),
            "url": info.get("DetailsURL"),
            "date": info.get("ReleaseDateTime")}


def get_installed_nvidia_app():
    script = r"""
try {
  $keys = @(
    'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*'
  )
  $app = Get-ItemProperty -Path $keys -ErrorAction SilentlyContinue |
    Where-Object { $_.DisplayName -like 'NVIDIA app*' } | Select-Object -First 1
  $installed = $false; $version = ""
  if ($app) { $installed = $true; $version = [string]$app.DisplayVersion }
  else {
    $candidates = @(
      "$env:ProgramFiles\NVIDIA Corporation\NVIDIA app\CEF\NVIDIA app.exe",
      "$env:ProgramFiles\NVIDIA Corporation\NVIDIA app\NVIDIA app.exe"
    )
    foreach ($p in $candidates) {
      if (Test-Path -LiteralPath $p) {
        $installed = $true
        $version = [string](Get-Item -LiteralPath $p).VersionInfo.ProductVersion
        break
      }
    }
  }
  ConvertTo-Json -InputObject @{installed = $installed; version = $version} -Compress
} catch {
  ConvertTo-Json -InputObject @{error = $_.Exception.Message} -Compress
}
"""
    raw = run_powershell(script, timeout=60)
    data = parse_ps_json(raw)
    return data[0] if data else {"installed": False, "version": ""}


def get_latest_nvidia_app():
    html = http_get(NVIDIA_APP_URL)
    m = re.search(r"NVIDIA_app_v(\d+(?:\.\d+)+)_x64\.exe", html)
    if not m:
        m = re.search(r"nvapp/client/(\d+(?:\.\d+)+)/", html)
    return {"version": m.group(1)} if m else None


# ---------------------------------------------------------------------------
# winget: solo programmi realmente installati con aggiornamento disponibile
# ---------------------------------------------------------------------------
def winget_upgrades():
    exe = shutil.which("winget")
    if not exe:
        return None
    r = subprocess.run(
        [exe, "upgrade", "--accept-source-agreements",
         "--disable-interactivity"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=300, creationflags=subprocess.CREATE_NO_WINDOW)
    lines = [ln.rstrip() for ln in (r.stdout or "").splitlines()]
    items = []
    seen = set()
    i = 0
    # winget puo' stampare piu' tabelle (aggiornamenti normali e pacchetti
    # con targeting esplicito, es. Discord): ognuna va letta con le
    # posizioni delle sue colonne, altrimenti le righe si mescolano.
    while i < len(lines):
        ln = lines[i]
        if "Id" in ln and ("Version" in ln or "Versione" in ln):
            cols = [m.start() for m in re.finditer(r"\S+", ln)]
            i += 1
            while i < len(lines):
                row = lines[i]
                i += 1
                if not row.strip():
                    break
                if set(row.strip()) <= {"-", " "}:
                    continue
                fields = []
                for j, start in enumerate(cols):
                    end = cols[j + 1] if j + 1 < len(cols) else len(row)
                    fields.append(row[start:end].strip()
                                  if start < len(row) else "")
                if len(fields) < 4:
                    continue
                name, pid, current, available = fields[:4]
                if not re.fullmatch(r"[\w.\-]+", pid or ""):
                    continue
                if not (current[:1].isdigit() and available[:1].isdigit()):
                    continue
                if pid in seen:
                    continue
                seen.add(pid)
                items.append({
                    "name": name, "id": pid,
                    "current": current, "available": available,
                    "source": fields[4] if len(fields) > 4 else "",
                })
        else:
            i += 1
    return items


def winget_install(item):
    exe = shutil.which("winget")
    r = subprocess.run(
        [exe, "upgrade", "--id", item["id"], "--exact", "--silent",
         "--accept-package-agreements", "--accept-source-agreements",
         "--disable-interactivity"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=1800, creationflags=subprocess.CREATE_NO_WINDOW)
    tail = "\n".join((r.stdout or "").strip().splitlines()[-5:])
    return r.returncode, tail


def ignored_config_path():
    """File degli aggiornamenti programma ignorati, accanto all'app."""
    try:
        folder = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        folder = os.getcwd()
    return os.path.join(folder, IGNORED_CONFIG_NAME)


def load_ignored_updates(path=None):
    """Legge gli ignorati: {id winget: {name, ignored_at}}.

    File assente o illeggibile = nessun ignorato, senza bloccare l'app.
    """
    path = path or ignored_config_path()
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    ignored = {}
    entries = data.get("ignored", []) if isinstance(data, dict) else data
    if isinstance(entries, dict):
        entries = [{"id": k, **(v if isinstance(v, dict) else {})}
                   for k, v in entries.items()]
    if not isinstance(entries, list):
        return {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        pid = str(entry.get("id") or "").strip()
        if pid:
            ignored[pid] = {
                "name": str(entry.get("name") or pid),
                "ignored_at": str(entry.get("ignored_at") or ""),
            }
    return ignored


def save_ignored_updates(ignored, path=None):
    """Salva gli ignorati; solleva OSError se la cartella non e' scrivibile."""
    path = path or ignored_config_path()
    entries = [{"id": pid, "name": info.get("name") or pid,
                "ignored_at": info.get("ignored_at") or ""}
               for pid, info in sorted(ignored.items())]
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"ignored": entries}, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)
    return path


def filter_ignored_updates(items, ignored):
    """Divide gli aggiornamenti winget in visibili e ignorati dall'utente."""
    visible, hidden = [], []
    for item in items:
        (hidden if item.get("id") in ignored else visible).append(item)
    return visible, hidden


# ---------------------------------------------------------------------------
# Interfaccia
# ---------------------------------------------------------------------------
class SuiteApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"PC Update & Driver Suite Sicura v{APP_VERSION}")
        apply_app_icon(self)
        self.geometry("1180x840")
        self.minsize(960, 680)
        self.busy = False
        self.buttons = []
        self.wu_data = {}
        self.hw_data = {}
        self.prog_data = {}
        self.prog_ignored = load_ignored_updates()
        self.latest_driver = {}
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(100, self._drain_log)
        state = "amministratore" if is_admin() else "utente normale"
        log(f"PC Update & Driver Suite Sicura v{APP_VERSION} avviata "
            f"come {state}. Nessuna scansione automatica: "
            "premi tu i pulsanti di ricerca.")
        log("Per installare aggiornamenti Windows e driver serve "
            "l'amministratore.")

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        bg, fg, acc = "#1e1e2e", "#cdd6f4", "#89b4fa"
        entry = "#313244"
        self.configure(bg=bg)
        style.configure(".", background=bg, foreground=fg,
                        fieldbackground=entry, troughcolor=entry,
                        bordercolor="#45475a", lightcolor=bg, darkcolor=bg)
        style.configure("TLabel", background=bg, foreground=fg)
        style.configure("TFrame", background=bg)
        style.configure("Treeview", background=entry, foreground=fg,
                        fieldbackground=entry, rowheight=26)
        style.configure("Treeview.Heading", background="#313244",
                        foreground=acc, font=("", 10, "bold"))
        style.map("Treeview", background=[("selected", "#45475a")])
        style.configure("TButton", background="#313244", foreground=fg,
                        padding=(10, 6), font=("", 10))
        style.map("TButton", background=[("active", "#45475a"),
                                        ("disabled", "#26263a")])
        style.configure("Danger.TButton", background="#4e2020",
                        foreground="#f38ba8")
        style.configure("Safe.TButton", background="#1e3a2a",
                        foreground="#a6e3a1")
        style.configure("TNotebook", background=bg, borderwidth=0)
        style.configure("TNotebook.Tab", background="#313244", foreground=fg,
                        padding=(14, 7), font=("", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#45475a")],
                  foreground=[("selected", acc)])
        self.bg, self.fg = bg, fg

        hdr = tk.Frame(self, bg=bg)
        hdr.pack(fill="x", padx=12, pady=(10, 2))
        tk.Label(hdr, text=f"PC Update & Driver Suite Sicura v{APP_VERSION}",
                 font=("Segoe UI", 14, "bold"), bg=bg, fg=fg).pack(side="left")
        state = "● Amministratore" if is_admin() else "● Utente normale"
        tk.Label(hdr, text=state, font=("Segoe UI", 9), bg=bg,
                 fg="#a6e3a1" if is_admin() else "#9399b2").pack(
                     side="left", padx=10)
        if not is_admin():
            b = ttk.Button(hdr, text="Riavvia come amministratore",
                           command=self._restart_admin)
            b.pack(side="right")
            self.buttons.append(b)

        paned = ttk.PanedWindow(self, orient=tk.VERTICAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=6)
        top = ttk.Frame(paned)
        bottom = ttk.Frame(paned)
        paned.add(top, weight=3)
        paned.add(bottom, weight=2)

        notebook = ttk.Notebook(top)
        notebook.pack(fill=tk.BOTH, expand=True)
        self._build_wu_tab(notebook)
        self._build_nvidia_tab(notebook)
        self._build_hw_tab(notebook)
        self._build_prog_tab(notebook)

        log_frame = ttk.LabelFrame(bottom, text="📋 Registro operazioni")
        log_frame.pack(fill=tk.BOTH, expand=True)
        self.log_box = tk.Text(log_frame, height=10, bg="#11111b", fg=fg,
                               relief="flat", font=("Consolas", 9),
                               wrap="word", state="disabled")
        self.log_box.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        self.status = tk.StringVar(value="Pronto.")
        tk.Label(self, textvariable=self.status, anchor="w", bg="#11111b",
                 fg=acc, padx=10, pady=4,
                 font=("Segoe UI", 9, "bold")).pack(fill=tk.X)

    def _btn(self, parent, text, command, style_name=None):
        b = ttk.Button(parent, text=text, command=command,
                       style=style_name or "TButton")
        self.buttons.append(b)
        return b

    def _tree(self, parent, columns, widths):
        tree = ttk.Treeview(parent, columns=columns, show="headings",
                            selectmode="extended")
        for col, width in zip(columns, widths):
            tree.heading(col, text=col)
            tree.column(col, width=width,
                        anchor="center" if width < 200 else "w")
        vsb = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        return tree, vsb

    def _build_wu_tab(self, notebook):
        frame = ttk.Frame(notebook, padding=8)
        notebook.add(frame, text="🔄 Windows Update")
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)
        bar = ttk.Frame(frame)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self._btn(bar, "🔍 Cerca aggiornamenti", self._wu_search,
                  "Safe.TButton").pack(side=tk.LEFT, padx=(0, 6))
        self._btn(bar, "⬇ Installa selezionati", self._wu_install,
                  "Danger.TButton").pack(side=tk.LEFT, padx=6)
        self._btn(bar, "⚙ Apri Windows Update",
                  lambda: self._open_settings("ms-settings:windowsupdate")
                  ).pack(side=tk.LEFT, padx=6)
        ttk.Label(frame, text="Seleziona con Ctrl+clic più righe. Gli "
                              "aggiornamenti facoltativi/anteprima sono "
                              "segnalati: installali solo se ti servono."
                  ).grid(row=2, column=0, sticky="w", pady=(6, 0))
        self.wu_tree, vsb = self._tree(
            frame, ("Aggiornamento", "KB", "MB", "Tipo"), (640, 110, 80, 190))
        self.wu_tree.grid(row=1, column=0, sticky="nsew")
        vsb.grid(row=1, column=1, sticky="ns")

    def _build_nvidia_tab(self, notebook):
        frame = ttk.Frame(notebook, padding=10)
        notebook.add(frame, text="🎮 Driver GPU NVIDIA")
        bar = ttk.Frame(frame)
        bar.pack(anchor="w", pady=(0, 10))
        self._btn(bar, "🔍 Controlla driver e NVIDIA app",
                  self._nvidia_check, "Safe.TButton").pack(side=tk.LEFT,
                                                           padx=(0, 6))
        self._btn(bar, "⬇ Apri pagina ufficiale driver NVIDIA",
                  self._nvidia_open).pack(side=tk.LEFT, padx=6)
        self._btn(bar, "⬇ Pagina ufficiale NVIDIA app",
                  lambda: open_official_url(NVIDIA_APP_URL)).pack(
                      side=tk.LEFT, padx=6)
        self.gpu_var = tk.StringVar(value="GPU: premi «Controlla»")
        self.drv_inst_var = tk.StringVar(value="Driver installato: —")
        self.drv_latest_var = tk.StringVar(value="Ultimo driver WHQL: —")
        self.drv_result_var = tk.StringVar(value="")
        self.app_var = tk.StringVar(value="NVIDIA app: —")
        self.app_result_var = tk.StringVar(value="")
        for var, bold in ((self.gpu_var, True), (self.drv_inst_var, False),
                          (self.drv_latest_var, False),
                          (self.drv_result_var, True), (self.app_var, False),
                          (self.app_result_var, True)):
            tk.Label(frame, textvariable=var, bg=self.bg, fg=self.fg,
                     font=("Segoe UI", 11 if bold else 10,
                           "bold" if bold else "normal"),
                     wraplength=900, justify="left").pack(anchor="w", pady=3)
        tk.Label(frame,
                 text="Il driver non viene installato da qui: si scarica "
                      "solo dalla pagina ufficiale NVIDIA. Dopo "
                      "l'installazione riavvia il PC. Se il driver attuale "
                      "funziona bene, non sei obbligato ad aggiornare a "
                      "ogni uscita.",
                 bg=self.bg, fg="#9399b2", font=("Segoe UI", 9),
                 wraplength=900, justify="left").pack(anchor="w", pady=(14, 0))

    def _build_hw_tab(self, notebook):
        # Ordine di lavoro: prima l'elenco
        # dell'hardware e dei driver presenti, poi la ricerca
        # degli aggiornamenti proposti da Windows Update.
        frame = ttk.Frame(notebook, padding=8)
        notebook.add(frame, text="🔧 Driver Hardware")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(2, weight=1)
        frame.rowconfigure(5, weight=1)

        ttk.Label(frame, text="1) Hardware presente in questo PC e driver "
                              "installati (un driver datato NON è di per sé "
                              "un problema: si aggiorna se serve, non "
                              "perché è vecchio)",
                  font=("", 10, "bold")).grid(row=0, column=0, sticky="w")
        bar2 = ttk.Frame(frame)
        bar2.grid(row=1, column=0, sticky="ew", pady=6)
        self._btn(bar2, "🔍 Elenca hardware presente", self._hw_scan,
                  "Safe.TButton").pack(side=tk.LEFT, padx=(0, 6))
        self._btn(bar2, "🌐 Driver ufficiali ASUS ROG STRIX Z390-E",
                  lambda: open_official_url(ASUS_URL)).pack(side=tk.LEFT,
                                                            padx=6)
        self._btn(bar2, "⚙ Gestione dispositivi",
                  self._open_device_manager).pack(side=tk.LEFT, padx=6)
        self.dev_tree, vsb2 = self._tree(
            frame, ("Dispositivo", "Categoria", "Produttore", "Versione",
                    "Data"), (360, 150, 190, 140, 110))
        self.dev_tree.grid(row=2, column=0, sticky="nsew")
        vsb2.grid(row=2, column=1, sticky="ns")

        ttk.Label(frame, text="2) Driver proposti da Windows Update per "
                              "l'hardware presente",
                  font=("", 10, "bold")).grid(row=3, column=0, sticky="w",
                                              pady=(10, 0))
        bar = ttk.Frame(frame)
        bar.grid(row=4, column=0, sticky="ew", pady=6)
        self._btn(bar, "🔍 Cerca driver", self._hw_search,
                  "Safe.TButton").pack(side=tk.LEFT, padx=(0, 6))
        self._btn(bar, "🛡 Crea punto di ripristino",
                  self._restore_point).pack(side=tk.LEFT, padx=6)
        self._btn(bar, "⬇ Installa selezionati", self._hw_install,
                  "Danger.TButton").pack(side=tk.LEFT, padx=6)
        self.hw_tree, vsb = self._tree(
            frame, ("Dispositivo", "Installato", "Data installato",
                    "Proposto", "Data proposto", "MB"),
            (430, 120, 120, 120, 120, 60))
        self.hw_tree.grid(row=5, column=0, sticky="nsew")
        vsb.grid(row=5, column=1, sticky="ns")
        ttk.Label(frame,
                  text="Scheda madre ASUS ROG STRIX Z390-E GAMING: i driver "
                       "ASUS (audio, rete, Wi-Fi, Bluetooth, chipset) sono "
                       "datati perché la scheda non è recente. Installali "
                       "solo se un dispositivo non funziona o Windows "
                       "Update non lo riconosce, non «perché vecchi».",
                  wraplength=1050, justify="left").grid(
                      row=6, column=0, sticky="w", pady=(8, 0))

    def _build_prog_tab(self, notebook):
        frame = ttk.Frame(notebook, padding=8)
        notebook.add(frame, text="📦 Programmi")
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)
        bar = ttk.Frame(frame)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self._btn(bar, "🔍 Cerca aggiornamenti programmi", self._prog_search,
                  "Safe.TButton").pack(side=tk.LEFT, padx=(0, 6))
        self._btn(bar, "⬇ Aggiorna selezionati", self._prog_install,
                  "Danger.TButton").pack(side=tk.LEFT, padx=6)
        self._btn(bar, "🚫 Ignora aggiornamento selezionato",
                  self._prog_ignore_selected).pack(side=tk.LEFT, padx=6)
        self.prog_ignored_btn = self._btn(
            bar, "Aggiornamenti ignorati (0)", self._prog_show_ignored)
        self.prog_ignored_btn.pack(side=tk.LEFT, padx=6)
        self._prog_refresh_ignored_label()
        ttk.Label(frame,
                  text="Solo programmi realmente installati in questo PC, "
                       "tramite winget di Microsoft. Nessuna installazione "
                       "automatica: scegli tu. Con «Ignora aggiornamento» "
                       "un programma non viene piu' proposto in questa app "
                       "finche' non lo ripristini; non viene disinstallato "
                       "e gli aggiornamenti manuali fuori dall'app restano "
                       "possibili."
                  ).grid(row=2, column=0, sticky="w", pady=(6, 0))
        self.prog_tree, vsb = self._tree(
            frame, ("Programma", "Versione attuale", "Nuova versione", "ID"),
            (420, 170, 170, 300))
        self.prog_tree.grid(row=1, column=0, sticky="nsew")
        vsb.grid(row=1, column=1, sticky="ns")

    # -------------------------------------------------------------- helpers
    def _drain_log(self):
        try:
            while True:
                line = _log_queue.get_nowait()
                self.log_box.configure(state="normal")
                self.log_box.insert(tk.END, line + "\n")
                self.log_box.see(tk.END)
                self.log_box.configure(state="disabled")
        except queue.Empty:
            pass
        self.after(150, self._drain_log)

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
                    "Un'operazione è ancora in corso.\nChiudere comunque? "
                    "Un'installazione di Windows potrebbe continuare in "
                    "sottofondo: non spegnere il PC finché non finisce."):
                return
        self.destroy()

    def _restart_admin(self):
        if self.busy:
            return
        if not messagebox.askyesno(
                "Riavvia come amministratore",
                "Il programma verrà chiuso e riaperto con i permessi di "
                "amministratore (Windows ti chiederà conferma).\n"
                "Serve per installare aggiornamenti e driver.\n\nProcedere?"):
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
            "partita.\nUsa «Riavvia come amministratore» in alto a destra.")
        log(f"«{what}» non avviata: mancano i permessi di amministratore.")
        return False

    def _open_settings(self, uri):
        try:
            os.startfile(uri)
        except OSError as e:
            messagebox.showerror("Errore", f"Impossibile aprire: {e}")

    def _open_device_manager(self):
        # devmgmt.msc non e' un programma: va aperto tramite mmc.exe,
        # altrimenti Windows risponde WinError 193 (prova 2026-12-26).
        windir = os.environ.get("SystemRoot", r"C:\Windows")
        try:
            subprocess.Popen(
                [os.path.join(windir, "System32", "mmc.exe"),
                 os.path.join(windir, "System32", "devmgmt.msc")])
        except OSError as e:
            messagebox.showerror(
                "Errore",
                "Non sono riuscito ad aprire Gestione dispositivi.\n"
                "Puoi aprirla tu: tasto destro sul pulsante Start > "
                f"Gestione dispositivi.\n\nDettaglio: {e}")

    def _run_worker(self, status, fn):
        if self.busy:
            messagebox.showinfo("Attendi",
                                "Un'operazione è già in corso in un'altra "
                                "scheda. Aspetta che finisca.")
            return
        self.set_busy(True, status)

        def worker():
            try:
                fn()
            except Exception as e:
                log(f"✗ Errore: {e}")
            finally:
                self.after(0, lambda: self.set_busy(False, "Pronto."))

        threading.Thread(target=worker, daemon=True).start()

    @staticmethod
    def _update_kind(u):
        title = (u.get("Title") or "").lower()
        if u.get("BrowseOnly"):
            return "Facoltativo"
        if "preview" in title or "anteprima" in title:
            return "Anteprima (Preview)"
        return "Normale"

    def _confirm_updates(self, title, items, extra=""):
        lines = []
        for u in items:
            name = u.get("Model") or u.get("Title") or "—"
            kind = self._update_kind(u)
            eula = "" if u.get("EulaAccepted") else \
                " — richiede accettazione licenza (EULA), verrà accettata"
            lines.append(f"• {name} [{kind}]{eula}")
        text = (f"Verranno scaricati e installati SOLO questi "
                f"{len(items)} elementi selezionati:\n\n"
                + "\n".join(lines)
                + "\n\nPuò richiedere diversi minuti e potrebbe servire "
                  "riavviare il PC." + extra + "\n\nProcedere?")
        return messagebox.askyesno(title, text)

    def _install_updates(self, items, update_type, tree, data):
        """Installa uno alla volta; esiti onesti; i falliti restano."""
        ok = partial = failed = 0
        reboot = False
        for idx, u in enumerate(items, 1):
            name = u.get("Model") or u.get("Title") or "—"
            log(f"[{idx}/{len(items)}] Installazione: {name}")
            try:
                res = ps_install_update(u["UpdateID"], u["Revision"],
                                        update_type, name)
            except Exception as e:
                failed += 1
                log(f"  ✗ Fallito: {e}. Resta in elenco.")
                continue
            if res.get("status") == "not_found":
                failed += 1
                log("  ⚠ Non più presente in Windows Update (forse già "
                    "installato o sostituito). Resta in elenco finché "
                    "non ricerchi.")
                continue
            code = int(res.get("resultCode", 4))
            dl = int(res.get("downloadCode", 4))
            if res.get("rebootRequired"):
                reboot = True
            desc = RESULT_CODES.get(code, f"codice {code}")
            if code == 2 and dl == 2:
                ok += 1
                log(f"  ✓ Riuscito: {name}")
                iid = u.get("_iid")
                def remove(iid=iid):
                    data.pop(iid, None)
                    if iid and tree.exists(iid):
                        tree.delete(iid)
                self.after(0, remove)
            elif code == 3:
                partial += 1
                log(f"  ⚠ Riuscito solo in parte: {name}. Resta in elenco.")
            else:
                failed += 1
                log(f"  ✗ Installazione {desc} (download: "
                    f"{RESULT_CODES.get(dl, dl)}): {name}. Resta in elenco.")
        summary = (f"Riepilogo: {ok} riusciti, {partial} parziali, "
                   f"{failed} falliti su {len(items)} selezionati.")
        if reboot:
            summary += " È necessario riavviare il PC."
        log(summary)
        self.after(0, lambda: messagebox.showinfo("Installazione finita",
                                                  summary))

    # ---------------------------------------------------------- Windows Update
    def _wu_search(self):
        def fn():
            log("Ricerca aggiornamenti Windows in corso…")
            updates = ps_search_updates("Software")
            def apply():
                self.wu_data.clear()
                self.wu_tree.delete(*self.wu_tree.get_children())
                for u in updates:
                    iid = self.wu_tree.insert("", tk.END, values=(
                        u.get("Title") or "—",
                        u.get("KB") or "—",
                        u.get("SizeMB") or "n/d",
                        self._update_kind(u)))
                    u["_iid"] = iid
                    self.wu_data[iid] = u
                if updates:
                    log(f"Trovati {len(updates)} aggiornamenti. Seleziona "
                        "quelli da installare.")
                else:
                    log("Nessun aggiornamento in sospeso: Windows è aggiornato.")
            self.after(0, apply)
        self._run_worker("Ricerca aggiornamenti…", fn)

    def _wu_install(self):
        if self.busy:
            return
        selected = [self.wu_data[i] for i in self.wu_tree.selection()
                    if i in self.wu_data]
        if not selected:
            messagebox.showinfo("Info", "Seleziona almeno un aggiornamento "
                                        "dall'elenco.")
            return
        if not self._require_admin("Installa aggiornamenti"):
            return
        if not self._confirm_updates("Conferma installazione", selected):
            log("Installazione annullata da te.")
            return
        self._run_worker(
            "Installazione aggiornamenti…",
            lambda: self._install_updates(selected, "Software",
                                          self.wu_tree, self.wu_data))

    # ----------------------------------------------------------------- NVIDIA
    def _nvidia_open(self):
        url = self.latest_driver.get("url") or NVIDIA_DRIVERS_URL
        if not open_official_url(url):
            open_official_url(NVIDIA_DRIVERS_URL)

    def _nvidia_check(self):
        def fn():
            installed = get_installed_nvidia()
            if not installed:
                def fail():
                    self.gpu_var.set("GPU NVIDIA non rilevata "
                                     "(nvidia-smi non disponibile).")
                    self.drv_result_var.set(
                        "Verifica che la scheda NVIDIA e il suo driver "
                        "siano installati.")
                self.after(0, fail)
                log("GPU NVIDIA non rilevata tramite nvidia-smi.")
            else:
                name, version = installed
                log(f"GPU rilevata: {name}, driver installato {version}.")
                latest = None
                try:
                    latest = get_latest_nvidia_driver(name)
                except Exception as e:
                    log(f"Verifica online NVIDIA non riuscita: {e}")

                def apply(name=name, version=version, latest=latest):
                    self.gpu_var.set(f"GPU: {name}")
                    self.drv_inst_var.set(f"Driver installato: {version}")
                    if not latest or not latest.get("version"):
                        self.drv_latest_var.set(
                            "Ultimo driver WHQL: non verificabile online")
                        self.drv_result_var.set(
                            "Puoi controllare a mano dalla pagina ufficiale "
                            "NVIDIA con il pulsante qui sopra.")
                        return
                    self.latest_driver = latest
                    self.drv_latest_var.set(
                        f"Ultimo driver WHQL: {latest['version']} "
                        f"({latest.get('date') or 'data n/d'})")
                    inst_t, late_t = version_tuple(version), \
                        version_tuple(latest["version"])
                    if inst_t < late_t:
                        self.drv_result_var.set(
                            f"🔴 Disponibile il driver {latest['version']}. "
                            "Scaricalo solo dalla pagina ufficiale NVIDIA "
                            "e riavvia il PC dopo l'installazione.")
                    elif inst_t > late_t:
                        self.drv_result_var.set(
                            "🟢 Il driver installato è più recente "
                            "dell'ultimo WHQL trovato (possibile versione "
                            "hotfix/beta): non fare downgrade.")
                    else:
                        self.drv_result_var.set(
                            "🟢 Driver aggiornato all'ultima versione WHQL.")
                self.after(0, apply)

            # NVIDIA app
            try:
                local = get_installed_nvidia_app()
            except Exception as e:
                local = None
                log(f"Rilevamento NVIDIA app non riuscito: {e}")
            latest_app = None
            try:
                latest_app = get_latest_nvidia_app()
            except Exception as e:
                log(f"Verifica online NVIDIA app non riuscita: {e}")

            def apply_app(local=local, latest_app=latest_app):
                if local is None:
                    self.app_var.set("NVIDIA app: stato sconosciuto")
                    self.app_result_var.set("")
                    return
                if not local.get("installed"):
                    self.app_var.set("NVIDIA app: non installata")
                    self.app_result_var.set(
                        "Puoi scaricarla dalla pagina ufficiale NVIDIA "
                        "con il pulsante qui sopra, se ti serve.")
                    return
                ver = (local.get("version") or "").strip()
                self.app_var.set(f"NVIDIA app installata: {ver or 'versione n/d'}")
                if latest_app and ver:
                    if version_tuple(ver) < version_tuple(latest_app["version"]):
                        self.app_result_var.set(
                            f"🔴 NVIDIA app: disponibile la versione "
                            f"{latest_app['version']} dalla pagina ufficiale.")
                    elif version_tuple(ver) > version_tuple(latest_app["version"]):
                        self.app_result_var.set(
                            "🟢 NVIDIA app più recente di quella trovata "
                            "online: nessuna azione.")
                    else:
                        self.app_result_var.set("🟢 NVIDIA app aggiornata.")
                elif latest_app:
                    self.app_result_var.set(
                        f"Ultima NVIDIA app online: {latest_app['version']}.")
                else:
                    self.app_result_var.set(
                        "Verifica online NVIDIA app non riuscita.")
            self.after(0, apply_app)

        self._run_worker("Controllo NVIDIA…", fn)

    # --------------------------------------------------------------- Hardware
    def _hw_search(self):
        def fn():
            log("Ricerca driver su Windows Update…")
            updates = ps_search_updates("Driver")
            def apply():
                self.hw_data.clear()
                self.hw_tree.delete(*self.hw_tree.get_children())
                for u in updates:
                    name = u.get("Model") or u.get("Title") or "—"
                    new_date = u.get("NewDate") or ""
                    new_version = u.get("NewVersion") or ""
                    # Le voci chipset Intel con data 1968 sono solo
                    # file di riconoscimento (INF): nessuna versione,
                    # nessun miglioramento. Vanno dette come tali.
                    if new_date and new_date < "1990":
                        name += "  [solo riconoscimento chipset, non serve]"
                        new_date += " (data fittizia Intel)"
                    cur_version = u.get("CurrentVersion") or ""
                    cur_date = u.get("CurrentDate") or ""
                    # Confronto onesto: il proposto e' piu' nuovo,
                    # uguale o piu' vecchio dell'installato?
                    def vtuple(v):
                        return tuple(int(x) for x in v.split(".")
                                     if x.isdigit())
                    if new_date and new_date[:4] < "1990":
                        # Data 1968: file di solo riconoscimento Intel.
                        # Non e' un aggiornamento e non va detto nuovo,
                        # anche se il numero di versione sembra piu' alto.
                        new_version += "  (non è un aggiornamento)"
                    elif cur_version and new_version:
                        if vtuple(new_version) > vtuple(cur_version):
                            new_version += "  (più nuovo)"
                        elif vtuple(new_version) < vtuple(cur_version):
                            new_version += "  (più vecchio, non installare)"
                        else:
                            new_version += "  (uguale)"
                    iid = self.hw_tree.insert("", tk.END, values=(
                        name,
                        cur_version or "non rilevata",
                        cur_date or "non rilevata",
                        new_version or "non indicata da Windows Update",
                        new_date or "non indicata da Windows Update",
                        u.get("SizeMB") or "non indicata"))
                    u["_iid"] = iid
                    self.hw_data[iid] = u
                if updates:
                    log(f"Windows Update propone {len(updates)} driver per "
                        "l'hardware presente. Seleziona solo quelli che ti servono.")
                else:
                    log("Windows Update non propone driver in sospeso. "
                        "Non significa che manchi qualcosa: se tutto "
                        "funziona, va bene così.")
            self.after(0, apply)
        self._run_worker("Ricerca driver…", fn)

    def _restore_point(self):
        if self.busy or not self._require_admin("Crea punto di ripristino"):
            return
        if not messagebox.askyesno(
                "Crea punto di ripristino",
                "Viene salvata una fotografia delle impostazioni di "
                "Windows a cui tornare indietro se un driver crea "
                "problemi.\n\nProcedere?"):
            return

        def fn():
            if self._do_restore_point():
                self.after(0, lambda: messagebox.showinfo(
                    "Punto di ripristino", "Creato con successo."))
        self._run_worker("Creazione punto di ripristino…", fn)

    def _do_restore_point(self):
        log("Creazione punto di ripristino…")
        try:
            if create_restore_point():
                log("✓ Punto di ripristino creato.")
                return True
        except Exception as e:
            log(f"⚠ Punto di ripristino non creato: {e}")
        log("Possibili motivi: protezione sistema disattivata sul disco "
            "C:, oppure un punto di ripristino è già stato creato nelle "
            "ultime 24 ore (limite di Windows). Controlla cercando "
            "«Crea un punto di ripristino» nel menu Start.")
        return False

    def _hw_install(self):
        if self.busy:
            return
        selected = [self.hw_data[i] for i in self.hw_tree.selection()
                    if i in self.hw_data]
        if not selected:
            messagebox.showinfo("Info", "Seleziona almeno un driver "
                                        "dall'elenco.")
            return
        if not self._require_admin("Installa driver"):
            return
        names = "\n".join(f"• {u.get('Model') or u.get('Title')}"
                          for u in selected)
        answer = messagebox.askyesnocancel(
            "Installa driver selezionati",
            f"Driver da installare:\n\n{names}\n\n"
            "Prima di installare driver è consigliato un punto di "
            "ripristino.\n"
            "• Sì = crea il punto di ripristino e poi installa\n"
            "• No = installa senza punto di ripristino\n"
            "• Annulla = non fare niente")
        if answer is None:
            log("Installazione driver annullata da te.")
            return

        def fn():
            if answer:
                if not self._do_restore_point():
                    log("Installazione NON eseguita: punto di ripristino "
                        "non creato. Se vuoi procedere comunque, ripeti "
                        "e scegli «No».")
                    self.after(0, lambda: messagebox.showwarning(
                        "Installazione non eseguita",
                        "Il punto di ripristino non è stato creato, "
                        "quindi non ho installato niente."))
                    return
            self._install_updates(selected, "Driver",
                                  self.hw_tree, self.hw_data)
            log("Dopo l'installazione di driver, riavvia il PC.")

        self._run_worker("Installazione driver…", fn)

    def _hw_scan(self):
        def fn():
            log("Lettura hardware presente in questo PC…")
            items = scan_installed_hardware()
            items.sort(key=lambda d: (CLASS_LABELS.get(d.get("Class"), ""),
                                      d.get("Name") or ""))
            def apply():
                self.dev_tree.delete(*self.dev_tree.get_children())
                for d in items:
                    self.dev_tree.insert("", tk.END, values=(
                        d.get("Name") or "—",
                        CLASS_LABELS.get(d.get("Class"), d.get("Class") or "—"),
                        d.get("Manufacturer") or "—",
                        d.get("Version") or "—",
                        d.get("Date") or "—"))
                log(f"Elencati {len(items)} dispositivi presenti. "
                    "Nessun allarme per età: un driver datato non è di "
                    "per sé un problema.")
            self.after(0, apply)
        self._run_worker("Lettura hardware…", fn)

    # -------------------------------------------------------------- Programmi
    def _prog_search(self):
        def fn():
            log("Ricerca aggiornamenti programmi con winget…")
            items = winget_upgrades()
            if items is None:
                log("winget non trovato in questo PC.")
                self.after(0, lambda: messagebox.showinfo(
                    "winget non trovato",
                    "In questo PC manca winget, lo strumento Microsoft "
                    "per aggiornare i programmi.\n\nPer ottenerlo: apri "
                    "Microsoft Store, cerca «Programma di installazione "
                    "app» (App Installer) di Microsoft e installalo. "
                    "Poi riapri questo programma."))
                return
            visible, hidden = filter_ignored_updates(
                items, self.prog_ignored)
            def apply():
                self.prog_data.clear()
                self.prog_tree.delete(*self.prog_tree.get_children())
                for it in visible:
                    iid = self.prog_tree.insert("", tk.END, values=(
                        it["name"], it["current"], it["available"], it["id"]))
                    it["_iid"] = iid
                    self.prog_data[iid] = it
                if visible:
                    log(f"Trovati aggiornamenti per {len(visible)} programmi "
                        "installati. Seleziona quelli da aggiornare.")
                else:
                    log("Nessun aggiornamento da proporre per i programmi "
                        "installati (tra quelli gestiti da winget).")
                if hidden:
                    names = ", ".join(it["name"] for it in hidden)
                    log(f"Aggiornamenti ignorati da te e non proposti: "
                        f"{len(hidden)} ({names}). Puoi ripristinarli dal "
                        "pulsante «Aggiornamenti ignorati».")
                self._prog_refresh_ignored_label()
            self.after(0, apply)
        self._run_worker("Ricerca aggiornamenti programmi…", fn)

    def _prog_refresh_ignored_label(self):
        btn = getattr(self, "prog_ignored_btn", None)
        if btn is not None:
            btn.configure(
                text=f"Aggiornamenti ignorati ({len(self.prog_ignored)})")

    def _prog_save_ignored(self):
        """Salva gli ignorati; True se riuscito, altrimenti avvisa."""
        try:
            save_ignored_updates(self.prog_ignored)
            return True
        except OSError as e:
            messagebox.showerror(
                "Impossibile salvare gli aggiornamenti ignorati",
                "Non riesco a scrivere il file degli aggiornamenti "
                f"ignorati accanto all'app:\n{ignored_config_path()}\n\n"
                f"Errore: {e}\n\nSposta l'app in una cartella dove puoi "
                "scrivere (per esempio Documenti o Desktop) e riprova. "
                "Niente e' stato modificato.")
            log("Salvataggio aggiornamenti ignorati non riuscito: "
                f"{e}. Niente modificato.")
            return False

    def _prog_ignore_selected(self):
        if self.busy:
            return
        selected = [(i, self.prog_data[i])
                    for i in self.prog_tree.selection()
                    if i in self.prog_data]
        if not selected:
            messagebox.showinfo(
                "Info", "Seleziona prima il programma da ignorare "
                        "nell'elenco.")
            return
        lines = "\n".join(
            f"• {it['name']} ({it['id']}): "
            f"{it['current']} → {it['available']}"
            for _iid, it in selected)
        if not messagebox.askyesno(
                "Ignora aggiornamento",
                "Questi aggiornamenti non verranno piu' proposti in "
                "questa app finche' non li ripristini dal pulsante "
                f"«Aggiornamenti ignorati»:\n\n{lines}\n\n"
                "Il programma NON viene disinstallato e potrai sempre "
                "aggiornarlo a mano fuori da questa app.\n\nProcedere?"):
            log("Ignora aggiornamento annullato da te.")
            return
        backup = dict(self.prog_ignored)
        for _iid, it in selected:
            self.prog_ignored[it["id"]] = {
                "name": it["name"],
                "ignored_at": datetime.datetime.now().isoformat(
                    timespec="seconds"),
            }
        if not self._prog_save_ignored():
            self.prog_ignored = backup
            return
        for iid, it in selected:
            self.prog_data.pop(iid, None)
            if self.prog_tree.exists(iid):
                self.prog_tree.delete(iid)
            log(f"Aggiornamento ignorato da te: {it['name']} ({it['id']}). "
                "Non verra' piu' proposto finche' non lo ripristini.")
        self._prog_refresh_ignored_label()

    def _prog_show_ignored(self):
        if self.busy:
            return
        win = tk.Toplevel(self)
        win.title("Aggiornamenti ignorati")
        win.geometry("720x420")
        win.minsize(560, 320)
        win.transient(self)
        ttk.Label(
            win, text="Aggiornamenti che hai scelto di ignorare in questa "
                      "app. Ripristina quelli che vuoi vedere di nuovo "
                      "nella ricerca programmi.",
            wraplength=680, justify="left").pack(
                anchor="w", padx=12, pady=(12, 6))
        tree, vsb = self._tree(
            win, ("Programma", "ID", "Ignorato il"), (300, 240, 150))
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True,
                  padx=(12, 0), pady=6)
        vsb.pack(side=tk.LEFT, fill=tk.Y, pady=6)
        rows = {}

        def fill():
            rows.clear()
            tree.delete(*tree.get_children())
            for pid, info in sorted(
                    self.prog_ignored.items(),
                    key=lambda kv: kv[1].get("name", "").lower()):
                iid = tree.insert("", tk.END, values=(
                    info.get("name") or pid, pid,
                    (info.get("ignored_at") or "")[:10] or "—"))
                rows[iid] = pid
            self._prog_refresh_ignored_label()

        def restore(pids):
            if not pids:
                messagebox.showinfo(
                    "Info", "Seleziona almeno un aggiornamento ignorato "
                            "da ripristinare.", parent=win)
                return
            names = ", ".join(
                self.prog_ignored[pid].get("name") or pid for pid in pids)
            if not messagebox.askyesno(
                    "Ripristina aggiornamenti ignorati",
                    "Questi aggiornamenti torneranno a essere proposti "
                    f"nella ricerca programmi:\n\n{names}\n\nProcedere?",
                    parent=win):
                return
            backup = dict(self.prog_ignored)
            for pid in pids:
                self.prog_ignored.pop(pid, None)
            if not self._prog_save_ignored():
                self.prog_ignored = backup
                return
            for pid in pids:
                log(f"Aggiornamento ripristinato: {pid}. Premi «Cerca "
                    "aggiornamenti programmi» per vederlo di nuovo.")
            fill()

        bar = ttk.Frame(win)
        bar.pack(side=tk.BOTTOM, fill="x", padx=12, pady=10)
        ttk.Button(
            bar, text="↩ Ripristina selezionato",
            command=lambda: restore(
                [rows[i] for i in tree.selection() if i in rows])
        ).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(
            bar, text="↩ Ripristina tutti",
            command=lambda: restore(list(self.prog_ignored))
        ).pack(side=tk.LEFT, padx=6)
        ttk.Button(bar, text="Chiudi", command=win.destroy).pack(
            side=tk.RIGHT)
        fill()
        if not self.prog_ignored:
            ttk.Label(
                win, text="Nessun aggiornamento ignorato per ora.").pack(
                    anchor="w", padx=12, pady=(0, 8))

    def _prog_install(self):
        if self.busy:
            return
        selected = [self.prog_data[i] for i in self.prog_tree.selection()
                    if i in self.prog_data]
        if not selected:
            messagebox.showinfo("Info", "Seleziona almeno un programma "
                                        "dall'elenco.")
            return
        lines = "\n".join(
            f"• {it['name']}: {it['current']} → {it['available']}"
            for it in selected)
        if not messagebox.askyesno(
                "Conferma aggiornamento programmi",
                "Verranno aggiornati SOLO questi programmi, uno alla "
                f"volta:\n\n{lines}\n\n"
                "Chiudi i programmi aperti prima di aggiornarli. "
                "Windows potrebbe chiedere conferma per alcuni.\n\n"
                "Procedere?"):
            log("Aggiornamento programmi annullato da te.")
            return

        def fn():
            ok = failed = 0
            for idx, it in enumerate(selected, 1):
                log(f"[{idx}/{len(selected)}] Aggiornamento {it['name']}…")
                try:
                    rc, tail = winget_install(it)
                except Exception as e:
                    failed += 1
                    log(f"  ✗ {it['name']}: errore {e}. Resta in elenco.")
                    continue
                if rc == 0:
                    ok += 1
                    log(f"  ✓ {it['name']} aggiornato.")
                    iid = it.get("_iid")
                    def remove(iid=iid):
                        self.prog_data.pop(iid, None)
                        if iid and self.prog_tree.exists(iid):
                            self.prog_tree.delete(iid)
                    self.after(0, remove)
                else:
                    failed += 1
                    log(f"  ✗ {it['name']} non aggiornato (codice {rc}). "
                        "Resta in elenco.")
                    if tail:
                        log("    " + tail.replace("\n", "\n    "))
            summary = (f"Programmi: {ok} aggiornati, {failed} non riusciti "
                       f"su {len(selected)} selezionati.")
            log(summary)
            self.after(0, lambda: messagebox.showinfo(
                "Aggiornamento programmi finito", summary))

        self._run_worker("Aggiornamento programmi…", fn)


if __name__ == "__main__":
    app = SuiteApp()
    app.mainloop()
