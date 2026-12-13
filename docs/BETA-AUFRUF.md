# Beta-Aufruf (Entwurf)

Erst veröffentlichen, wenn eine Version mindestens 1–2 Tage stabil läuft (keine verworfene Einrichtung, Fehlquote ≤ 25 %).
Bilder: Vorher/Nachher – schräges, gespiegeltes Kamerabild links, gelesener Zählerstand rechts (nur ausgeschnittener Ziffernstreifen, keine Seriennummer).

## Deutsch (simon42 Community, akkudoktor.net)

**Titel:** AI Meter Reader – Gas- und Wasserzähler lokal ablesen, auch wenn AI on the Edge an Spiegelung oder Schräglage scheitert (Beta-Tester gesucht)

Hallo zusammen,

ich teste eine Home-Assistant-App (früher „Add-on“), die mechanische Gas- und Wasserzähler lokal per Kamera abliest: **AI Meter Reader**. Entwickelt wird sie mit KI (Claude), ich teste und sage, was nicht passt.

- **Richtet sich selbst ein:** findet das Zählwerk, die Drehung und die Ziffernrahmen allein – auch bei schräg hängender Kamera, gespiegeltem Bild oder Blitzreflex auf einer Ziffer.
- **Läuft komplett lokal:** Texterkennung auf deinem Home-Assistant-Rechner, keine Cloud.
- **Nutzt vorhandene Hardware:** ESP mit AI on the Edge (auch nur als Kamera), eine ESPHome-Kamera oder jede Kamera in Home Assistant; Blitz/Licht wird bei jeder Aufnahme kurz geschaltet.
- **Kamera mit einem Klick:** Noch keine Kamera? Ein ESP32-CAM oder ESP32-S3-CAM (ab ca. 10 €) wird über die Installer-Seite direkt aus dem Browser zur fertigen Zählerkamera mit Blitz – ohne ESPHome-Kenntnisse: https://eifellayer.github.io/meter-ocr/
- **Liefert Zählerstand und Verbrauch** für das Energie-Dashboard, prüft Werte gegen und lernt im Betrieb nach.
- **Wasserzähler mit Zeigern:** liest auch die roten Zeiger, zählt auf den Liter genau und warnt bei Leckverdacht.
- **Parallelbetrieb:** Wer schon AI on the Edge nutzt, kann die App daneben laufen lassen und vergleichen.

Ich suche **Beta-Tester mit mechanischem Gas- oder Wasserzähler** (Rollenzählwerk, gern auch mit Zeigern). Fehler meldest du direkt in der App über „Fehler melden“; das Debug-Protokoll enthält keine Bilder und keine Zugangsdaten.

Installation: Repository in Home Assistant unter *Einstellungen → Apps → App-Store → Repositories* hinzufügen: `https://github.com/Eifellayer/meter-ocr`

Ich freue mich über Rückmeldungen – gerade von Leuten, bei denen AI on the Edge wegen Reflexionen nicht klappen wollte.

## English (Home Assistant Community „Share your Projects!“, Reddit r/homeassistant, Discord)

**Title:** AI Meter Reader – local gas and water meter reading that sets itself up, even with a tilted or mirrored camera (beta testers wanted)

Hi all,

I'm testing a Home Assistant app (formerly “add-on”) that reads mechanical gas and water meters locally from a camera image: **AI Meter Reader**. It is developed with AI (Claude); I test it and point out what doesn't work.

- **Self-setup:** finds the register, rotation and digit boxes on its own – also with a tilted camera, a mirrored image or a flash reflection on one digit.
- **Fully local:** OCR runs on your Home Assistant host, no cloud.
- **Uses what you have:** an ESP with AI on the Edge (camera only is fine), an ESPHome camera or any Home Assistant camera; a flash/light is switched on briefly for every capture.
- **Camera in one click:** no camera yet? An ESP32-CAM or ESP32-S3-CAM (about 10 €) becomes a ready-made meter camera with flash straight from the browser via the installer page – no ESPHome knowledge needed: https://eifellayer.github.io/meter-ocr/
- **Provides meter reading and consumption** for the Energy dashboard, cross-checks values and keeps learning while running.
- **Water meters with pointer dials:** reads the red pointers too, counts to the litre and warns of a suspected leak.
- **Side by side:** already running AI on the Edge? Run the app next to it and compare.

Looking for **beta testers with a mechanical gas or water meter** (roller counter, pointer dials welcome). Report problems right from the app via “Report a bug”; the debug log contains no images and no credentials.

Install: add the repository in *Settings → Apps → App store → Repositories*: `https://github.com/Eifellayer/meter-ocr`

Feedback very welcome – especially if AI on the Edge never worked for you because of reflections.

## Wo posten (Reihenfolge)

1. GitHub jomjol/AI-on-the-edge-device → Discussions (freundlich als Alternative bei Reflexionsproblemen, nicht als Konkurrenz)
2. community.home-assistant.io → Share your Projects! (EN)
3. community.simon42.com (DE)
4. akkudoktor.net (DE)
5. Reddit r/homeassistant (EN, mit GIF/Screenshot)
6. Home Assistant Discord, Projekt-/Add-on-Kanal
