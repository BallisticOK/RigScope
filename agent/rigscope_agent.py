"""RigScope Companion: read this PC's hardware, show it, and send it when asked.

Standard library only. It never runs in the background, takes commands from the server
or changes Windows settings. `--print` shows what would be sent and exits.
"""

import argparse
import contextlib
import ctypes
import json
import os
import re
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from ctypes import wintypes
from pathlib import Path
from urllib.parse import urlsplit

VERSION = "1.0.0"
FOLDER = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
STORE = Path(os.getenv("LOCALAPPDATA", ".")) / "RigScope" / "device.json"
VIRTUAL = re.compile(
    r"virtual|parsec|\bidd\b|remote|basic (display|render)|mirage|displaylink|citrix"
    r"|vmware|hyper-v|virtualbox|spacedesk",
    re.IGNORECASE,
)
RAM_TYPES = {20: "DDR", 21: "DDR2", 24: "DDR3", 26: "DDR4", 27: "LPDDR"}
RAM_TYPES |= {28: "LPDDR2", 29: "LPDDR3", 30: "LPDDR4", 34: "DDR5", 35: "LPDDR5"}
LABELS = {
    "cpu": "CPU",
    "gpu": "GPU",
    "memory": "Memory",
    "storage": "Storage",
    "motherboard": "Motherboard",
    "resolution": "Display",
}


class Problem(Exception):
    """A message that is safe to show."""


def cpu_name(text):
    text = re.sub(r"\((?:R|TM|C)\)", " ", text or "", flags=re.IGNORECASE)
    text = re.sub(r"\s*(?:CPU\s*)?@.*$", "", text)
    text = re.sub(r"^\d+th Gen\s+", "", text.strip())
    text = re.sub(
        r"\s+(?:\w+-Core Processor|with Radeon.*|w/ Radeon.*|CPU|Processor)\s*$",
        "",
        text,
    )
    return " ".join(text.split())


def gpu_name(card):
    name = re.sub(r"\((?:R|TM|C)\)", " ", card["name"], flags=re.IGNORECASE)
    name = " ".join(name.split())
    size = round((card.get("bytes") or 0) / 1024**3)
    # Shared-memory graphics report a small carve-out that is not a model size.
    if size >= 2 and not re.search(r"\d\s*GB", name, re.IGNORECASE):
        name += f" {size}GB"
    return name


def driver(card):
    """NVIDIA's public version is the last five digits of the Windows version."""
    text = card.get("driver") or ""
    digits = text.replace(".", "")
    if "nvidia" in card["name"].casefold() and len(digits) >= 5:
        return f"{digits[-5:-2]}.{digits[-2:]}"
    return text


def size_label(count):
    size = count / 1e9
    return f"{size / 1000:.3g}TB" if size >= 950 else f"{round(size)}GB"


def board_name(board):
    maker = re.sub(
        r"\b(?:technology|corporation|corp|company|computer|international|inc|co|ltd"
        r"|asustek|micro-star)\b[.,]*",
        lambda m: {"asustek": "ASUS", "micro-star": "MSI"}.get(m[0].lower(), ""),
        board.get("Manufacturer") or "",
        flags=re.IGNORECASE,
    )
    words = (maker + " " + (board.get("Product") or "")).replace(",", " ").split()
    return " ".join(words) or "Unknown"


