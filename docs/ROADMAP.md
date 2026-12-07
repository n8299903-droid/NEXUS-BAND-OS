# Roadmap

## Phase 1 — Establish the baseline
- Record the exact product name, model identifier, firmware version, region and companion-app version.
- Photograph the device labels and charging contacts for private notes; do not publish serial numbers.
- Confirm what the official companion app can export or customize.
- Set up a Windows 11 development environment.

## Phase 2 — Useful companion prototype
- Wallpaper library with image preview and crop-to-fit for 172 × 320.
- Save named wallpaper collections locally.
- SchoolTime: show today's schedule and next lesson.
- Tasks: show a short daily task list.
- Keep the first prototype offline; no account or cloud service required.

## Phase 3 — Supported device integration
- Determine which official customization/import paths exist for this exact model.
- Document any watch-face asset format and limitations.
- Test only reversible, documented operations.

## Phase 4 — BLE research
- Discover advertised services and characteristics without writing to them.
- Record UUIDs and observations, excluding personal/authentication data.
- Do not replay captured commands or attempt pairing bypasses.

## Phase 5 — Feasibility decision
- Verify whether third-party executable code can run on this hardware.
- Require a tested recovery method before any firmware modification.
- If app installation is unsupported, ship the companion app and supported customization tools instead.

## Redmi Smart Band 2 firmware track (3.60.0i / device 2.1.78)
- [x] Record owner-reported firmware/device versions.
- [x] Add evidence-based research note: `firmware-research/REDMI-BAND-2-RESEARCH.md`.
- [ ] Obtain valid sample watch-face packages for this exact model/region.
- [ ] Build an offline watch-face package inspector before any packer.
- [ ] Verify custom-face installation path and animation support.
- [ ] Verify whether schedule/notification data can be synchronized to the band.
- [ ] Establish exact-device stock recovery before considering firmware modification.

**Important:** Redmi Band 2 watch-face format is reported by the community as different from formats handled by the EasyFace editor. No compatible replacement firmware, third-party app runtime, or USB flashing path is currently verified. Do not flash guessed images or send undocumented BLE writes.
