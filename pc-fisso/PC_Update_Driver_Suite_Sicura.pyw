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

APP_VERSION = "2.1.0"
IGNORED_CONFIG_NAME = "pc-update-driver-suite-ignorati.json"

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
