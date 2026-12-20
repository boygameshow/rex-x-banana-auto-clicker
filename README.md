# REX-X Banana Auto Clicker

A lightweight Windows desktop auto-clicker with a dark gaming interface and neon blue/purple accents.

**Platform:** Windows 10 / Windows 11  
**Language:** Python 3  
**GUI:** Tkinter  
**Mouse input:** Windows `SendInput` API  
**Global shortcuts:** Windows `RegisterHotKey`

## Features

- Sends standard left mouse clicks at the current cursor position.
- Press **F6** to toggle clicking globally.
- Press **F7** to exit the application globally.
- Adjustable interval from **10 ms to 1000 ms**.
- Live click counter and click status.
- Start and Stop buttons.
- Single-instance protection.
- No paid API, subscription, Node.js, or external service.
- Does not modify Steam files, game memory, achievements, or game data.

## Requirements

- Windows 10 or Windows 11.
- Python 3.10 or newer (Python 3.14 is also intended to be supported).
- Tkinter, normally included with the official Python Windows installer.

The source version has no third-party runtime dependencies.

## Run from source

1. Download or clone this repository.
2. Install Python from [python.org](https://www.python.org/downloads/windows/).
3. During Python setup, enable **Add Python to PATH**.
4. Double-click `Run.bat`.

Or run from Command Prompt:

```bat
py -3 main.py
```

## Controls

| Control | Action |
|---|---|
| F6 | Toggle automatic clicking on/off |
| F7 | Exit immediately |
| START | Start clicking |
| STOP | Stop clicking |
| Click Interval | Set 10–1000 ms delay |

The click target is the live cursor position. Place the cursor over the intended target. The application can remain open while Steam Banana is running, subject to the target application's rules.

## Build a standalone Windows EXE

### Option A: Build script

Double-click:

```text
Build_EXE.bat
```

The script installs PyInstaller and creates:

```text
dist/REX-X Banana Auto Clicker.exe
```

### Option B: Manual build

```bat
py -3 -m pip install --upgrade pyinstaller
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name "REX-X Banana Auto Clicker" main.py
```

Build the EXE on Windows. A Windows executable should be built on a Windows runner, not on Linux or macOS.

## GitHub Actions

Pushing a tag such as `v1.0.0` triggers the Windows build workflow. The workflow builds the EXE on `windows-latest` and attaches it to a GitHub Release.

```bat
git tag v1.0.0
git push origin v1.0.0
```

You can also run the workflow manually from the **Actions** tab.

## Troubleshooting

- If F6 or F7 cannot be registered, another application may already own the shortcut. Close that application and restart this app.
- If the target app is running with elevated permissions and does not receive clicks, run both applications at the same integrity level. Only elevate software you trust.
- Check `rex_x_clicker.log` beside the application for runtime errors.

## Safety and scope

This project sends ordinary mouse input using a Windows API. It does not inject code into another process, inspect or modify game memory, change Steam files, or alter achievements or game data. Automated input may be restricted by some games or services; check their rules before use.

## License

MIT. See [LICENSE](LICENSE).
