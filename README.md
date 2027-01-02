<p align="center"><img src=".github/readme/icon.png" width="120" alt="Downloadal"></p>

<h1 align="center">Downloadal</h1>

<p align="center"><b>Install iPhone apps from your Windows PC or your Mac, free, with your own Apple Account.</b></p>

<p align="center"><img src=".github/readme/demo.gif" width="760" alt="Downloadal at work: it picks up an app's IPA, installs it in one press, renews it by itself and updates it"></p>

<p align="center">
  <a href="https://github.com/ibnkabed/downloadal-desktop/releases/latest/download/Downloadal.exe"><img src="https://img.shields.io/badge/Download-Downloadal.exe-1E7BF5?style=for-the-badge&logo=windows&logoColor=white" alt="Download Downloadal.exe"></a>
  &nbsp;
  <a href="https://github.com/ibnkabed/downloadal-desktop/releases/latest/download/Downloadal-Mac.dmg"><img src="https://img.shields.io/badge/Download-Downloadal%20for%20Mac-1E7BF5?style=for-the-badge&logo=apple&logoColor=white" alt="Download Downloadal for Mac"></a>
  &nbsp;
  <a href="https://downloadal.pages.dev"><img src="https://img.shields.io/badge/The%20apps-downloadal.pages.dev-0b1220?style=for-the-badge" alt="The apps"></a>
</p>

- **Picks up the app by itself:** choose an app on **[downloadal.pages.dev](https://downloadal.pages.dev)** and download its iPhone file (`.ipa`); Downloadal finds it in your Downloads folder. It comes with no apps of its own.
- **Installs in one press:** connect the iPhone, type your Apple Account (a free one is enough) and press **Install**. If you let it remember the password, it does not ask again until Apple does.
- **Renews by itself:** with a free account an app works for 7 days, so Downloadal renews it every 5 days when the iPhone is on the same Wi-Fi or on the cable. It does not have to stay open: once a day it opens hidden, renews what is due and closes. Turn on «keep running» if you prefer it always there.
- **Finds a lost iPhone:** when Apple's device service on Windows stops seeing the iPhone, Downloadal starts it again and keeps looking.
- **Tells you:** a notification says what was renewed and when the next renewal is, and on Windows the icon beside the clock takes a colour: blue working, green renewed, orange waiting for the iPhone, red needs you.
- **Updates:** download a newer IPA and the app's button becomes **Update now**. An older file never replaces a newer one by itself, and an app you added from a folder of your own takes its later versions from there.
- **Private:** your password goes to Apple only.

**Needs:** Windows 10 or 11 with Apple Devices (or iTunes) installed, or a Mac with Apple silicon (M1 or newer) and macOS 12 or later; and Developer Mode on the iPhone (Settings › Privacy & Security). Apple allows 3 such apps on one iPhone.

## Downloadal for Mac

Download `Downloadal-Mac.dmg` (from the badge above, [Releases](https://github.com/ibnkabed/downloadal-desktop/releases/latest) or [downloadal.pages.dev](https://downloadal.pages.dev/#get)), open it and drag Downloadal to Applications. It is the same program as on Windows, in a normal Mac window: a daily background run renews your apps, so you can close it. With «Open at login and keep running» it starts minimized when you log in, and closing the window only minimizes it; Quit (⌘Q) stops it. The password, if you ask it to remember you, goes to the macOS Keychain.

**Open Anyway, once:** Downloadal for Mac is free and not notarized by Apple (it is signed ad hoc), so the first time macOS says it can't be opened. Open **System Settings › Privacy & Security**, scroll down to the message about Downloadal, click **Open Anyway** and confirm. macOS remembers it after that.

## Source

This repository is the full source of `Downloadal.exe` and Downloadal for Mac: `app/` the program (Python: tray icon, window and a local server on 127.0.0.1), `core/` the signing engine `dlcore` (Rust, built on isideload), `mac/` the Mac window and build, `site/` the apps page. Build on Windows: `cargo build --release` in `core/`, then `python tools/build_downloadal.py` with the packages in `app/requirements.txt`. The Mac version is built, tested and packed into its DMG on a macOS runner by `.github/workflows/mac.yml` (`cargo build --release`, then `python mac/build.py`). Tests: `python -m pytest app/tests`.

## Support

A problem or a question? Write on the [support page](https://ibnkabed-support.pages.dev/?app=downloadal&lang=en), or choose Support in the app.

## License

GPL-3.0-or-later (see `LICENSE` and `NOTICE`). Copyright (c) 2026 IbnKabed
