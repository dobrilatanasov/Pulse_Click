# Pulse_Click
A simple app that can let you schedule a single click at a specified time.

# PulseClick — Scheduled Precision Automation

A lightweight Windows desktop utility built with Python and **CustomTkinter** that executes scheduled mouse clicks (`Left`, `Right`, or `Middle`, single or double-click) at an exact target time (`HH:MM:SS`), either at the live cursor position or at captured screen coordinates.

Designed with a **Sphere UI** visual hierarchy (`#F6F7FB` cool slate canvas, `#FFFFFF` `16px`-radius elevated cards with `1px` `#E5E7EB` borders, `#3563E9` royal blue primary actions, `#14151F` secondary contrast) and accessible `44px+` target sizing.

---

## Features

* **Exact Time Scheduling (`HH:MM:SS`):** Target a specific time of day (automatically rolls to the next day if the time has already passed) or use quick offset chips (`+15s`, `+1m`, `+5m`).
* **Live Countdown & Tabular Clock:** Monospaced `Consolas` clock and live countdown readout prevent horizontal digit jitter while waiting.
* **Live Cursor or Fixed Coordinates:** Click wherever the cursor rests at trigger time, enter `(X, Y)` screen coordinates manually, or capture a target spot after a 3-second countdown.
* **Flexible Click Behavior:** Supports `Left`, `Right`, and `Middle` mouse buttons plus optional double-clicking.
* **Prevent Windows Sleep:** Optionally keeps the Windows system and display awake while a schedule is armed, then releases the power state once executed or cancelled.
* **High-DPI Ready:** Enables per-monitor DPI awareness for sharp rendering on Windows 10 and Windows 11 displays.

---

## Requirements

* **OS:** Windows 10 or Windows 11 (uses `ctypes` with `user32.dll` and `kernel32.dll`)
* **Python:** 3.9+
* **Dependency:** `customtkinter`

---

## Installation & Usage

### 1. Install Dependencies
```bash
pip install customtkinter
```

### 2. Run the App
Save the script as `modern_clicker.py` and run:
```bash
python modern_clicker.py
```

### 3. Build a Standalone `.exe` (Optional)
Package the app into a single Windows executable without requiring Python on the target machine:
```bash
pip install pyinstaller
pyinstaller --onefile --windowed --collect-all customtkinter modern_clicker.py
```
The compiled executable will be generated at `dist/modern_clicker.exe`.

---

## How to Use

1. **Set Target Time:** Enter a time in `HH:MM:SS` format or click `+15s`, `+1m`, or `+5m`.
2. **Choose Cursor Mode:** Leave **Click at live cursor position** enabled, or toggle it off to type `(X, Y)` coordinates or click **Capture Spot (3s Delay)** and hover over your target.
3. **Configure Click:** Select `Left`, `Right`, or `Middle` button, optionally check **Send double-click**, and keep **Prevent Windows sleep while armed** checked if needed.
4. **Arm or Cancel:** Click **Arm Scheduled Click** to start the background timer, or **Cancel** at any time to disarm.

---

## Notes & Limitations

* **Multi-Monitor Coordinates:** Screen coordinates `(X, Y)` use standard Windows virtual-screen coordinates; test captured coordinates before relying on unattended runs.
* **Elevated Windows:** If the target window runs as Administrator, run PulseClick with matching privileges so simulated clicks are accepted by Windows UIPI.
