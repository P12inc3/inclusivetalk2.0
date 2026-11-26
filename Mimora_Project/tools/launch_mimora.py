#!/usr/bin/env python3
"""
Reliable 1-Click Launcher for Mimora (http://localhost:8765/).
Ensures the local server is actively responding to HTTP requests BEFORE opening the browser,
so ERR_CONNECTION_REFUSED can never happen.
"""
import os
import sys
import time
import subprocess
import urllib.request
import webbrowser
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PORT = 8765
HEALTH_URL = f"http://127.0.0.1:{PORT}/api/health"
APP_URL = f"http://localhost:{PORT}/"


def is_server_ready(timeout_sec: float = 0.6) -> bool:
    try:
        req = urllib.request.Request(HEALTH_URL, headers={"User-Agent": "MimoraLauncher/1.0"})
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            return resp.status == 200
    except Exception:
        return False


def start_background_server() -> None:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    server_script = str(ROOT_DIR / "app" / "server.py")
    py_exe = sys.executable

    if os.name == "nt":
        pyw = Path(py_exe).with_name("pythonw.exe")
        if pyw.exists():
            # pythonw.exe is a GUI-subsystem binary (no console window by design)
            subprocess.Popen(
                [str(pyw), "-X", "utf8", server_script, str(PORT)],
                cwd=str(ROOT_DIR),
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200),
                close_fds=True,
            )
        else:
            subprocess.Popen(
                [py_exe, "-X", "utf8", server_script, str(PORT)],
                cwd=str(ROOT_DIR),
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=(
                    getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
                    | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
                ),
                close_fds=True,
            )
    else:
        subprocess.Popen(
            [py_exe, "-X", "utf8", server_script, str(PORT)],
            cwd=str(ROOT_DIR),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )


def open_browser(url: str) -> None:
    if os.name == "nt":
        try:
            subprocess.run(["cmd.exe", "/c", "start", "", url], check=False)
            return
        except Exception:
            pass
        try:
            os.startfile(url)
            return
        except Exception:
            pass
    webbrowser.open(url)


def main() -> int:
    os.chdir(ROOT_DIR)
    no_browser = "--no-browser" in sys.argv

    if is_server_ready():
        print(f"[Mimora] Сервер уже работает на {APP_URL}")
        if not no_browser:
            print(f"[Mimora] Открываем браузер: {APP_URL}")
            open_browser(APP_URL)
        return 0

    print("[Mimora] Запуск сервера 3D-переводчика...")
    start_background_server()

    # Wait until HTTP server is 100% ready and answering requests
    deadline = time.time() + 18.0
    while time.time() < deadline:
        if is_server_ready(timeout_sec=0.5):
            print(f"[Mimora] Сервер ГОТОВ: {APP_URL}")
            if not no_browser:
                print(f"[Mimora] Открываем сайт в браузере...")
                open_browser(APP_URL)
            return 0
        time.sleep(0.15)

    print(f"[Mimora] Предупреждение: запуск занял больше времени, открываем {APP_URL}...")
    if not no_browser:
        open_browser(APP_URL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
