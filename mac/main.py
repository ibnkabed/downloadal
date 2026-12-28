"""Downloadal for Mac: installs iPhone apps (IPA files the user downloads) from a Mac with a free Apple Account,
and renews them.

The same core as Downloadal for Windows (app/dl: the library, the manager, the local server and the page, and the
signing engine dlcore built for macOS), in a normal Mac window. Closing the window only minimizes it to the Dock,
so the renewals keep running; Quit (Cmd+Q) stops the app. «Keep running» writes a LaunchAgent that starts it at
login, minimized; without it a daily LaunchAgent renews (`--renew-due`, no window) and closing the window quits. A second start only shows the window of the copy that is already running. `--selftest` checks the build.
"""
from __future__ import annotations

import fcntl
import json
import logging
import os
import plistlib
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from logging.handlers import RotatingFileHandler
from pathlib import Path

if not getattr(sys, "frozen", False):          # from the source tree: the shared core of the Windows app
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from dl import paths  # noqa: E402
from dl.manager import TASK_HOUR  # noqa: E402
from dl.paths import APP_NAME, DATA, LOGS  # noqa: E402

LOCK = DATA / "running.lock"
SESSION = DATA / "session.json"
PREFERRED_PORT = 47931
AGENT_ID = "io.github.ibnkabed.downloadal"
AGENT = Path.home() / "Library" / "LaunchAgents" / f"{AGENT_ID}.plist"
DAILY_ID = f"{AGENT_ID}.renew"
DAILY = AGENT.with_name(f"{DAILY_ID}.plist")
WIDTH, HEIGHT = 420, 640

log = logging.getLogger("dl.mac")


