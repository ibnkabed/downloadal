"""Downloadal for Mac: installs iPhone apps (IPA files the user downloads) from a Mac with a free Apple Account,
and renews them.

The same core as Downloadal for Windows (app/dl: the library, the manager, the local server and the page, and the
signing engine dlcore built for macOS), in a normal Mac window. Closing the window only minimizes it to the Dock,
so the renewals keep running; Quit (Cmd+Q) stops the app. «Open at login» writes a LaunchAgent that starts it
minimized. A second start only shows the window of the copy that is already running. `--selftest` checks the build.
"""
from __future__ import annotations

import fcntl
import json
import logging
import os
import plistlib
import secrets
import socket
import sys
import threading
import time
import urllib.request
from logging.handlers import RotatingFileHandler
from pathlib import Path

if not getattr(sys, "frozen", False):          # from the source tree: the shared core of the Windows app
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from dl import paths  # noqa: E402
from dl.paths import APP_NAME, DATA, LOGS  # noqa: E402

LOCK = DATA / "running.lock"
SESSION = DATA / "session.json"
PREFERRED_PORT = 47931
AGENT_ID = "io.github.ibnkabed.downloadal"
AGENT = Path.home() / "Library" / "LaunchAgents" / f"{AGENT_ID}.plist"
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


def set_autostart(on: bool) -> None:
    """A LaunchAgent that opens Downloadal at login, minimized, so the apps are renewed without opening it."""
    if not getattr(sys, "frozen", False):
        return
    try:
        if not on:
            AGENT.unlink(missing_ok=True)
            return
        agent = {"Label": AGENT_ID, "ProgramArguments": [sys.executable, "--background"], "RunAtLoad": True,
                 "ProcessType": "Interactive"}
        data = plistlib.dumps(agent)
        if not AGENT.exists() or AGENT.read_bytes() != data:
            AGENT.parent.mkdir(parents=True, exist_ok=True)
            AGENT.write_bytes(data)
    except OSError as error:
        log.warning("could not change the login item: %s", error)


class MacWindow:
    """The page in a normal Mac window; the server calls show(), hide() and pick_ipa() like the Windows flyout's."""

    def __init__(self, url: str, start_hidden: bool):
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
        if self.quitting:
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

        from dl import core, library, manager, server  # noqa: F401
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
        _show_running_copy()
        return 0
    _setup_logging()

    import uvicorn

    from dl.manager import Manager
    from dl.server import build_app

    port, secret = _free_port(), secrets.token_urlsafe(24)
    SESSION.write_text(json.dumps({"port": port, "secret": secret}), encoding="utf-8")
    os.chmod(SESSION, 0o600)
    manager = Manager()
    set_autostart(bool(manager.settings.get("autostart", True)))
    window = MacWindow(f"http://127.0.0.1:{port}/", start_hidden="--background" in argv)

    threading.Thread(target=manager.run_renewals, name="renewals", daemon=True).start()
    manager.on_added.append(lambda added: window.show())      # a new IPA in Downloads: show it at once
    threading.Thread(target=manager.run_watch, name="watch", daemon=True).start()

    app = build_app(manager, window=window, secret=secret, autostart=set_autostart)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None, access_log=False))
    server_thread = threading.Thread(target=server.run, name="server", daemon=True)
    server_thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.1)
    try:
        window.run()                  # blocks until Quit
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
