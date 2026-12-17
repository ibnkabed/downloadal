<p align="center"><img src=".github/readme/icon.png" width="120" alt="Downloadal"></p>

<h1 align="center">Downloadal</h1>

<p align="center"><b>Install iPhone apps from your Windows PC, free, with your own Apple Account.</b></p>

<p align="center">
  <a href="https://github.com/ibnkabed/downloadal/releases/latest/download/Downloadal.exe"><img src="https://img.shields.io/badge/Download-Downloadal.exe-1E7BF5?style=for-the-badge&logo=windows&logoColor=white" alt="Download Downloadal.exe"></a>
  &nbsp;
  <a href="https://downloadal.pages.dev"><img src="https://img.shields.io/badge/The%20apps-downloadal.pages.dev-0b1220?style=for-the-badge" alt="The apps"></a>
</p>

Downloadal comes with no apps. Pick an app on **[downloadal.pages.dev](https://downloadal.pages.dev)** and download its iPhone file (`.ipa`): Downloadal finds it in your Downloads folder by itself. Connect the iPhone, type your Apple Account (a free one is enough) and press **Install**. With a free account an app works for 7 days, so Downloadal renews it by itself every 5 days while it runs and the iPhone is on the same Wi-Fi or on the cable. Your password goes to Apple only.

**Needs:** Windows 10 or 11, Apple Devices (or iTunes) installed, and Developer Mode on the iPhone (Settings › Privacy & Security). Apple allows 3 such apps on one iPhone.

## Source

This repository is the full source of `Downloadal.exe`: `app/` the program (Python: tray icon, window and a local server on 127.0.0.1), `core/` the signing engine `dlcore` (Rust, built on isideload), `site/` the apps page. Build: `cargo build --release` in `core/`, then `python tools/build_downloadal.py` with the packages in `app/requirements.txt`. Tests: `python -m pytest app/tests`.

## License

GPL-3.0-or-later (see `LICENSE`). Copyright (c) 2026 IbnKabed