def _setup_logging() -> None:
    handler = RotatingFileHandler(LOGS / "downloadal.log", maxBytes=1_000_000, backupCount=1, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, handlers=[handler], format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    for noisy in ("asyncio", "uvicorn.access", "pywebview"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def _free_port() -> int:
    for port in (PREFERRED_PORT, 0):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return s.getsockname()[1]
            except OSError:
                continue
    raise OSError("no free local port")


def _show_running_copy() -> None:
    try:
        session = json.loads(SESSION.read_text(encoding="utf-8"))
        request = urllib.request.Request(f"http://127.0.0.1:{int(session['port'])}/api/window/show", data=b"{}",
                                         method="POST", headers={"x-dl": str(session["secret"]),
                                                                 "Content-Type": "application/json"})
        urllib.request.urlopen(request, timeout=5).close()
    except Exception:  # noqa: BLE001
        pass


def _agent(path: Path, label: str, args: list[str], extra: dict, on: bool) -> bool:
    """Writes or removes a LaunchAgent; True when its file changed."""
    try:
        if not on:
            existed = path.exists()
            path.unlink(missing_ok=True)
            return existed
        data = plistlib.dumps({"Label": label, "ProgramArguments": [sys.executable, *args], "RunAtLoad": True,
                               "ProcessType": "Interactive", **extra})
        if path.exists() and path.read_bytes() == data:
            return False
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return True
    except OSError as error:
        log.warning("could not change %s: %s", label, error)
        return False


def _launchctl(*args: str) -> None:
    done = subprocess.run(["launchctl", *args], capture_output=True, timeout=20)
    log.info("launchctl %s: exit %s", args[0], done.returncode)


def background(manager) -> None:
    """Either Downloadal opens at login, minimized, and stays; or a daily agent opens it without a window, renews
    and closes (it also looks at login, for a day the Mac was off). Neither when automatic renewal is off."""
    if not getattr(sys, "frozen", False):
        return
    stay, renew = bool(manager.settings.get("autostart")), bool(manager.settings.get("auto_renew", True))
    _agent(AGENT, AGENT_ID, ["--background"], {}, stay)
    daily = renew and not stay
    changed = _agent(DAILY, DAILY_ID, ["--renew-due"],
                     {"StartCalendarInterval": {"Hour": TASK_HOUR, "Minute": 0}}, daily)
    # Unloading the agent this copy was started by would end this copy: then it takes effect at the next login.
    if changed and os.environ.get("XPC_SERVICE_NAME") != DAILY_ID:
        try:
            _launchctl("bootout", f"gui/{os.getuid()}/{DAILY_ID}")
            if daily:
                _launchctl("bootstrap", f"gui/{os.getuid()}", str(DAILY))
        except (OSError, subprocess.SubprocessError) as error:
            log.warning("launchctl: %s", error)


class NoWindow:
    """The daily agent's copy shows no window until the user opens Downloadal meanwhile."""

    def __init__(self):
        self.asked, self.real = threading.Event(), None

    def show(self) -> None:
        self.asked.set()
        if self.real:
            self.real.show()

    def hide(self) -> None:
        if self.real:
            self.real.hide()

    def pick_ipa(self) -> str | None:
        return self.real.pick_ipa() if self.real else None

    def wait(self, manager) -> bool:
        """True when the user asked for the window, False when the work is over. An app that needs the user was told
        in a notification, so the copy does not stay for it."""
        while not self.asked.wait(1):
            if manager.rounds and not manager.busy() and not manager.due(pause=False):
                return False
        return True


class MacWindow:
    """The page in a normal Mac window; the server calls show(), hide() and pick_ipa() like the Windows flyout's."""

    def __init__(self, url: str, start_hidden: bool, stays):
        self.stays = stays                             # whether closing the window keeps the program running
        self.url, self.start_hidden, self.window, self.quitting = url, start_hidden, None, False

    def show(self) -> None:
        if self.window:
            self.window.restore()
            self.window.show()

    def hide(self) -> None:
        if self.window:
            self.window.minimize()

    def toggle(self) -> None:
        self.show()

    def pick_ipa(self) -> str | None:
        if self.window is None:
            return None
        import webview
        try:
            picked = self.window.create_file_dialog(webview.OPEN_DIALOG, file_types=("iPhone app (*.ipa)",))
        except Exception:  # noqa: BLE001
            log.exception("file dialog")
            return None
        return picked[0] if picked else None

    def quit(self) -> None:
        self.quitting = True
        if self.window:
            self.window.destroy()

    def _closing(self):
        if self.quitting or not self.stays():
            return True
        threading.Thread(target=self.hide, daemon=True).start()
        return False                                   # keep running for the renewals: minimize instead

    def run(self) -> None:
        import webview

        self.window = webview.create_window(APP_NAME, self.url, width=WIDTH, height=HEIGHT, resizable=True,
                                            min_size=(380, 520), minimized=self.start_hidden,
                                            background_color="#F5F6F8")
        self.window.events.closing += self._closing
        webview.start(private_mode=False, storage_path=str(DATA / "webview"))


def selftest() -> int:
    """Imports everything the build needs and asks the signing engine for its version."""
    result = {"ok": True, "version": paths.VERSION, "platform": sys.platform}
    try:
        import uvicorn  # noqa: F401
        import webview  # noqa: F401

        from dl import core, library, manager, notify, reconnect, server  # noqa: F401
        assert (paths.STATIC / "index.html").exists(), "the page is missing"
        version = core.run_simple(["version"])
        assert version.get("event") == "version", version
        result["core"] = version.get("version")
        assert library.downloads_folder() == Path.home() / "Downloads"
    except Exception as error:  # noqa: BLE001
        result = {"ok": False, "error": f"{error.__class__.__name__}: {error}"}
    (DATA / "selftest.json").write_text(json.dumps(result), encoding="utf-8")
    print(json.dumps(result))
    return 0 if result["ok"] else 1


def main(argv: list[str]) -> int:
    paths.ensure()
    if "--selftest" in argv:
        return selftest()
    lock = open(LOCK, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        if "--renew-due" not in argv:                  # the running copy renews by itself
            _show_running_copy()
        return 0
    _setup_logging()

    from dl.manager import Manager

    manager = Manager()
    by_agent = "--renew-due" in argv
    if by_agent and not manager.due():
        return 0

    import uvicorn

    from dl import notify
    from dl.server import build_app

    port, secret = _free_port(), secrets.token_urlsafe(24)
    SESSION.write_text(json.dumps({"port": port, "secret": secret}), encoding="utf-8")
    os.chmod(SESSION, 0o600)
    manager.tell = notify.tell
    background(manager)
    real = MacWindow(f"http://127.0.0.1:{port}/", start_hidden="--background" in argv,
                     stays=lambda: manager.settings.get("autostart") or manager.busy())
    window = NoWindow() if by_agent else real

    threading.Thread(target=manager.run_renewals, name="renewals", daemon=True).start()
    manager.on_added.append(lambda added: window.show())      # a new IPA in Downloads: show it at once
    threading.Thread(target=manager.run_watch, name="watch", daemon=True).start()

    app = build_app(manager, window=window, secret=secret, background=background)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None, access_log=False))
    server_thread = threading.Thread(target=server.run, name="server", daemon=True)
    server_thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.1)
    try:
        if not by_agent:
            real.run()                # blocks until Quit
        elif window.wait(manager):
            window.real = real
            real.run()
    finally:
        manager.stop()
        server.should_exit = True
        server_thread.join(10)
        try:
            SESSION.unlink()
        except OSError:
            pass
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
