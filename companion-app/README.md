# NEXUS BAND OS Companion

Windows desktop companion prototype for Redmi Smart Band 2.

## Current features
- Offline wallpaper library: import PNG, JPG, JPEG, WEBP and BMP images.
- Watch-face preview at 172 × 320 with Fill/Fit, clock position, font size and color.
- Export the current preview as PNG.
- Companion-side mini-apps: SchoolTime (add lessons), Tasks (add/remove tasks), Calculator (safe basic arithmetic), Timer/Stopwatch, and Notes (local save).
- Bluetooth Low Energy discovery using Bleak. The Device page scans nearby BLE advertisements and lists device names, addresses and signal strength.

## Run on Windows 11
1. Install Python 3.11 or newer.
2. Open PowerShell in this folder.
3. Run `python -m venv .venv`
4. Run `.\\.venv\\Scripts\\Activate.ps1`
5. Run `python -m pip install -r requirements.txt`
6. Run `python main.py`

## Data location
On Windows: `%LOCALAPPDATA%\\NexusBandOS\\`. Imported images and app data remain local to this computer.

## Bluetooth and device limitations
The Device page performs BLE discovery and provides an explicit connect/disconnect test. After connecting, it lists advertised GATT service UUIDs and descriptions only; it does not read private characteristics, upload watch faces, install apps, or modify firmware. The original magnetic charging cable is for charging; it is not a USB data/programming interface. A band may not appear in scans while connected to a phone or when it is not advertising. Do not unpair/reset the band just for this prototype.

The mini-apps currently run inside the Windows companion. Their presence does not mean they can be installed on the band. Any transfer feature depends on identifying and validating a supported, recoverable protocol first.
