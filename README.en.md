# AI Meter Reader

**Version 0.7.25 (13 Dec 2026)** · [Deutsch](README.md) · [Guide](rf1_ocr_test/DOCS.md) · [Changelog](rf1_ocr_test/CHANGELOG.md) · [Roadmap](RELEASE-PLAN.md)

<img src="assets/project-logo.png" alt="AI Meter Reader" width="110">

Home Assistant app that reads mechanical gas and water meters (digit rollers, on water meters also the red pointer dials) locally from a camera image. No cloud, no subscription AI: Tesseract OCR runs on your Home Assistant (ARM64 or AMD64).

## Quick start

[![Add repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FEifellayer%2Fmeter-ocr)

1. Add the repository (link above, or `https://github.com/Eifellayer/meter-ocr` under **Settings → Apps → Install app → ⋮ → Repositories**).
2. Install **AI Meter Reader**, start it and open the web UI.
3. Pick the image source in the setup wizard: **Build a meter camera**, ESPHome / Home Assistant camera, AI on the Edge / SLFork, or **ESP as camera only**.
4. Start automatic setup. The app finds the digit area, confirms it on several images and then checks on its own.

No camera yet? An ESP32 with a camera (ESP32-CAM, ESP32-S3-CAM by Freenove or AI-Thinker, XIAO ESP32S3 Sense, Waveshare ESP32-S3-ETH) becomes a ready-made **meter camera** within minutes using the [installer page](https://eifellayer.github.io/meter-ocr/) – straight from the browser, no ESPHome knowledge needed. See the [guide](rf1_ocr_test/DOCS.md#meter-camera-in-one-click) for details.

## What it does

- Reads the meter from the camera image and confirms every check with a second image.
- Marks unreadable digits instead of guessing and never books negative or duplicate consumption.
- Provides `sensor.rf1_ocr_zaehlerstand` and `sensor.rf1_verbrauch_gesamt` (Energy dashboard), plus the consumption of today, this month and this year and, if you like, the costs.
- Water meters: reads the pointer dials too and counts to the litre, checks rollers and pointers against each other and warns of a suspected leak (continuous consumption or burst pipe).
- Several meters (up to four) in one app, each with its own camera and sensors.
- Optional: pulse counter as a cross-check, comparison with an existing sensor, notifications, demo without a camera.

## Check schedule

| Situation | Next check |
| --- | --- |
| Successful check | configured interval, 10 minutes by default |
| 1st or 2nd failed check | 2 minutes when the host has spare capacity, otherwise 5 minutes |
| Only the 7th digit unclear, rest confirmed by reference | 30 minutes |
| 3 failed checks in a row | pause, adjustable, 30 minutes by default (no pause if only the last roller is unclear) |

## Tested with

So far the app runs permanently on **one gas meter** (roller counter) and, since December 2026, on **one water meter** with rollers and pointer dials. Both cameras run the app's meter camera firmware and hang at an angle in front of the meter; the gas meter started with an ESP32-CAM running AI on the Edge. Other meter models have hardly been tested; the app reports unclear digits instead of guessing. Feedback with your own meter is very welcome.

## Notes

OCR is not a certified measurement; the physical meter counts for billing. Report bugs and ideas as a [GitHub issue](https://github.com/Eifellayer/meter-ocr/issues) (no credentials or private photos) or by e-mail to [amr@eifel-layer.de](mailto:amr@eifel-layer.de). Beta testers with other meters are welcome. License: [GNU GPLv3 or later](LICENSE), third-party software in [SOURCES.md](SOURCES.md). How the project came about: [history](docs/HISTORY.md).

[Support the project](https://www.paypal.com/donate/?hosted_button_id=FG4Q7VKQJ9BW8) (optional)
