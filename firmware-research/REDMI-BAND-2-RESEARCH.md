# Redmi Smart Band 2 — firmware and watch-face research

## Target device recorded by the owner
- Product: Redmi Smart Band 2
- Firmware reported by Mi Fitness: `3.60.0i`
- Device version reported by Mi Fitness: `2.1.78`
- Display canvas used by the companion: 172 × 320 px

Do not publish the band's MAC address, serial number, Xiaomi account data, AuthKey, or Bluetooth captures containing credentials.

## Findings (evidence and limits)

### 1. Watch-face format is model-specific
The community project [m0tral/EasyFace](https://github.com/m0tral/EasyFace) has a public note that Redmi Band 2 support was added to its watch-face database, but that the Redmi Band 2 uses a different watch-face format and was not supported by the editor at the time of that note.

Implication: do not generate a generic Xiaomi `.bin` and assume it is installable. First obtain a legitimate sample package for this exact model/region, identify its container, metadata, assets, compression and checksums, and validate a parser against multiple samples.

### 2. Existing Xiaomi BLE research is not proof of compatibility
[Zioove/miwear-ble-protocol](https://github.com/Zioove/miwear-ble-protocol) documents a reverse-engineered Xiaomi BLE transport based on analysis of Xiaomi Health app version 3.59.1. It describes framing and protobuf layers, but does not establish that the same transport, commands, authentication or payloads apply to Redmi Smart Band 2 firmware 3.60.0i.

Implication: use this as background only. Do not copy its commands into a live device session without device-specific evidence.

### 3. Custom apps / replacement OS are unverified
No reliable evidence currently establishes that Redmi Smart Band 2 firmware 3.60.0i supports third-party executable apps or a replacement operating system. The Windows companion's mini-apps are currently PC-side features, not installed band apps.

Implication: prioritize watch-face and supported data-sync feasibility. Treat app installation and custom firmware as separate, unproven research tracks.

### 4. Cable assumptions
The supplied magnetic charging cable is not confirmed as a USB data or firmware-programming interface. Do not short contacts, probe them with improvised wiring, or attempt DFU/bootloader entry based on another Xiaomi model.

## Offline package inspector

A read-only first-pass inspector is available at `firmware-research/inspect_watchface.py`. It reports the file hash, basic container signature, header bytes, printable strings and ZIP entry metadata. It does not decode proprietary formats or communicate with the band.

Run on Windows with Python:

```powershell
py .\firmware-research\inspect_watchface.py .\samples\candidate-face.bin
```

Keep original samples unchanged and record their source and SHA-256. Do not upload personal identifiers or account/authentication captures.

## Development plan

1. **Identify the exact device and official update package**
   - Record the product/model identifiers and region without publishing private identifiers.
   - Locate firmware packages only from trustworthy, verifiable sources.
   - Record package hashes and version metadata.
   - Do not patch or flash the package.

2. **Reverse-engineer the watch-face package offline**
   - Acquire legally accessible sample watch-face packages for Redmi Smart Band 2.
   - Compare at least two samples.
   - Identify container structure, manifest, image formats, fonts, layout and animation support.
   - Build a read-only inspector and validator before writing a packer.

3. **Build a custom face**
   - Render the 172 × 320 canvas.
   - Add time/date/complications only where the actual format supports them.
   - Confirm whether frame-based animation is supported and determine frame/rate/size limits from samples.
   - Keep a static fallback.

4. **Transfer through a confirmed path**
   - Prefer a documented Mi Fitness import/install flow if one exists for this model.
   - Otherwise document the exact phone-side mechanism and compatibility.
   - Do not send undocumented BLE writes from the Windows app.

5. **Investigate live data sync**
   - Determine whether the band exposes a supported notification, calendar, or app-data channel.
   - Build schedule sync only after the receiving format and command are verified.
   - If the band cannot host apps, provide useful phone/PC companion integration without claiming the apps run on the band.

6. **Firmware modification gate**
   Firmware modification is blocked until all of these exist:
   - exact hardware revision match;
   - authenticated and integrity-checked stock firmware image;
   - verified bootloader/DFU procedure for this exact device;
   - independently tested stock recovery path;
   - non-destructive validation plan.

## Current status

- [x] Owner supplied firmware version `3.60.0i`.
- [x] Owner supplied device version `2.1.78`.
- [x] Confirmed community report that Redmi Band 2 watch-face format differs from the EasyFace editor's supported formats.
- [ ] Obtain valid sample packages for the exact Redmi Smart Band 2 variant.
- [ ] Implement offline package inspector.
- [ ] Confirm custom-face install path.
- [ ] Confirm whether animated faces are supported.
- [ ] Confirm whether user data (e.g. schedule) can be synchronized to the band.
- [ ] Establish a verified stock recovery method.
- [ ] Only then evaluate custom firmware.

## Safety rule

Never present a generated file as firmware or a flashable image unless its format, target hardware, integrity, flashing method and recovery path are all verified. A watch-face asset is not firmware.
