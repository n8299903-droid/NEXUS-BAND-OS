# NEXUS BAND OS

An open research and companion-software project for the **Xiaomi Redmi Smart Band 2**.

Our goal is to build a useful ecosystem around the band: custom watch-face assets, a Windows companion app, personal mini-app concepts, and documented Bluetooth LE research. This project does **not** claim that the band can currently run arbitrary third-party apps or a replacement operating system.

## Current target

- Device: Xiaomi Redmi Smart Band 2
- Host development machine: Windows 11
- Companion app: planned for Windows first
- Device communication: Bluetooth Low Energy (BLE), subject to protocol research
- Display target for visual assets: 172 × 320 pixels

## Project areas

| Folder | Purpose |
|---|---|
| `companion-app/` | Windows companion application |
| `watchfaces/` | Custom watch-face assets and tooling research |
| `apps/` | Mini-app concepts and reusable logic (SchoolTime, Tasks, Calculator, Timer) |
| `bluetooth/` | BLE discovery, protocol notes, safe experiments |
| `firmware-research/` | Bootloader/firmware research and recovery documentation |
| `docs/` | Device notes, roadmap, setup and safety documentation |

## Important hardware reality

Redmi Smart Band 2 is a fitness band, not an Android smartwatch. Its charging cable is not assumed to be a USB data/programming interface. Installing arbitrary apps, replacing the firmware, or writing directly to the device is **not confirmed**. Normal synchronization is expected to use Bluetooth LE and the supported phone app.

We will begin with read-only discovery and documented, reversible experiments. No firmware flashing, bootloader modification, or destructive commands until a verified recovery path exists for this exact device revision.

## Current Redmi Smart Band 2 research

Owner-reported versions: firmware `3.60.0i`, device `2.1.78`. Research findings and the staged plan are in [firmware-research/REDMI-BAND-2-RESEARCH.md](firmware-research/REDMI-BAND-2-RESEARCH.md). Community research indicates the Redmi Band 2 watch-face format differs from the formats supported by the EasyFace editor, so a generic Xiaomi watch-face file must not be assumed compatible. Custom firmware, on-band third-party apps, animated faces and live schedule sync remain unverified.

## Development principles

1. Preserve the ability to return to the stock device experience.
2. Separate confirmed facts from hypotheses.
3. Prefer read-only BLE inspection before sending commands.
4. Keep companion-app features useful even if custom firmware proves impossible.
5. Never publish private keys, account tokens, personal data, or captured authentication traffic.

## Planned milestones

- [x] Create project structure and research boundaries
- [ ] Confirm exact device identifiers and firmware version
- [ ] Set up Windows development environment
- [ ] Research supported watch-face customization and asset format
- [ ] Build a desktop prototype for managing wallpapers and app content
- [ ] Investigate BLE services safely
- [ ] Evaluate whether any third-party app/runtime support exists
- [ ] Only then decide whether deeper firmware work is technically and safely possible

## Status

Early planning and documentation. No custom firmware or working third-party band apps are available yet.
