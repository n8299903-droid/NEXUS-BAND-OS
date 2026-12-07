# NEXUS BAND OS Companion

First Windows 11 desktop prototype for Redmi Smart Band 2.

## Features
- Import PNG, JPG, JPEG, WEBP and BMP images.
- Offline local wallpaper library.
- Preview at 172 × 320 pixels.
- Fill (crop) and Fit (show full image) modes.
- Delete images from the local library.
- Navigation placeholders for Apps, Device and Settings.

## Run on Windows 11
1. Install Python 3.11 or newer.
2. Open PowerShell in this folder.
3. Run `python -m venv .venv`
4. Run `.\.venv\Scripts\Activate.ps1`
5. Run `python -m pip install -r requirements.txt`
6. Run `python main.py`

## Data location
On Windows: `%LOCALAPPDATA%\NexusBandOS\`. Imported images are copied into the wallpapers folder; originals are not modified.

## Device limitation
This app does not upload watch faces, install apps, pair with the band, or modify firmware. It is an offline companion prototype while supported transfer methods are researched. The preview is not proof that an image can be installed on the band.