def summarise(raw, screen=None):
    """Turn Windows' answers into the fields of a RigScope PC."""
    parts = {"form": "Laptop" if raw.get("laptop") else "Desktop"}
    cpu = (raw.get("cpu") or [{}])[0]
    if not cpu.get("Name"):
        raise Problem("Windows did not report a CPU model.")
    parts["cpu_cores"] = cpu.get("NumberOfCores")
    parts["cpu_threads"] = cpu.get("NumberOfLogicalProcessors")
    parts["cpu_mhz"] = cpu.get("MaxClockSpeed")

    cards = [g for g in raw.get("gpu") or [] if g.get("name")]
    cards = [g for g in cards if not VIRTUAL.search(g["name"])]
    if not cards:
        raise Problem("Windows did not report a graphics card. Check its driver.")
    cards.sort(key=lambda g: (g.get("bytes") or 0, bool(g.get("active"))), reverse=True)
    main = cards[0]
    parts["vram_gb"] = round((main.get("bytes") or 0) / 1024**3) or None
    parts["gpu_driver"] = driver(main)[:80]
    parts["other_gpus"] = ", ".join(gpu_name(g) for g in cards[1:])[:160]

    modules = [m for m in raw.get("ram") or [] if m.get("Capacity")]
    sizes = [round(m["Capacity"] / 1024**3) for m in modules]
    memory = "Unknown"
    if modules:
        kind = RAM_TYPES.get(modules[0].get("SMBIOSMemoryType"), "")
        speed = modules[0].get("ConfiguredClockSpeed") or modules[0].get("Speed")
        parts |= {"ram_gb": sum(sizes), "ram_modules": len(sizes)}
        parts |= {"ram_type": kind, "ram_mhz": speed}
        layout = (
            f"{len(sizes)}×{sizes[0]}GB"
            if len(set(sizes)) == 1
            else "+".join(f"{x}GB" for x in sizes)
        )
        rate = f"{kind}-{speed}" if kind and speed else kind
        memory = f"{sum(sizes)}GB {rate}".strip() + f" · {layout}"

    drives = []
    for d in raw.get("disk") or []:
        if d.get("bus") in ("USB", "SD", "MMC", "File Backed Virtual", "iSCSI"):
            continue
        media = d.get("media") if d.get("media") in ("SSD", "HDD") else ""
        kind = "NVMe SSD" if d.get("bus") == "NVMe" else media or "Drive"
        drives.append((kind == "HDD", f"{size_label(d['bytes'])} {kind}", d))
    drives.sort(key=lambda d: (d[0], -d[2]["bytes"]))
    parts["drives"] = "; ".join(f"{d['name']} ({label})" for _, label, d in drives)[
        :400
    ]
    system = raw.get("os") or {}
    caption = (system.get("Caption") or "").replace("Microsoft ", "")
    parts["os"] = f"{caption} (build {system.get('BuildNumber')})" if caption else ""
    parts["bios"] = str((raw.get("bios") or {}).get("SMBIOSBIOSVersion") or "")[:80]
    if screen:
        parts["refresh_hz"] = screen[2]
    return {
        "cpu": cpu_name(cpu["Name"])[:160],
        "gpu": gpu_name(main)[:160],
        "memory": memory[:160],
        "storage": (" + ".join(label for _, label, _ in drives) or "Unknown")[:160],
        "motherboard": board_name(raw.get("board") or {})[:160],
        "resolution": f"{screen[0]}x{screen[1]}" if screen else "1920x1080",
        "parts": {k: v for k, v in parts.items() if v not in (None, "", 0)},
    }


class Mode(ctypes.Structure):
    _fields_ = [
        ("name", ctypes.c_wchar * 32),
        ("head", ctypes.c_ushort * 4),
        ("fields", ctypes.c_ulong),
        ("position", ctypes.c_long * 2),
        ("display", ctypes.c_ulong * 2),
        ("printer", ctypes.c_short * 5),
        ("form", ctypes.c_wchar * 32),
        ("pixels", ctypes.c_ushort),
        ("bits", ctypes.c_ulong),
        ("width", ctypes.c_ulong),
        ("height", ctypes.c_ulong),
        ("flags", ctypes.c_ulong),
        ("rate", ctypes.c_ulong),
        ("rest", ctypes.c_ulong * 8),
    ]


def screen():
    """Main display mode, unaffected by Windows scaling."""
    mode = Mode()
    mode.head[2] = ctypes.sizeof(Mode)
    if not ctypes.windll.user32.EnumDisplaySettingsW(None, -1, ctypes.byref(mode)):
        return None
    rate = mode.rate if mode.rate > 1 else None
    return (mode.width, mode.height, rate) if mode.width else None


def detect():
    shell = Path(os.environ["SYSTEMROOT"]) / "System32/WindowsPowerShell/v1.0"
    command = [shell / "powershell.exe", "-NoProfile", "-NonInteractive"]
    command += ["-ExecutionPolicy", "Bypass", "-File", FOLDER / "detect.ps1"]
    try:
        done = subprocess.run(
            command,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=60,
            creationflags=subprocess.CREATE_NO_WINDOW,
            check=False,
        )
        raw = json.loads(done.stdout.decode("utf-8-sig"))
    except (OSError, ValueError, subprocess.TimeoutExpired):
        raise Problem("Windows could not list this PC's hardware.") from None
    return summarise(raw, screen())


class Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]


