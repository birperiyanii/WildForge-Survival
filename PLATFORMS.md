# Platform packaging status

## Windows and macOS development

The Kivy application can be launched from the repository root using `run_desktop.py` after installing `requirements-desktop.txt`. Game assets are loaded relative to the repository, so keep the `assets/` directory alongside the source tree. Bluetooth is Android-only; desktop multiplayer uses the existing TCP/LAN path.

## Remaining platform work

- **Windows/macOS release packages:** not produced yet. A distributable build still needs OS-specific packaging, signing/notarization, and clean-machine checks.
- **iOS:** not packaged. It needs the Kivy iOS toolchain, Xcode project setup, signing, permissions, and device validation.
- **Web:** not supported by the current Kivy renderer/input stack and Python socket/thread networking. It needs a browser-compatible frontend and a WebSocket transport before cross-platform online play is possible.

Online cross-play is not claimed until these clients share the same protocol version and complete host/client integration checks.
