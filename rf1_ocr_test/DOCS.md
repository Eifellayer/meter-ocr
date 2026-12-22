# AI Meter Reader

[Deutsch](#deutsch) · [English](#english)

## Deutsch

**Version 0.7.39 vom 22.12.2026.** Die App liest deinen Zähler lokal aus dem Kamerabild. Sie ist keine geeichte Messung.

### Einrichtung

1. App starten und Weboberfläche öffnen. Der Einrichtungsassistent führt in sechs Schritten durch: **Kamera** auswählen, **Zähler** beschreiben (Zählerart Gas, Wasser oder Strom, Rollen oder Digitalanzeige, Stellen vor und nach dem Komma), **Stand** kurz selbst ablesen (freiwillig, hilft der Selbsteinrichtung), **Ziffern** finden, **Preise** eintragen (freiwillig) und **Fertig**.
2. **Bildquelle:** Zählerkamera bauen, ESPHome- oder Home-Assistant-Kamera (auch Überwachungskamera oder Handy), AI on the Edge / SLFork oder **ESP nur als Kamera** (die App holt nur das Bild und liest selbst).
3. **Selbsteinrichtung:** Die App sucht den Ziffernbereich und bestätigt ihn an mehreren Bildern. Sind sieben Ziffern sicher, läuft die Automatik. Die achte Stelle stimmt sie im Hintergrund fein ab („Optimierung läuft“, mit Höchstdauer).
   Wie weit sie ist, zeigt die **Übersicht** während der Einrichtung unter „So weit ist die Einrichtung“: erledigte Schritte mit Häkchen, der laufende Schritt hervorgehoben, darunter die gefundenen Rahmen.
4. Passt der automatisch gefundene Rahmen nicht, kannst du ihn im Assistenten selbst ziehen.

Die Kamera muss nicht gerade hängen: Die Selbsteinrichtung findet das Zählwerk auch schräg (bis etwa 45°), seitlich oder auf dem Kopf. Bei Zählwerken mit roten Nachkommarollen erkennt sie die Lage am Farbwechsel. Verrutscht die Kamera später ein wenig, sucht die **Selbstreparatur** den Rahmen von selbst neu.

Wenn **3 Nachkommastellen** eingestellt sind, aber nach der Einrichtung zunächst nur sieben Ziffern bestätigt werden, arbeitet die normale Prüfung vorläufig mit **2 Nachkommastellen**. Das ist keine Änderung der gespeicherten Einstellung. Die sieben bestätigten Ziffern werden dabei exakt **ohne Rundung** mit der Referenz verglichen, sodass eine unbekannte achte Ziffer nicht zu einem Fehlvergleich führt. Die Übersicht kennzeichnet den offenen achten Wert; die separate Hintergrundsuche startet nach Neustarts und nach erfolglosen Versuchen erneut (mit mindestens einer Stunde Abstand zwischen Starts). Die bisher bestätigte siebenstellige Ablesung und die Verbrauchsstatistik bleiben erhalten. Die dritte Nachkommastelle gilt erst nach erfolgreicher Gegenprüfung als bestätigt.

### Bedienung

- **Übersicht:** Zählerstand, Status, letzte und nächste Prüfung, Verbrauch der letzten 24 Stunden.
- **Einstellungen:** Prüfintervall, Vergleichsgenauigkeit, maximaler Durchfluss, Benachrichtigungen.
- **Werkzeuge:** manueller Test mit dem aktuellen Kamerabild oder einem eigenen Foto. Hat das Foto eine andere Größe als die Kamerabilder (etwa ein Handyfoto vom ganzen Zähler), sucht die App das Zählwerk darin selbst. Für ein gutes Ergebnis das Foto in voller Auflösung verwenden, nicht verkleinert aus einem Messenger.
- **Automatik pausieren** hält die Prüfungen an; die Pause übersteht Neustarts.

### Genauigkeit

Wie viele Nachkommastellen verglichen werden, legst du im Assistenten unter **Verglichen wird bis** fest. Die dritte Nachkommastelle vergleicht die App nur mit eingeschaltetem **Präzisionsmodus**; er ist experimentell, weil die schnell laufende letzte Rolle oft nicht sicher erkannt wird. Dreht sich die letzte verglichene Rolle gerade, bestätigt sie die Prüfung einmalig mit einer Stelle weniger, statt sie scheitern zu lassen. Ist dieselbe Stelle mehrmals hintereinander unklar, sitzt vermutlich ihr Rahmen neben der Rolle: Die App meldet das und sucht den Rahmen der 8. Ziffer im Hintergrund neu.

Im Dauerbetrieb erprobt ist die App bisher an einem Gaszähler mit Rollenzählwerk und einem Wasserzähler mit Rollen und Zeigern. Andere Zählermodelle sind kaum getestet; Rückmeldungen sind sehr willkommen.

### Plausibilität

- Jede Prüfung wird mit einem zweiten Bild bestätigt.
- Der letzte bestätigte Stand dient als Lesehilfe: Vorkommastellen, die danach unmöglich sind (z. B. eine 8, die als 6 gelesen wird), zählen nicht.
- Die Bilddrehung lässt sich in 0,1°-Schritten einstellen. Bei manuellem Ausschnitt bestimmt die Selbsteinrichtung den Feinwinkel gleich mit, und die App misst die Schräglage der Ziffernreihe danach bei jeder Prüfung und gleicht sie aus, sobald mehrere Messungen übereinstimmen (höchstens ±2°).
- Bleiben nach den OCR-Versuchen bis zu drei Ziffern unklar, verschiebt die App nur deren Rahmen leicht und liest sie neu (höchstens 10 zusätzliche Einzelziffer-Lesungen).
- Sprünge über dem maximalen Durchfluss (Standard 6 m³/h, nach Qmax des Zählers einstellen) werden verworfen. Dabei zählt auch der Durchfluss, den die App an deinem Zähler im Betrieb gelernt hat.
- Wird nur die erste Ziffer anders gelesen (zum Beispiel eine 4 statt einer 1), während alle übrigen festen Stellen zum bestätigten Stand passen, übernimmt die App die erste Ziffer aus dem bestätigten Stand, statt die Prüfung zu verwerfen.
- Bei Wasserzählern mit Zeigern prüft die App Rollen und Zeiger gegeneinander, siehe [Wasserzähler mit Zeigern](#wasserzähler-mit-zeigern).
- Ein einzelner niedrigerer Wert wird verworfen. Zeigen mindestens drei Ablesungen über 15 Minuten stimmig einen niedrigeren Stand, übernimmt die App ihn, ohne negativen oder doppelten Verbrauch zu buchen.

### Zählerkamera mit einem Klick

Für die gängigsten Kameraboards gibt es eine fertige ESPHome-Firmware. ESPHome-Kenntnisse brauchst du dafür nicht.

| Board | Blitz | Stand |
|---|---|---|
| AI-Thinker ESP32-CAM (mit Programmier-Platine ESP32-CAM-MB) | LED | getestet |
| ESP32-S3-CAM: Freenove ESP32-S3 WROOM CAM, AI-Thinker ESP32-S3-CAM | RGB-LED | getestet |
| Seeed XIAO ESP32S3 Sense | – | ungetestet, Rückmeldung erwünscht |
| Waveshare ESP32-S3-ETH (Netzwerkkabel, auch PoE) | – | ungetestet, Rückmeldung erwünscht |

1. Im Einrichtungsassistenten **Zählerkamera bauen** wählen, das Board antippen und **Firmware installieren** öffnen – oder direkt die [Installer-Seite](https://eifellayer.github.io/meter-ocr/) aufrufen. Das klappt am Computer in Chrome oder Edge, das Board hängt per USB daran.
2. **Installieren** drücken, den Anschluss wählen und danach das WLAN eintragen. Kommt keine WLAN-Abfrage, öffnet die Kamera ein eigenes WLAN „zaehlerkamera-…“, über das du dein WLAN am Handy einträgst. Den Installer findest du später auch in der App unter **Werkzeuge › Zählerkamera-Firmware**. Der erste Start nach der Installation dauert bis zu einer halben Minute; lass das Fenster so lange offen. Kam die Abfrage trotzdem nicht, verbindet **WLAN einrichten** auf der Installer-Seite die schon geflashte Kamera noch einmal und trägt das WLAN ein, ohne neu zu installieren. Manche Boards starten nach der Installation nicht von selbst neu: Dann vorher einmal die Taste RESET (auch „EN“ oder „RST“) drücken. Die Firmware ist für die Boards mit Kamera aus der Tabelle gebaut; andere ESP32 ohne Kamera werden nicht unterstützt.
3. Sobald Home Assistant die neue **Zählerkamera** gefunden hat, zeigt der Assistent **In Home Assistant hinzufügen** – ein Klick, und er wählt sie danach von selbst aus. Alternativ geht das Hinzufügen unter Einstellungen → Geräte & Dienste. Blitz, Belichtung und Verstärkung übernimmt die App.

Die Firmware erkennt den Kamerachip selbst (OV2640, OV3660, OV5640) und nimmt Bilder in der höchsten Auflösung auf, die der Chip liefert (OV2640: 1600×1200 Pixel). Liegt das Bild gespiegelt oder auf dem Kopf, legst du beim Gerät in Home Assistant den Schalter **Bild spiegeln** oder **Bild umdrehen** um. Die Zusätze **WLAN-Kanal** und **WLAN-Zugangspunkt** sind ab Werk ausgeschaltet; du schaltest sie im Einrichtungsassistenten unter **Zählerkamera bauen** per Schalter ein, ohne neu zu flashen (oder beim Gerät in Home Assistant). Neue Firmware erscheint als normales Update in Home Assistant. Wer selbst weiterbauen will, übernimmt die Kamera im ESPHome Device Builder mit **Adopt**; die Konfiguration liegt im Ordner `esphome/` des Repositorys. Eine schon vorhandene eigene ESPHome-Kamera kannst du natürlich weiter nutzen.

### ESPHome-Kamera mit Blitz (ESP32-CAM)

Im ESPHome Device Builder ein neues ESP32-Gerät anlegen (WLAN, API und OTA erzeugt der Assistent), dann diesen Teil ergänzen. `max_power: 60%` verhindert Neustarts durch die helle LED und mindert Spiegelungen; `frequency: 19531Hz` verhindert Querstreifen im Bild und ein Pfeifen des Boards beim Dimmen. In der App als Bildquelle **ESPHome-/Home-Assistant-Kamera** wählen und unter **Licht für die Aufnahme** die Blitz-Entität eintragen: Die App schaltet sie wie AI on the Edge kurz ein (1,5 Sekunden), holt das Bild und schaltet sie wieder aus.

```yaml
esp32:
  board: esp32cam

esp32_camera:
  name: Gaszähler
  external_clock:
    pin: GPIO0
    frequency: 20MHz
  i2c_pins:
    sda: GPIO26
    scl: GPIO27
  data_pins: [GPIO5, GPIO18, GPIO19, GPIO21, GPIO36, GPIO39, GPIO34, GPIO35]
  vsync_pin: GPIO25
  href_pin: GPIO23
  pixel_clock_pin: GPIO22
  power_down_pin: GPIO32
  resolution: 800x600
  jpeg_quality: 10
  max_framerate: 2 fps
  idle_framerate: 1 fps
  vertical_flip: false
  horizontal_mirror: true

output:
  - platform: ledc
    pin: GPIO4
    id: blitz_ausgang
    frequency: 19531Hz
    max_power: 60%

light:
  - platform: monochromatic
    id: blitz
    output: blitz_ausgang
    name: Blitz
    restore_mode: ALWAYS_OFF
    default_transition_length: 0s
    on_turn_on:
      - delay: 30s
      - light.turn_off: blitz
```

### Mehrere Zähler

Unter dem Seitenkopf steht eine Zeile mit einem Knopf je Zähler. **Zähler verwalten** legt einen weiteren Zähler an (bis zu vier), benennt ihn um oder entfernt ihn wieder. Jeder Zähler hat seine eigene Kamera, eigene Einstellungen, eigene Statistik und eigene Sensoren; ein neuer Zähler beginnt mit dem Einrichtungsassistenten. Die Sensoren des ersten Zählers heißen wie bisher (`sensor.rf1_…`), die weiterer Zähler tragen die Nummer im Namen (`sensor.rf1_z2_…`). Wird ein Zähler entfernt, bleiben seine Daten in einem umbenannten Ordner erhalten; seine Sensoren liefern dann keine neuen Werte mehr.

### Wasserzähler mit Zeigern

Viele Wasserzähler zeigen ganze Kubikmeter auf Rollen und die Nachkommastellen auf kleinen Zifferblättern mit rotem Zeiger (x0,1 bis x0,0001). Richte den Zähler mit der Zählerart **Wasser** und so vielen Nachkommastellen ein, wie die Rollen zeigen (oft keine). Nach jeder erfolgreichen Prüfung sucht die App die roten Zeiger im Bild und meldet zusätzlich `sensor.rf1_zeiger_nachkomma` (Nachkommastellen aus den Zeigern) und `sensor.rf1_zaehlerstand_genau` (Zählerstand einschließlich dieser Stellen). Die Reihenfolge der Zifferblätter muss nicht eingestellt werden: Jedes Zifferblatt wiederholt das nächstfeinere, daran erkennt die App die Reihenfolge und gleicht kleine Messfehler aus. Werden nicht alle Zeiger gefunden oder liegt das Ergebnis unter dem letzten Stand, bleibt der genaue Stand unverändert. Die Zeiger müssen im Bild liegen und beleuchtet sein.

Die Zeiger zählen mit: `sensor.rf1_ocr_zaehlerstand` zeigt den Stand einschließlich der Zeiger (die Rollen allein stehen im Attribut `rollers`), und der Verbrauch – gesamt, heute, diesen Monat, dieses Jahr – steigt auf den Liter genau statt in ganzen Kubikmetern. Zusätzlich gibt es den Gesamtverbrauch in Litern als `sensor.rf1_verbrauch_gesamt_liter`, praktisch für Statistik-Karten und eigene Verbrauchszähler-Helfer. Geprüft und gebucht wird weiter über die Rollen. Findet die App die Zeiger einmal nicht, bleibt der letzte genaue Wert stehen; er fällt nie zurück.

Rollen und Zeiger werden gemeinsam ausgewertet, damit beim Weiterdrehen der letzten Rolle kein falscher Kubikmeter entsteht:

- Steht der erste Zeiger in der zweiten Hälfte seiner Runde, gilt für eine gerade drehende Rolle die niedrigere Zahl. Der nächste Kubikmeter zählt erst, wenn die Zeiger über 0 laufen.
- Ein Rollensprung, zu dem die Zeiger nicht passen, wird verworfen; auch eine zweite Aufnahme kann ihn nicht bestätigen. Ohne lesbare Zeiger übernimmt die App höchstens so viel, wie seit dem letzten Stand bei dem an diesem Zähler gelernten Durchfluss geflossen sein kann.
- Wurde trotzdem einmal ein Kubikmeter zu viel gebucht, nimmt die App ihn zurück, sobald die Rollen mehrmals wieder den richtigen Stand zeigen und die Zeiger dabei stillstehen.
- Steht die letzte Rolle kurz vor einem vollen Kubikmeter zwischen zwei Zahlen und ist nicht lesbar, ergänzt die App sie aus den Zeigern, wenn die übrigen Rollen passen und der Stand nur einen kleinen Schritt weitergegangen ist.
- Wird nur der gröbste Zeiger nicht gefunden, ergibt sich seine Stelle aus dem gespeicherten Stand und den feineren Zeigern. Die App nimmt den kleinsten passenden Wert (der Stand läuft nie voraus); ein Wechsel auf die nächste Zehntelstelle wartet auf die nächste Prüfung. Fehlt ein Zeiger in der Mitte, lässt die App die Nachkommastellen dieses eine Mal aus.
- Ein Anstieg unter einem halben Liter zählt erst, wenn ihn drei Lesungen in Folge zeigen. So wandert der Stand bei stehendem Wasser nicht durch kleine Messschwankungen nach oben.

In der Einrichtung und in den Einstellungen fragt die App bei einem Wasserzähler nach den Preisen für Frischwasser und Abwasser (je m³) und nach den jährlichen Grundgebühren. Alle Felder sind freiwillig. Mit einem Preis je Kubikmeter gibt es `sensor.rf1_wasserkosten_heute`, `…_diesen_monat` und `…_dieses_jahr`: Verbrauch × (Frischwasser + Abwasser) plus der Anteil der Grundgebühren für die bisherigen Tage.

### Digitale Zähler (LCD, z. B. Stromzähler)

Für Zähler mit Digitalanzeige (7-Segment-Ziffern) unter *Einrichtung* die **Anzeigeart „digital“** wählen. Die App sucht dann das Ziffernfeld der Anzeige selbst, gleicht schräg stehende Ziffern aus und liest jede Ziffer aus ihren Segmenten – ohne Texterkennung. Das gilt für den Test mit eigenem Foto und für die automatischen Prüfungen. Spiegelungen auf der Anzeige verdecken Segmente; unklare Ziffern erscheinen als „?“. Eine Selbsteinrichtung mit Rahmensuche braucht die Digitalanzeige nicht: Nach dem Umstellen der Anzeigeart laufen die Prüfungen sofort, und „Selbsteinrichtung starten“ sucht die Ziffernzeile einfach neu. Ist ein Segment halb verdeckt oder überstrahlt, bleibt die Stelle offen („?“), statt eine falsche Ziffer zu melden.

### Impulszähler (optional, Reed-Kontakt)

Viele Gaszähler haben in der letzten Rolle einen Magneten (Aufdruck z. B. „1 Imp ≙ 0,01 m³“). Ein Reed-Kontakt oder Impulssensor darunter zählt jede Umdrehung. Die Firmware der Zählerkamera bringt dafür den Baustein `common/impulszaehler.yaml` mit: Reed-Kontakt zwischen einen freien GPIO und GND, in der Board-Datei `impuls_pin` und die Zeile `impulse: …` einkommentieren, Firmware neu aufspielen. Home Assistant bekommt dann den Sensor „Impulse gesamt“.

In der App unter **Einstellungen → Impulszähler** diesen Sensor eintragen. Den Wert je Impuls lernt die App aus den Foto-Ablesungen selbst oder du stellst ihn fest ein. Das Foto bleibt die Hauptquelle:

- Jede bestätigte Ablesung wird mit den gezählten Impulsen gegengeprüft; das Ergebnis steht im Prüfergebnis („Der Impulszähler bestätigt den Stand.“ oder die erwartete Abweichung).
- Zwischen den Fotos führt die App den Stand Impuls für Impuls im Sensor `sensor.rf1_zaehlerstand_live` fort. Er geht nie rückwärts und eignet sich auch für Statistiken.
- Ein Neustart des ESP setzt die Impulse auf 0; die App nimmt dann die nächste Ablesung als neuen Startpunkt.

**Stromzähler:** Statt des Reed-Kontakts ein Lichtsensor-Modul (Fotodiode mit digitalem Ausgang) vor die blinkende LED „imp/kWh“ kleben und gegen Fremdlicht abdecken. Mit dem Poti am Modul die Schwelle so einstellen, dass die Modul-LED nur beim Blitz aufleuchtet. In der Board-Datei zusätzlich `impuls_filter: 20ms` und `impuls_filter_modus: EDGE` setzen; zählt das Modul die Pausen statt der Blitze, `impuls_invertiert: "false"`. In der Einrichtung die **Zählerart** auf „Strom“ stellen, dann melden die Sensoren kWh. Die Impulsrate (z. B. 10 000 Imp./kWh) steht auf dem Zähler und lässt sich fest einstellen oder lernen.

### Leckwarnung (Wasserzähler)

Bei Wasserzählern wertet die App den gebuchten Verbrauch zusätzlich auf Lecks aus. Der Sensor `binary_sensor.rf1_leckverdacht` (beim zweiten Zähler `binary_sensor.rf1_z2_leckverdacht`) steht auf „Nass“, sobald eines von zwei Mustern auftritt:

- **Dauerverbrauch:** In 24 Stunden stand der Zähler keine einzige Stunde still. Das passt zu einem tropfenden Hahn, einer nachlaufenden Toilettenspülung oder einer Undichtigkeit. Die Warnung endet von selbst, sobald der Zähler wieder eine Stunde stillsteht. In den ersten 24 Stunden nach dem Start wird nichts gemeldet.
- **Hoher Dauerdurchfluss:** Zwei Stunden lang lief ohne eine Pause von 20 Minuten Wasser, im Mittel mindestens 300 Liter pro Stunde. Das passt zu einem geplatzten Schlauch, aber auch zu Gartenbewässerung oder dem Befüllen eines Pools. Fehlen in dieser Zeit Ablesungen für mehr als 30 Minuten, wird nichts gemeldet, weil in der Lücke eine Pause gelegen haben kann.

Ausgewertet werden nur bestätigte Ablesungen mit ihrem Aufnahmezeitpunkt; ausgefallene Prüfungen sehen also nicht wie ein Stillstand aus. Je feiner der Zähler zählt (Zeiger oder drei Nachkommastellen), desto kleinere Lecks fallen auf. Beim Start einer Warnung erscheint ein Hinweis in Home Assistant; sind Benachrichtigungen eingerichtet, geht die Meldung auch aufs Handy und an das eingetragene Ziel. Hängen mehrere Wohnungen an einem Zähler, gilt die Warnung für alle zusammen.

### Schwierige Bilder, Spiegelungen und Experimente

- **Spiegelung des Blitzes:** Überstrahlt ein Reflex dauerhaft dieselbe Ziffer, erkennt die Selbsteinrichtung das selbst und schließt mit den übrigen Ziffern ab. Die verdeckte Stelle ergänzt die App aus dem letzten bestätigten Stand, wenn nur ein Wert zum maximalen Durchfluss passt. Fehlt ein solcher Stand, bittet die Übersicht einmal um den aktuellen Zählerstand.
- **Experimentelle Funktionen** (Einstellungen → Automatik im Hintergrund verbessern → Experimentelle Funktionen testen): standardmäßig aus. Angehakte Verfahren laufen nur zur Probe mit (Schattenmodus), nur bei freier Rechenleistung; es zählt weiterhin nur das bewährte Ergebnis. Beide stehen im **Schattenmodus-Protokoll** (Werkzeuge › Debug-Protokoll), das du herunterladen und mitschicken kannst. Zur Wahl stehen: Schätzung unklarer Nachkommastellen, Stillstand per Bildvergleich, Perspektivkorrektur, Sieben-Segment-Erkennung, Ausrichtung des Kamerabilds, Vorsortierung der Rahmen und Ergänzung einzelner unklarer Stellen aus Rollen- und Zeilen-Leser. Was sich im Schattenmodus bewährt, wird fest eingebaut – so ist seit 0.5.53 die Ausrichtung am Farbwechsel der Rollen Teil der Selbsteinrichtung.
- **Zusätzliche Leser für unklare Ziffern** (seit 0.6.8 Standard, abschaltbar unter Einstellungen → Automatik im Hintergrund verbessern): Bleibt eine verglichene Ziffer unklar, lesen ein Rollen-Leser (Stellung jeder Rolle) und ein Zeilen-Leser (ganze Ziffernreihe, PP-OCR) das Bild zusätzlich. Ergänzt wird nur, wenn beide dasselbe lesen und keiner einer sicher erkannten Ziffer widerspricht; der Stand durchläuft danach dieselben Prüfungen wie jede Ablesung. Beide Leser stammen aus dem Projekt VisionState (Apache-2.0, siehe SOURCES.md).
- **Bildqualität bestimmt die Dauer:** Je schlechter das Kamerabild (Unschärfe, Spiegelungen, schwaches Licht, sehr schräger Blickwinkel), desto länger dauern Einrichtung und Optimierung. Ein scharfes Bild ohne Lichtfleck auf den Ziffern spart am meisten Zeit. Den Hinweis in der App kannst du mit einem Häkchen dauerhaft ausblenden und in den Einstellungen wieder einschalten.
- **Fehler melden** (Werkzeuge → Debug-Protokoll, und im Hinweis bei wiederholten Fehlprüfungen): öffnet ein vorausgefülltes GitHub-Formular ohne private Daten. Das Debug-Protokoll hängst du selbst an.

### Home Assistant

| Entität | Inhalt |
| --- | --- |
| `sensor.rf1_ocr_zaehlerstand` | erkannter Zählerstand |
| `sensor.rf1_verbrauch_gesamt` | Gesamtverbrauch für das Energie-Dashboard (je nach Zähler unter Gas oder Wasser auswählen) |
| `sensor.rf1_verbrauch_gesamt_kwh` | Gesamtverbrauch in kWh, wenn Zustandszahl und Brennwert oder der Umrechnungsfaktor eingetragen sind |
| `sensor.rf1_verbrauch_heute`, `…_diesen_monat`, `…_dieses_jahr` | Verbrauch des laufenden Tages, Monats und Jahres in m³; beginnt um Mitternacht bzw. zum Monats- und Jahreswechsel neu |
| `sensor.rf1_verbrauch_heute_kwh`, `…_diesen_monat_kwh`, `…_dieses_jahr_kwh` | dasselbe in kWh, wenn die Umrechnungswerte eingetragen sind |
| `sensor.rf1_gaskosten_heute`, `…_diesen_monat`, `…_dieses_jahr` | Gaskosten in Euro (kWh × Arbeitspreis plus anteiliger Grundpreis), wenn zusätzlich der Arbeitspreis eingetragen ist |
| `sensor.rf1_wasserkosten_heute`, `…_diesen_monat`, `…_dieses_jahr` | Wasserkosten in Euro bei Wasserzählern (m³ × Frischwasser plus Abwasser, dazu anteilige Grundgebühren), wenn ein Preis je m³ eingetragen ist |
| `sensor.rf1_zeiger_nachkomma`, `sensor.rf1_zaehlerstand_genau` | Wasserzähler mit Zeigern: Nachkommastellen aus den Zeigern und Zählerstand einschließlich dieser Stellen |
| `sensor.rf1_verbrauch_gesamt_liter` | Wasserzähler: Gesamtverbrauch litergenau in Litern |
| `binary_sensor.rf1_leckverdacht` | Wasserzähler: Leckverdacht (Dauerverbrauch oder hoher Dauerdurchfluss), siehe [Leckwarnung](#leckwarnung-wasserzähler) |
| `sensor.rf1_zaehlerstand_live` | mit Impulszähler: Stand, zwischen den Fotos Impuls für Impuls fortgeführt |
| `sensor.rf1_pruefstatus` | Ergebnis der letzten Prüfung |
| `sensor.rf1_kontrollbild` | letztes Kontrollbild |

Die Namen gelten für den ersten Zähler; bei weiteren Zählern steht die Nummer im Namen (`sensor.rf1_z2_…`, `binary_sensor.rf1_z2_…`).

#### Sensoren mit eindeutiger ID (MQTT)

Die App schreibt ihre Sensoren direkt in Home Assistant. Solche Sensoren haben keine eindeutige ID: Sie lassen sich in Home Assistant nicht umbenennen, keinem Bereich zuordnen und nicht ausblenden. Für Langzeitstatistik, Energie-Dashboard und InfluxDB spielt das keine Rolle; dort zählt der Name der Entität.

Wer die eindeutige ID braucht, schaltet unter **Einstellungen → Automatik im Hintergrund verbessern** den Punkt **Sensoren über MQTT anlegen** ein. Voraussetzung ist ein eingerichteter MQTT-Dienst in Home Assistant, zum Beispiel die App Mosquitto mit der Integration MQTT. Die Sensoren gehen dann nach und nach, jeweils mit ihrem nächsten Wert, an den MQTT-Dienst über. Sie behalten ihren Namen und ihre Statistik, bekommen eine eindeutige ID und hängen an einem Gerät je Zähler; der angezeigte Name beginnt danach mit dem Namen des Geräts. Das Kontrollbild bleibt beim bisherigen Weg. Der Schalter gilt je Zähler und ist anfangs aus.

Die App prüft nach der Übergabe, ob Home Assistant die Sensoren anzeigt. Wenn nicht (etwa weil die Integration MQTT fehlt), nimmt sie alles zurück und schreibt die Sensoren wieder direkt; der Grund steht im Protokoll der App. Für einen neuen Versuch den Schalter aus- und wieder einschalten. Findet die App keinen MQTT-Dienst, bleibt alles wie bisher. Nach dem Ausschalten schreibt die App die Sensoren wieder direkt; in Home Assistant vergebene Namen und Bereiche gehen dabei verloren. Wer einen Sensor umbenennt, muss den neuen Namen auch in eigenen Dashboards und Automationen eintragen.

Nach einem App-Update oder Neustart lädt die geöffnete Weboberfläche selbst neu. Ist die App nicht erreichbar, steht „Nicht aktuell“ am Zählerstand.

## English

**Version 0.7.39 (22 Dec 2026).** The app reads your meter locally from a camera image. It is not a certified measurement.

### Setup

1. Start the app and open the web UI. The setup wizard guides you through six steps: choose the **camera**, describe the **meter** (gas, water or electricity, rollers or digital display, digits before and after the decimal point), read the **reading** yourself (optional, helps the automatic setup), find the **digits**, enter **prices** (optional) and **done**.
2. **Image source:** build a meter camera, ESPHome or Home Assistant camera (also a security camera or phone), AI on the Edge / SLFork, or **ESP as camera only** (the app only fetches the image and reads it itself).
3. **Automatic setup:** the app finds the digit area and confirms it on several images. Once seven digits are certain, automatic checks run. The eighth digit is fine-tuned in the background ("Optimisation running", with a maximum duration).
   The **Overview** shows how far it is under "Setup progress" while the setup runs: finished steps ticked, the current step highlighted, the frames found below.
4. If the detected frame is wrong, draw it yourself in the wizard.

The camera does not have to hang straight: automatic setup finds the counter tilted (up to about 45°), sideways or upside down. On counters with red decimal rollers it tells the position by the change of colour. If the camera later shifts a little, the **self-repair** searches the frame again by itself.

When **3 decimal places** are configured but the setup has only confirmed seven digits, routine checks temporarily compare **2 decimal places**. The saved setting is not changed. The seven verified digits are compared with the reference **without rounding** by the unknown eighth digit. The overview marks the eighth digit as unconfirmed, and the separate background search resumes after restarts and unsuccessful runs (at least one hour between starts). Previously verified seven-digit readings and consumption history remain intact. The third decimal place becomes verified only after a successful cross-check.

### Using the app

- **Overview:** reading, status, last and next check, consumption of the last 24 hours.
- **Settings:** check interval, comparison precision, maximum flow, notifications.
- **Tools:** manual test with the current camera image or a photo of your own. If the photo has another size than the camera pictures (e.g. a phone photo of the whole meter), the app searches the counter in it by itself. Use the photo in full resolution, not shrunk by a messenger.
- **Pause automatic checks** stops scheduled checks; the pause survives restarts.

### Precision

How many decimal places are compared is set in the wizard under **Compare through**. The third one is compared only with **precision mode** switched on; it is experimental because the fast-moving last roller is often not recognised reliably. If the last compared roller is turning, the app confirms that one check with one decimal place less instead of failing it. If the same digit stays unclear several times in a row, its frame probably sits beside the roller: the app says so and searches the eighth digit's frame again in the background.

So far the app runs permanently on one gas meter with a roller counter and one water meter with rollers and pointer dials. Other meter models have hardly been tested; feedback is very welcome.

### Plausibility

- Every check is confirmed with a second image.
- The last confirmed reading helps reading: whole-number digits that are impossible after it (e.g. an 8 read as 6) do not count.
- Image rotation can be set in 0.1° steps. With a manual crop automatic setup determines the fine angle right away, and the app then measures the tilt of the digit row on every check and corrects it once several measurements agree (at most ±2°).
- If up to three digits stay unclear after the OCR attempts, the app nudges only their frames and reads them again (at most 10 extra single-digit reads).
- Jumps above the maximum flow (default 6 m³/h, set it to the meter's Qmax) are rejected. The flow the app has learnt on your meter while running counts as well.
- If only the first digit is read differently (a 4 for a 1, for example) while all other fixed digits match the verified reading, the app takes the first digit from the verified reading instead of rejecting the check.
- On water meters with pointer dials the app checks rollers and pointers against each other, see [Water meters with pointer dials](#water-meters-with-pointer-dials).
- A single lower reading is rejected. If at least three consistent readings over 15 minutes show a lower value, the app accepts it without booking negative or duplicate consumption.

### Meter camera in one click

There is ready-made ESPHome firmware for the most common camera boards. No ESPHome knowledge is needed.

| Board | Flash | Status |
|---|---|---|
| AI-Thinker ESP32-CAM (with the ESP32-CAM-MB programmer board) | LED | tested |
| ESP32-S3-CAM: Freenove ESP32-S3 WROOM CAM, AI-Thinker ESP32-S3-CAM | RGB LED | tested |
| Seeed XIAO ESP32S3 Sense | – | untested, feedback welcome |
| Waveshare ESP32-S3-ETH (network cable, also PoE) | – | untested, feedback welcome |

1. In the setup wizard choose **Build a meter camera**, tap your board and open **Install firmware** – or go straight to the [installer page](https://eifellayer.github.io/meter-ocr/). Use Chrome or Edge on a computer with the board connected by USB.
2. Press **Install**, pick the port and then enter your Wi-Fi. If no Wi-Fi prompt appears, the camera opens its own Wi-Fi “zaehlerkamera-…”; connect your phone to it and enter your Wi-Fi there. You also find the installer later in the app under **Tools › Meter camera firmware**. The first start after the installation takes up to half a minute; keep the window open until then. If the prompt still did not come, **Set up Wi-Fi** on the installer page connects to the already flashed camera again and enters the Wi-Fi without installing again. Some boards do not restart by themselves after the installation: press RESET (also labelled “EN” or “RST”) once before. The firmware is built for the camera boards in the table; other ESP32 boards without a camera are not supported.
3. As soon as Home Assistant has found the new **meter camera**, the wizard shows **Add to Home Assistant** – one click, and it then picks the camera by itself. You can also add it under Settings → Devices & services. The app takes over flash, exposure and gain.

The firmware detects the camera chip itself (OV2640, OV3660, OV5640) and takes pictures at the highest resolution the chip delivers (OV2640: 1600×1200 pixels). If the picture is mirrored or upside down, switch **Bild spiegeln** (mirror) or **Bild umdrehen** (flip) on the device in Home Assistant. The extras **WLAN-Kanal** (Wi-Fi channel) and **WLAN-Zugangspunkt** (access point) are off by default; switch them on in the setup wizard under **Build a meter camera** without flashing again (or at the device in Home Assistant). New firmware shows up as a normal update in Home Assistant. To keep building it yourself, take the camera over in the ESPHome Device Builder with **Adopt**; the configuration lives in the repository's `esphome/` folder. An ESPHome camera of your own keeps working, of course.

### ESPHome camera with flash (ESP32-CAM)

Create a new ESP32 device in the ESPHome Device Builder (the wizard creates Wi-Fi, API and OTA settings), then add this part. `max_power: 60%` prevents resets caused by the bright LED and reduces glare; `frequency: 19531Hz` prevents horizontal stripes in the picture and a whining board while dimming. In the app choose **ESPHome / Home Assistant camera** as image source and enter the flash entity under **Light for the picture**: like AI on the Edge, the app switches it on briefly (1.5 seconds), takes the picture and switches it off again.

```yaml
esp32:
  board: esp32cam

esp32_camera:
  name: Gaszähler
  external_clock:
    pin: GPIO0
    frequency: 20MHz
  i2c_pins:
    sda: GPIO26
    scl: GPIO27
  data_pins: [GPIO5, GPIO18, GPIO19, GPIO21, GPIO36, GPIO39, GPIO34, GPIO35]
  vsync_pin: GPIO25
  href_pin: GPIO23
  pixel_clock_pin: GPIO22
  power_down_pin: GPIO32
  resolution: 800x600
  jpeg_quality: 10
  max_framerate: 2 fps
  idle_framerate: 1 fps
  vertical_flip: false
  horizontal_mirror: true

output:
  - platform: ledc
    pin: GPIO4
    id: blitz_ausgang
    frequency: 19531Hz
    max_power: 60%

light:
  - platform: monochromatic
    id: blitz
    output: blitz_ausgang
    name: Blitz
    restore_mode: ALWAYS_OFF
    default_transition_length: 0s
    on_turn_on:
      - delay: 30s
      - light.turn_off: blitz
```

### Several meters

A row with one button per meter sits under the page header. **Manage meters** adds a further meter (up to four), renames or removes it. Every meter has its own camera, settings, statistics and sensors; a new meter starts with the setup assistant. The sensors of the first meter keep their names (`sensor.rf1_…`), those of further meters carry the number (`sensor.rf1_z2_…`). When a meter is removed, its data is kept in a renamed folder; its sensors then stop delivering new values.

### Water meters with pointer dials

Many water meters show whole cubic metres on rollers and the decimals on small dials with a red pointer (x0.1 to x0.0001). Set the meter up with the meter kind **Water** and as many decimals as the rollers show (often none). After every successful check the app looks for the red pointers in the picture and also reports `sensor.rf1_zeiger_nachkomma` (decimals from the pointers) and `sensor.rf1_zaehlerstand_genau` (reading including them). The order of the dials need not be set: every dial repeats the next finer one, which tells the app the order and evens out small measuring errors. When not all pointers are found or the result is below the last reading, the precise reading is left as it was. The pointers must be in the picture and lit.

The pointers count: `sensor.rf1_ocr_zaehlerstand` shows the reading including the pointers (the rollers alone are in the attribute `rollers`), and the consumption – total, today, this month, this year – rises to the litre instead of in whole cubic metres. The total consumption in litres is also available as `sensor.rf1_verbrauch_gesamt_liter`, handy for statistics cards and your own utility meter helpers. Checking and booking still rely on the rollers. When the app does not find the pointers once, the last exact value stays; it never steps back.

Rollers and pointers are evaluated together so that no false cubic metre appears while the last roller turns on:

- While the first pointer is in the second half of its turn, a turning roller counts as the lower number. The next cubic metre counts once the pointers pass 0.
- A roller jump the pointers do not fit is rejected; a second picture cannot confirm it either. Without readable pointers the app takes at most what can have run since the last reading at the flow learnt on this meter.
- If a cubic metre was booked too many all the same, the app takes it back once the rollers show the right reading several times again while the pointers stand still.
- When the last roller stands between two numbers just before a full cubic metre and cannot be read, the app fills it from the pointers, provided the other rollers agree and the reading has moved on by a small step only.
- When only the coarsest pointer is not found, its digit follows from the stored reading and the finer pointers. The app takes the smallest fitting value (the reading never runs ahead); a change to the next tenth waits for the next check. With a pointer missing in between, the app leaves the decimals out this once.
- A rise below half a litre counts only once three readings in a row show it, so the reading does not creep up through small measuring noise while no water runs.

In the setup and in the settings the app asks a water meter for the prices of fresh water and waste water (per m³) and for the yearly standing charges. All fields are optional. With a price per cubic metre there are `sensor.rf1_wasserkosten_heute`, `…_diesen_monat` and `…_dieses_jahr`: consumption × (fresh water + waste water) plus the share of the standing charges for the days so far.

### Digital meters (LCD, e.g. electricity meters)

For meters with a digital display (seven-segment digits) choose **display type “digital”** in the setup. The app then finds the digit field of the display itself, straightens slanted digits and reads each digit from its segments – without text recognition. This applies to the test with your own photo and to the automatic checks. Reflections on the display hide segments; unclear digits show as “?”. A digital display needs no self-setup with a frame search: after switching the display type the checks run at once, and “start self-setup” simply searches the digit row again. When a segment is half hidden or washed out by glare, the position stays open (“?”) instead of reporting a wrong digit.

### Pulse counter (optional, reed contact)

Many gas meters have a magnet in the last roller (marked e.g. “1 imp = 0.01 m³”). A reed contact or pulse sensor below it counts every turn. The meter camera firmware includes `common/impulszaehler.yaml` for this: reed contact between a free GPIO and GND, uncomment `impuls_pin` and the `impulse: …` line in the board file, flash again. Home Assistant then gets the sensor “Impulse gesamt”.

Enter that sensor in the app under **Settings → Pulse counter**. The app learns the value of one pulse from the photo readings, or you set it. The photo stays the main source:

- Every confirmed reading is checked against the counted pulses; the result appears in the check result.
- Between photos the app carries the reading forward pulse by pulse in `sensor.rf1_zaehlerstand_live`. It never steps back and also suits statistics.
- A restart of the ESP resets the pulses to 0; the app then takes the next reading as its new starting point.

**Electricity meters:** Instead of the reed contact, stick a light sensor module (photodiode with digital output) in front of the blinking “imp/kWh” LED and shield it from ambient light. Turn the module's potentiometer until its own LED lights up only with each flash. In the board file also set `impuls_filter: 20ms` and `impuls_filter_modus: EDGE`; if the module counts the pauses instead of the flashes, set `impuls_invertiert: "false"`. In the setup set the **meter type** to “electricity”, then the sensors report kWh. The pulse rate (e.g. 10,000 imp./kWh) is printed on the meter and can be set or learned.

### Leak warning (water meters)

For water meters the app also checks the booked consumption for leaks. The sensor `binary_sensor.rf1_leckverdacht` (for the second meter `binary_sensor.rf1_z2_leckverdacht`) turns to “Wet” when one of two patterns appears:

- **Continuous consumption:** within 24 hours the meter did not stand still for a single hour. This fits a dripping tap, a running toilet cistern or a leak. The warning ends on its own once the meter stands still for an hour again. Nothing is reported during the first 24 hours after the start.
- **High continuous flow:** for two hours water ran without a pause of 20 minutes, on average at least 300 litres an hour. This fits a burst hose, but also watering the garden or filling a pool. If readings are missing for more than 30 minutes in that time, nothing is reported, because a pause may lie in the gap.

Only confirmed readings with their capture time are used, so failed checks do not look like a standstill. The finer the meter counts (pointer dials or three decimals), the smaller the leaks it notices. When a warning starts, a notice appears in Home Assistant; with notifications set up, the message also goes to the phone and the configured target. If several flats share one meter, the warning covers all of them together.

### Difficult images, reflections and experiments

- **Flash reflection:** If a reflection permanently washes out the same digit, automatic setup detects it and finishes with the remaining digits. The app fills the hidden digit from the last confirmed reading when only one value fits the maximum flow. Without such a reading the overview asks once for the current meter reading.
- **Experimental functions** (Settings → Improve automatic checks in the background → Test experimental functions): off by default. Ticked procedures only run alongside for trial (shadow mode), only with spare capacity; only the proven result counts. Both are written to the **shadow mode log** (Tools › Debug log), which you can download and send along. Available: estimate of unclear decimals, standstill by picture comparison, perspective correction, seven-segment recognition, orientation of the camera picture, presorting of frames and filling single unclear digits from the roller and row reader. What proves itself in shadow mode is built in for good – since 0.5.53 the orientation by the colour change of the rollers is part of automatic setup.
- **Extra readers for unclear digits** (standard since 0.6.8, can be switched off under Settings → Improve automatic checks in the background): when a compared digit stays unclear, a roller reader (position of each roller) and a row reader (whole digit row, PP-OCR) read the picture as well. A digit is filled only when both read the same and neither contradicts a digit read with certainty; the reading then passes the same checks as any other. Both readers come from the VisionState project (Apache-2.0, see SOURCES.md).
- **Image quality sets the pace:** the worse the camera picture (blur, reflections, weak light, a very steep angle), the longer setup and optimisation take. A sharp picture without a light spot on the digits saves the most time. You can hide the notice in the app for good with a tick and switch it on again in the settings.
- **Report a problem** (Tools → Debug log, and in the notice after repeated failed checks): opens a prefilled GitHub form without private data. Attach the debug log yourself.

### Home Assistant

| Entity | Content |
| --- | --- |
| `sensor.rf1_ocr_zaehlerstand` | recognised meter reading |
| `sensor.rf1_verbrauch_gesamt` | total consumption for the Energy dashboard (select under gas or water, depending on the meter) |
| `sensor.rf1_verbrauch_gesamt_kwh` | total consumption in kWh once gas state factor and calorific value, or the conversion factor, are set |
| `sensor.rf1_verbrauch_heute`, `…_diesen_monat`, `…_dieses_jahr` | consumption of the current day, month and year in m³; starts again at midnight and at the change of month and year |
| `sensor.rf1_verbrauch_heute_kwh`, `…_diesen_monat_kwh`, `…_dieses_jahr_kwh` | the same in kWh once the conversion values are set |
| `sensor.rf1_gaskosten_heute`, `…_diesen_monat`, `…_dieses_jahr` | gas costs in euros (kWh × energy price plus the share of the standing charge) once the energy price is set as well |
| `sensor.rf1_wasserkosten_heute`, `…_diesen_monat`, `…_dieses_jahr` | water costs in euros for water meters (m³ × fresh water plus waste water, plus the share of the standing charges) once a price per m³ is set |
| `sensor.rf1_zeiger_nachkomma`, `sensor.rf1_zaehlerstand_genau` | water meters with pointer dials: decimals from the pointers and reading including them |
| `sensor.rf1_verbrauch_gesamt_liter` | water meters: total consumption to the litre, in litres |
| `binary_sensor.rf1_leckverdacht` | water meters: suspected leak (continuous consumption or high continuous flow), see [Leak warning](#leak-warning-water-meters) |
| `sensor.rf1_zaehlerstand_live` | with a pulse counter: reading carried forward pulse by pulse between photos |
| `sensor.rf1_pruefstatus` | result of the last check |
| `sensor.rf1_kontrollbild` | latest control image |

#### Sensors with a unique ID (MQTT)

The app writes its sensors straight into Home Assistant. Such sensors have no unique ID: they cannot be renamed, assigned to an area or hidden in Home Assistant. Long-term statistics, the Energy dashboard and InfluxDB do not need it; they go by the name of the entity.

If you need the unique ID, switch on **Create the sensors over MQTT** under **Settings → Improve automatic checks in the background**. This needs a configured MQTT service in Home Assistant, for example the Mosquitto app with the MQTT integration. The sensors then move to the MQTT service one after the other, each with its next value. They keep their names and statistics, get a unique ID and belong to one device per meter; the shown name then starts with the name of the device. The control image stays on the present way. The switch applies per meter and starts switched off.

After the handover the app checks whether Home Assistant shows the sensors. If not (for example because the MQTT integration is missing), it takes everything back and writes the sensors directly again; the reason is in the log of the app. Switch off and on again for a new attempt. If the app finds no MQTT service, everything stays as before. After switching it off the app writes the sensors directly again; names and areas given in Home Assistant are lost. If you rename a sensor, enter the new name in your own dashboards and automations as well.

The names are those of the first meter; further meters carry their number (`sensor.rf1_z2_…`, `binary_sensor.rf1_z2_…`).

After an app update or restart, an open web UI reloads itself. If the app cannot be reached, the reading shows "Not current".

---

[GNU GPLv3 oder später / or later](../LICENSE) · Fragen, Fehler, Rückmeldungen / questions and feedback: [GitHub Issues](https://github.com/Eifellayer/meter-ocr/issues) · [amr@eifel-layer.de](mailto:amr@eifel-layer.de)