def protect(value, undo=False):
    """Encrypt with the signed-in Windows account, so a copied file is useless."""
    buffer = ctypes.create_string_buffer(value, len(value))
    source = Blob(len(value), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    result = Blob()
    crypt = ctypes.windll.crypt32
    call = crypt.CryptUnprotectData if undo else crypt.CryptProtectData
    if not call(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(result)):
        raise Problem("Windows could not protect this PC's connection key.")
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        free = ctypes.windll.kernel32.LocalFree
        free.argtypes = [ctypes.c_void_p]
        free(ctypes.cast(result.data, ctypes.c_void_p))


def load():
    try:
        saved = json.loads(STORE.read_text("utf8"))
        token = protect(bytes.fromhex(saved["key"]), undo=True).decode()
        return {"server": checked(saved["server"]), "token": token, "pc": saved["pc"]}
    except (OSError, ValueError, KeyError, TypeError, Problem):
        return None


def save(server, token, pc):
    STORE.parent.mkdir(parents=True, exist_ok=True)
    key = protect(token.encode()).hex()
    STORE.write_text(json.dumps({"server": server, "key": key, "pc": pc}), "utf8")


def checked(server):
    parts = urlsplit(server)
    local = parts.scheme == "http" and parts.hostname in ("127.0.0.1", "localhost")
    if not parts.hostname or parts.username or not (parts.scheme == "https" or local):
        raise Problem("That link is not a secure RigScope address.")
    return f"{parts.scheme}://{parts.netloc}"


def pairing(link):
    parts = urlsplit(link.strip())
    code = parts.fragment.removeprefix("pair=")
    if not re.fullmatch(r"[\w-]{20,64}", code):
        raise Problem("Paste the whole connection link from your RigScope page.")
    return checked(link.strip()), code


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def call(server, path, body, token=None):
    headers = {
        "Content-Type": "application/json",
        "X-RigScope": "1",
        "User-Agent": f"RigScope-Companion/{VERSION}",
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(
        f"{server}/api/agent/{path}", json.dumps(body).encode(), headers
    )
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=20) as r:
            return json.loads(r.read(100_000))
    except urllib.error.HTTPError as e:
        try:
            detail = str(json.loads(e.read(10_000))["detail"])
        except (ValueError, KeyError, TypeError):
            detail = f"The server answered with status {e.code}."
        raise Problem(detail) from None
    except (OSError, ValueError):
        raise Problem("RigScope could not be reached. Check your connection.") from None


def connect(link, hardware):
    server, code = pairing(link)
    body = {"code": code, "agent": VERSION, "hardware": hardware}
    reply = call(server, "enroll", body)
    save(server, reply["token"], reply["pc"])
    return f"Done! {reply['pc']} is saved in RigScope."


def sync(saved, hardware):
    body = {"agent": VERSION, "hardware": hardware}
    reply = call(saved["server"], "sync", body, saved["token"])
    if reply["changed"]:
        names = ", ".join(LABELS[k] for k in reply["changed"])
        return f"Changed: {names}. Open RigScope to confirm it."
    return "No hardware changes since last time."


def window():
    import tkinter as tk
    from tkinter import messagebox, ttk

    with contextlib.suppress(OSError, AttributeError):
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    back, card, ink, mint, muted = "#0b0e10", "#13181a", "#eff3f3", "#62ebd1", "#a4afb2"
    root = tk.Tk()
    root.title("RigScope Companion")
    root.configure(bg=back, padx=24, pady=20)
    root.resizable(False, False)
    zoom = root.winfo_fpixels("1i") / 96
    wrap = int(430 * zoom)

    def label(parent, text="", color=ink, size=10, **options):
        options = {"bg": parent["bg"], "justify": "left", "anchor": "w"} | options
        return tk.Label(parent, text=text, fg=color, font=("Segoe UI", size), **options)

    def button(parent, text, action, main=False):
        colors = {"bg": mint, "fg": "#08211e"} if main else {"bg": card, "fg": ink}
        return tk.Button(
            parent,
            text=text,
            command=action,
            font=("Segoe UI Semibold", 10),
            relief="flat",
            padx=14,
            pady=7,
            cursor="hand2",
            **colors,
        )

    label(root, "RigScope Companion", size=17).pack(fill="x")
    label(
        root,
        "Reads your hardware models so you don't have to type them. "
        "Nothing is sent until you press the button.",
        muted,
        wraplength=wrap,
    ).pack(fill="x", pady=(2, 14))
    panel = tk.Frame(root, bg=card, padx=16, pady=12)
    panel.pack(fill="x")
    status = label(root, "Reading your hardware…", mint, wraplength=wrap)
    status.pack(fill="x", pady=(12, 4))
    actions = tk.Frame(root, bg=back)
    actions.pack(fill="x")
    state = {"hardware": None}

    def background(work, done):
        def run():
            try:
                result = work()
            except Problem as e:
                result = e
            except Exception:  # noqa: BLE001
                result = Problem("Something went wrong. Please try again.")
            root.after(0, done, result)

        threading.Thread(target=run, daemon=True).start()

    def send(work, press):
        press.configure(state="disabled")
        status.configure(text="Sending…", fg=mint)

        def done(result):
            failed = isinstance(result, Problem)
            if not failed:
                controls()
            elif press.winfo_exists():
                press.configure(state="normal")
            status.configure(text=str(result), fg="#ffac97" if failed else mint)

        background(work, done)

    def controls():
        for child in actions.winfo_children():
            child.destroy()
        saved = load()
        if saved:
            host = urlsplit(saved["server"]).hostname
            label(
                actions, f"Connected to {host} as {saved['pc']}", muted, wraplength=wrap
            ).pack(fill="x", pady=(0, 8))
            line = tk.Frame(actions, bg=back)
            line.pack(fill="x")
            check = button(
                line,
                "Check for changes",
                lambda: send(lambda: sync(saved, state["hardware"]), check),
                True,
            )
            check.pack(side="left")

            def forget():
                if messagebox.askyesno(
                    "Disconnect",
                    "Forget this connection? Your saved PC stays in RigScope. "
                    "Remove the device on your Profile page as well.",
                ):
                    STORE.unlink(missing_ok=True)
                    status.configure(text="Disconnected.", fg=mint)
                    controls()

            button(line, "Disconnect", forget).pack(side="left", padx=8)
            return
        label(actions, "Connection link from your RigScope Profile page", muted).pack(
            fill="x"
        )
        entry = ttk.Entry(actions, font=("Segoe UI", 11))
        entry.pack(fill="x", pady=(4, 10), ipady=5)
        entry.focus()

        def go(_=None):
            link = entry.get()
            send(lambda: connect(link, state["hardware"]), press)

        press = button(actions, "Send my specs to RigScope", go, True)
        press.pack(anchor="w")
        entry.bind("<Return>", go)

    def ready(result):
        if isinstance(result, Problem):
            status.configure(text=str(result), fg="#ffac97")
            return
        state["hardware"] = result
        rows = [(LABELS[k], result[k]) for k in LABELS]
        extra = result["parts"]
        rows.append(("Windows", extra.get("os", "Unknown")))
        for i, (name, value) in enumerate(rows):
            label(panel, name, muted).grid(row=i, column=0, sticky="nw", pady=3)
            label(panel, value, wraplength=int(300 * zoom)).grid(
                row=i, column=1, sticky="w", padx=(16, 0), pady=3
            )
        more = "Also sent: driver and BIOS versions, cores, clocks, refresh rate, drive models."
        label(panel, more, muted, 9, wraplength=wrap).grid(
            row=len(rows), column=0, columnspan=2, sticky="w", pady=(8, 0)
        )
        status.configure(text="Check these look right, then send them.")
        controls()

    background(detect, ready)
    root.mainloop()


def self_test():
    """Check the packaged file: window toolkit, bundled script and encryption."""
    import tkinter

    tkinter.Tk().destroy()
    if not (FOLDER / "detect.ps1").is_file():
        raise SystemExit(1)
    if protect(protect(b"check"), undo=True) != b"check":
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--print", action="store_true", help="show the data and exit")
    parser.add_argument("--connect", metavar="LINK", help="send without a window")
    parser.add_argument("--sync", action="store_true", help="check for changes")
    parser.add_argument("--self-test", action="store_true", help=argparse.SUPPRESS)
    options = parser.parse_args()
    if options.self_test:
        self_test()
        return
    if not (options.print or options.connect or options.sync):
        window()
        return
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf8")
    try:
        found = detect()
        if options.print:
            print(json.dumps(found, indent=2, ensure_ascii=False))
        elif options.connect:
            print(connect(options.connect, found))
        elif saved := load():
            print(sync(saved, found))
        else:
            raise Problem("This PC is not connected yet.")
    except Problem as e:
        raise SystemExit(str(e)) from None


if __name__ == "__main__":
    main()
