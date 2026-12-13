# AI Meter Reader

**Version 0.7.25 vom 13.12.2026** · [English](README.en.md) · [Anleitung](rf1_ocr_test/DOCS.md) · [Änderungen](rf1_ocr_test/CHANGELOG.md) · [Roadmap](RELEASE-PLAN.md)

<img src="assets/project-logo.png" alt="AI Meter Reader" width="110">

Home-Assistant-App, die mechanische Gas- und Wasserzähler (Ziffernrollen, bei Wasserzählern auch die roten Zeiger) lokal per Kamera abliest. Kein Cloud-Dienst, keine Abo-KI: Tesseract-OCR auf deinem Home Assistant (ARM64 oder AMD64).

## Schnellstart

[![Repository in Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FEifellayer%2Fmeter-ocr)

1. Repository hinzufügen (Link oben oder `https://github.com/Eifellayer/meter-ocr` unter **Einstellungen → Apps → App installieren → ⋮ → Repositories**).
2. **AI Meter Reader** installieren, starten, Weboberfläche öffnen.
3. Im Einrichtungsassistenten die Bildquelle wählen: **Zählerkamera bauen**, ESPHome-/Home-Assistant-Kamera, AI on the Edge / SLFork oder **ESP nur als Kamera**.
4. Selbsteinrichtung starten. Die App sucht den Ziffernbereich, bestätigt ihn mit mehreren Bildern und prüft danach automatisch.

Noch keine Kamera? Ein ESP32 mit Kamera (ESP32-CAM, ESP32-S3-CAM von Freenove oder AI-Thinker, XIAO ESP32S3 Sense, Waveshare ESP32-S3-ETH) wird mit der [Installer-Seite](https://eifellayer.github.io/meter-ocr/) in wenigen Minuten zur fertigen **Zählerkamera** – direkt aus dem Browser, ohne ESPHome-Kenntnisse. Details stehen in der [Anleitung](rf1_ocr_test/DOCS.md#zählerkamera-mit-einem-klick).

## Was die App macht

- Liest den Zählerstand aus dem Kamerabild und bestätigt jede Prüfung mit einem zweiten Bild.
- Erkennt unlesbare Ziffern, statt zu raten, und bucht keinen negativen oder doppelten Verbrauch.
- Stellt `sensor.rf1_ocr_zaehlerstand` und `sensor.rf1_verbrauch_gesamt` (Energie-Dashboard) bereit, dazu den Verbrauch für heute, diesen Monat und dieses Jahr und auf Wunsch die Kosten.
- Wasserzähler: liest die Zeiger mit und zählt auf den Liter genau, prüft Rollen und Zeiger gegeneinander und warnt bei Leckverdacht (Dauerverbrauch oder Rohrbruch).
- Mehrere Zähler (bis zu vier) in einer App, jeder mit eigener Kamera und eigenen Sensoren.
- Optional: Impulszähler zur Gegenprüfung, Abgleich mit einem vorhandenen Sensor, Benachrichtigungen, Demo ohne Kamera.

## Prüfrhythmus

| Situation | Nächste Prüfung |
| --- | --- |
| Erfolgreiche Prüfung | eingestelltes Intervall, standardmäßig 10 Minuten |
| 1. oder 2. Fehlprüfung | 2 Minuten bei freier Rechenleistung, sonst 5 Minuten |
| Nur die 7. Ziffer unsicher, Rest per Referenz bestätigt | 30 Minuten |
| 3 Fehlprüfungen in Folge | Pause, einstellbar, Standard 30 Minuten (keine Pause, wenn nur die letzte Rolle unklar ist) |

## Getestet

Im Dauerbetrieb läuft die App bisher an **einem Gaszähler** (Rollenzählwerk) und seit Dezember 2026 an **einem Wasserzähler** mit Rollen und Zeigern. Beide Kameras laufen mit der Zählerkamera-Firmware der App und hängen schräg vor dem Zähler; der Gaszähler lief anfangs mit einer ESP32-CAM und AI on the Edge. Andere Zählermodelle sind kaum getestet; unklare Stellen meldet die App, statt zu raten. Rückmeldungen mit eigenen Zählern sind sehr willkommen.

## Hinweise

Die OCR ist keine geeichte Messung; für Abrechnungen gilt der Stand am Gerät. Fehler und Ideen bitte als [GitHub Issue](https://github.com/Eifellayer/meter-ocr/issues) (ohne Zugangsdaten oder private Fotos) oder per E-Mail an [amr@eifel-layer.de](mailto:amr@eifel-layer.de). Beta-Tester mit anderen Zählern sind willkommen. Lizenz: [GNU GPLv3 oder später](LICENSE), Drittsoftware siehe [SOURCES.md](SOURCES.md). Wie das Projekt entstanden ist: [Rückblick](docs/HISTORY.md).

[Projekt unterstützen](https://www.paypal.com/donate/?hosted_button_id=FG4Q7VKQJ9BW8) (freiwillig)
