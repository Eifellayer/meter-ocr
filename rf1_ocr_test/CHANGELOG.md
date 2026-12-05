# Changelog

Das Datum ist der Tag der Veröffentlichung. Die Versionen bis 0.5.18 entstanden zwischen dem 18. und 22.11.2026; für sie ist kein einzelnes Datum mehr erhalten. · *The date is the day of release. Versions up to 0.5.18 were made between 18 and 22 November 2026; no single date has been kept for them.*

## 0.7.8 – 05.12.2026

- **Selbsteinrichtung erkennt eine Digitalanzeige von selbst.** Ist als Anzeigeart ein Rollenzählwerk gewählt, schaut eine vom Nutzer gestartete Einrichtung in den ersten Bildern trotzdem nach einer Digitalanzeige (LCD). Liest sie dort alle Ziffern und passen sie zum eingegebenen Zählerstand – oder ohne Eingabe in zwei Bildern gleich –, stellt die App die Anzeigeart auf „digital“ um und liest ab dann die Anzeige. Sonst läuft die Rollensuche wie bisher.
- **Digitalanzeigen werden aus dem vollen Kamerabild gelesen.** Bei großen Kamerabildern sucht und liest die App die Ziffernreihe einer Digitalanzeige im vollen Bild statt im verkleinerten Arbeitsbild.
- **Suche mit eingegebenem Stand: breitere Reihen zuerst.** Bleiben Ziffern am Rand der Reihe ungelesen, probiert die Feinsuche zuerst breitere Reihen. Steht die letzte Rolle gerade zwischen zwei Ziffern, reicht es, wenn alle Ziffern davor gelesen sind und zum eingegebenen Stand passen; bei Zählern mit Zeigern dreht diese Rolle ständig.
- *English:* The setup recognises a digital display by itself. With rollers chosen as display type, a setup started by the user still looks for a digital display (LCD) in the first pictures. When it reads all digits there and they fit the entered reading – or, without one, are the same in two pictures – the app switches the display type to "digital" and reads the display from then on. Otherwise the roller search runs as before. Digital displays are read from the full camera picture: with large camera pictures the app searches and reads the digit row of a digital display in the full picture instead of the reduced working picture. Search with the entered reading: wider rows first when digits at the ends of the row stay unread. When the last roller stands between two digits, it is enough that all digits before it are read and fit the entered reading; on meters with pointer dials this roller turns all the time.

## 0.7.7 – 05.12.2026

- **Selbsteinrichtung sucht die Ziffernreihe in jeder Richtung.** Ein runder Wasserzähler hängt oft beliebig verdreht, und sein kleines Zählwerk steht zwischen viel anderer Schrift. Wurde der Zählerstand eingegeben und hat das Zählwerk keine Nachkommastellen, probiert die Einrichtung das Bild jetzt einmal in allen Richtungen durch. Wo sich in mehreren benachbarten Richtungen eine Ziffernreihe zeigt, liegt das Zählwerk; dort wird mit dem eingegebenen Stand gelesen. Die kleinen Zeiger eines Wasserzählers zeigen dabei, wo das Zählergesicht liegt; ohne Zeiger wird die Bildmitte durchsucht.
- *English:* The setup searches the digit row in every direction. A round water meter is often mounted turned by any angle, and its small counter sits among much other print. When the reading has been entered and the counter has no decimals, the setup now tries the picture once in all directions. Where a digit row shows up in several neighbouring directions, the counter lies; there it is read with the entered reading. The small pointer dials of a water meter show where the meter's face is; without dials the middle of the picture is searched.

## 0.7.6 – 05.12.2026

- **Große Kamerabilder: suchen im Arbeitsmaß, lesen aus dem vollen Bild.** Liefert die Kamera Bilder mit mehr als 800 Pixeln Kantenlänge (Zählerkamera-Firmware ab 1.0.2), arbeiten Suche, Rahmen und alle gespeicherten Koordinaten weiter auf einem Bild mit höchstens 800 Pixeln. Nur die Ziffern werden aus dem vollen Kamerabild geschnitten und damit größer gelesen. Gespeicherte Rahmen bleiben nach einem Firmware-Update gültig, und die Suche wird durch die größeren Bilder nicht langsamer.
- **Automatische Vierteldrehung zurückhaltender.** Die Selbsteinrichtung dreht das Bild nur noch selbst, solange sie gar nichts findet, das wie ein Zählwerk aussieht. Ein gefundenes, aber schlecht gelesenes Zählwerk ist kein Grund mehr zu drehen.
- **Suche mit eingegebenem Stand greift früher.** Schon zwei passende Ziffern ohne Widerspruch starten die Feinsuche nach der passenden Reihe.
- *English:* Large camera pictures: search on the working size, read from the full picture. When the camera delivers pictures with more than 800 pixels per side (meter camera firmware 1.0.2 and later), the search, the frames and all stored coordinates keep working on a picture of at most 800 pixels. Only the digits are cut from the full camera picture and so read larger. Stored frames stay valid after a firmware update, and larger pictures do not slow the search down. The automatic quarter turn is more careful: the setup only turns the picture itself while it finds nothing that looks like a counter. The search with the entered reading starts earlier: two matching digits without a contradiction start the close search for the fitting row.

## 0.7.5 – 05.12.2026

- **Suche mit eingegebenem Stand findet kleine Ziffern.** Auf kleinen Ziffern wird eine schmale 1 am Ende der Reihe nur gelesen, wenn die Reihe knapp um die Ziffern liegt und gerade steht. Die Suche probiert bei einer fast passenden Reihe jetzt flachere, leicht verschobene und um wenige Grad gedrehte Reihen durch. Sie darf pro Bild länger suchen und schreibt ins Protokoll, was sie gelesen hat.
- *English:* The search with the entered reading finds small digits. On small digits a thin 1 at the end of the row is only read when the row fits closely around the digits and lies straight. For a row that nearly fits, the search now tries flatter, slightly moved rows and rows turned by a few degrees. It may search longer per picture and logs what it read.

## 0.7.4 – 05.12.2026

- **Ersteinrichtung: Wasserzähler ohne Nachkommastellen vorbelegt.** Wer im Schritt „Zähler beschreiben“ die Zählerart Wasser wählt, bekommt die Nachkommastellen auf 0 gestellt und einen kurzen Hinweis dazu: Bei Zählern mit kleinen Zeigern zählen nur die Ziffernrollen, die Zeiger liest die App zusätzlich. Vorher blieb die Vorgabe mit drei Nachkommastellen stehen, und die Einrichtung suchte eine Ziffernreihe, die es auf solchen Zählern nicht gibt. Die Zahl lässt sich weiterhin ändern, zum Beispiel für Wasserzähler mit acht Rollen.
- **Automatische Vierteldrehung auch ohne eingegebenen Zählerstand.** Bei Zählwerken ohne Nachkommastellen dreht die Selbsteinrichtung das Bild jetzt auch dann selbst um 90°, wenn kein Zählerstand eingegeben wurde und sie in drei Bildern weniger als drei Ziffern lesen konnte.
- *English:* First setup: water meters are preset without decimal places. Choosing the meter kind water in the step "Describe the meter" sets the decimal places to 0 and shows a short note: on meters with small pointer dials only the roller digits count, the app reads the dials in addition. Before, the default of three decimal places stayed, and the setup searched for a digit row such meters do not have. The number can still be changed, for example for water meters with eight rollers. Automatic quarter turn without an entered reading: for registers without decimals the setup now also turns the picture by 90° itself when no reading was entered and it read fewer than three digits in three pictures.

## 0.7.3 – 05.12.2026

- **Selbsteinrichtung: gemerkte Rahmen gelten nur für die Bilddrehung, in der sie gefunden wurden.** Nach einer Vierteldrehung oder Spiegelung des Bildes konnte ein Neustart der Einrichtung einen früher gemerkten Rahmen wieder als Startpunkt nehmen, obwohl er im gedrehten Bild an der falschen Stelle liegt. Die Einrichtung hing dann an diesem Rahmen fest. Rahmen aus ungedrehten Bildern bleiben gültig.
- **Suche mit eingegebenem Stand auch Stunden nach der Eingabe.** Die Suche nach der Ziffernreihe und die automatische Vierteldrehung aus 0.7.2 setzten aus, wenn die Eingabe des Zählerstands schon einige Stunden zurücklag. Sie arbeiten jetzt, solange der Stand höchstens 200 Schritte weitergelaufen sein kann.
- **Zurücksetzen nennt seinen Geltungsbereich.** Bei „App-Daten zurücksetzen“ und im Bestätigungsdialog steht jetzt, dass nur der gerade gewählte Zähler zurückgesetzt wird.
- *English:* Setup: remembered frames only count for the picture orientation they were found in. After a quarter turn or mirroring of the picture, a restarted setup could take an earlier remembered frame as its starting point although it lies in the wrong place of the turned picture, and then stuck to it. Frames from unturned pictures stay valid. Search with the entered reading also hours after the entry: the digit row search and the automatic quarter turn of 0.7.2 paused when the reading had been entered some hours before; they now work as long as the reading cannot have advanced by more than 200 steps. The reset section and its confirmation dialog now say that only the selected meter is reset.

## 0.7.2 – 05.12.2026

- **Wasserzähler: ein falsch gelesener Zeiger blockiert nichts mehr.** Eine einzelne Fehlablesung der Zeiger konnte den Sensor „Zählerstand genau“ auf einen zu hohen Wert setzen; alle richtigen Werte danach wurden als „niedriger als vorher“ verworfen. Jetzt gilt: Kleine Schritte nach vorn werden sofort übernommen. Ein großer Sprung oder ein niedrigerer Wert wartet auf die nächste Prüfung und wird übernommen, wenn diese daran anschließt. Außerdem legt die App Reihenfolge und Drehrichtung der Zifferblätter fest, sobald sie bekannt sind, statt sie bei jeder Prüfung neu zu suchen.
- **Selbsteinrichtung für Zählwerke ohne Nachkommastellen.** Zwei neue Hilfen, wenn der Zählerstand eingegeben wurde: (1) Findet die Suche in drei Bildern keine Spur des eingegebenen Stands, dreht die App das Bild selbst um 90° und sucht weiter, bis zu dreimal. Das hilft bei Kameras, die stark verdreht hängen. (2) An den gefundenen Stellen verschiebt und verändert die App eine Reihe gleich breiter Ziffernfelder, bis die gelesenen Ziffern dem eingegebenen Stand entsprechen. Dabei wird jede Ziffer wirklich gelesen, nichts aus der Eingabe ergänzt; die Reihe gilt erst, wenn sie den Stand auf zwei verschiedenen Bildern zeigt. Bisher an einem Wasserzähler erprobt; bei dunklen Bildern findet die Suche die Reihe noch nicht zuverlässig.
- *English:* Water meters: one misread pointer no longer blocks anything. A single wrong pointer reading could set the precise reading too high; every correct value after it was dropped as lower than before. Small steps forward are now taken at once. A large jump or a lower value waits for the next check and is taken when that check continues from it. The app also fixes the order and turning direction of the dials once known instead of searching them at every check. Setup of registers without decimals: two new aids when the reading has been entered. (1) When three pictures show no trace of the entered reading, the app turns the picture by 90° itself and searches on, up to three times; this helps with cameras mounted strongly turned. (2) At the places found, the app moves and resizes a row of equally wide digit cells until the digits read are the entered reading. Every digit is really read, nothing is filled in from the entry; the row only counts once it shows the reading on two different pictures. Tried on one water meter so far; with dark pictures the search does not find the row reliably yet.

## 0.7.1 – 05.12.2026

- **Zählwerke ohne Nachkommastellen werden wirklich gelesen.** Bei einem Zählwerk ohne Nachkommastellen (z. B. die Rollen eines Wasserzählers) konnte die App alle Ziffern aus dem bekannten Zählerstand ergänzen. Die Einrichtung hat dadurch eine leere Stelle im Bild als Zählwerk angenommen und den eingegebenen Startwert als gelesenen Stand gemeldet. Jetzt müssen bei solchen Zählwerken die letzten beiden Ziffern tatsächlich im Bild gelesen werden; nur führende Ziffern dürfen weiterhin aus dem bekannten Stand kommen. Zählwerke mit Nachkommastellen (z. B. Gaszähler) sind nicht betroffen.
- **Zeiger am Rand des Lichts.** Die roten Zeiger werden jetzt auch im dunkleren Randbereich des Bildes erkannt. Die App merkt sich die Plätze der gefundenen Zifferblätter: Fehlt später nur das feinste, wird der Stand mit einer Stelle weniger gemeldet; fehlt ein gröberes, bleibt der genaue Stand unverändert.
- *English:* Registers without decimals are really read. For a register without decimals (e.g. the rollers of a water meter) the app could fill in all digits from the known reading. The setup then accepted an empty place in the picture as the counter and reported the entered start value as the reading. Now the last two digits of such a register must actually be read from the picture; only leading digits may still come from the known reading. Registers with decimals (e.g. gas meters) are not affected. Pointers at the edge of the light: the red pointers are now also found in the darker rim of the picture. The app remembers the places of the dials it found: when only the finest one is missing later, the reading is reported with one digit less; when a coarser one is missing, the precise reading is left as it was.

## 0.7.0 – 05.12.2026

- **Mehrere Zähler in einer App.** Unter dem Seitenkopf steht jetzt eine Zeile mit einem Knopf je Zähler. Über „Zähler verwalten“ lässt sich ein weiterer Zähler anlegen, umbenennen oder wieder entfernen (bis zu vier). Jeder Zähler hat seine eigene Kamera, eigene Einstellungen, eigene Statistik und eigene Sensoren in Home Assistant; ein neuer Zähler beginnt mit dem Einrichtungsassistenten. Der erste Zähler bleibt unverändert: gleiche Sensoren, gleiche Daten. Die Sensoren weiterer Zähler tragen die Nummer im Namen (z. B. `sensor.rf1_z2_ocr_zaehlerstand`). Wird ein Zähler entfernt, bleiben seine Daten in einem umbenannten Ordner erhalten.
- **Wasserzähler: Zeiger für die Nachkommastellen.** Viele Wasserzähler zeigen ganze Kubikmeter auf Rollen und die Nachkommastellen auf kleinen Zifferblättern mit rotem Zeiger. Bei der Zählerart „Wasser“ sucht die App nach jeder erfolgreichen Prüfung die roten Zeiger im Bild, misst ihre Stellung und meldet zwei zusätzliche Sensoren: die Nachkommastellen aus den Zeigern und den Zählerstand einschließlich dieser Stellen. Einzurichten ist dafür nichts. Der Stand aus den Rollen bleibt wie bisher der Zählerstand der App; die Zeiger kommen dazu. Werden nicht alle Zeiger gefunden oder passt das Ergebnis nicht zum letzten Stand, bleibt der genaue Stand unverändert. Neu und bisher an wenigen Bildern erprobt.
- **Verbrauchssensoren passen zur Zählerart.** Bei einem Wasserzähler heißen die Verbrauchssensoren „Wasserverbrauch“ und sind in Home Assistant als Wasser eingeordnet, nicht mehr als Gas.
- *English:* Several meters in one app. A row with one button per meter now sits under the page header. “Manage meters” adds, renames or removes a further meter (up to four). Every meter has its own camera, settings, statistics and sensors in Home Assistant; a new meter starts with the setup assistant. The first meter is unchanged: same sensors, same data. Sensors of further meters carry the number in their name (e.g. `sensor.rf1_z2_ocr_zaehlerstand`). When a meter is removed, its data is kept in a renamed folder. Water meters: many show whole cubic metres on rollers and the decimals on small dials with a red pointer. With the meter kind “water” the app looks for the red pointers after every successful check, measures where they point and reports two extra sensors: the decimals from the pointers and the reading including them. Nothing has to be set up for it. The reading from the rollers stays the reading of the app; the pointers are added. When not all pointers are found or the result does not fit the last reading, the precise reading is left as it was. New and tried on few pictures so far. Consumption sensors now follow the kind of meter: for a water meter they are named water consumption and classed as water in Home Assistant instead of gas.

## 0.6.8 – 04.12.2026

- **Zusätzliche Leser jetzt für alle.** Was in 0.6.7 als Experiment kam, ist jetzt Standard: Bleibt bei einer Prüfung eine verglichene Ziffer unklar, lesen der Rollen-Leser und der Zeilen-Leser das Zählwerk zusätzlich. Ergänzt wird nur, wenn beide alle verglichenen Stellen gleich lesen, der Zeilen-Leser sich sicher ist und keiner einer sicher gelesenen Ziffer widerspricht; danach gelten dieselben Prüfungen wie für jede Ablesung (zweite Aufnahme, Durchflussgrenze). Am Testzähler mit flauem, schrägem Bild hat das viele unklare Prüfungen gerettet. Die Leser werden erst geladen, wenn eine Ziffer unklar bleibt. Abschaltbar unter *Einstellungen › Automatik im Hintergrund verbessern › Zusätzliche Leser für unklare Ziffern*; *Experimentelle Funktionen* müssen dafür nicht mehr an sein. Das Begradigen der Ziffernreihe bleibt vorerst im Schattenmodus. Beide Leser beruhen auf dem Projekt VisionState (Apache-2.0).
- *English:* Extra readers for everyone. What came as an experiment in 0.6.7 is now standard: when a compared digit stays unclear, the roller reader and the row reader read the counter as well. A digit is filled only when both read all compared positions alike, the row reader is sure and neither contradicts a digit read with certainty; the reading then passes the same checks as any other (second picture, flow limit). On the test meter with a dull, slanted picture this rescued many unclear checks. The readers are loaded only when a digit stays unclear. Can be switched off under *Settings › Improve automatic checks in the background › Extra readers for unclear digits*; experimental functions no longer need to be on. Straightening the digit row stays in shadow mode for now. Both readers are based on the VisionState project (Apache-2.0).

## 0.6.7 – 04.12.2026

- **Unklare Ziffern aus zwei weiteren Lesern ergänzen (Experiment, wirkt auf das Ergebnis).** Bleibt bei einer Prüfung eine verglichene Ziffer unklar, liest die App das Zählwerk zusätzlich mit dem Rollen-Leser und dem Zeilen-Leser. Nur wenn beide alle verglichenen Stellen gleich lesen, der Zeilen-Leser sich sicher ist und keiner einer sicher gelesenen Ziffer widerspricht, wird die unklare Stelle ergänzt. Der Stand durchläuft danach dieselben Prüfungen wie jeder andere (zweite Aufnahme, Durchflussgrenze). Gedacht für flaue oder schräge Kamerabilder, auf denen die Texterkennung einzelner Ziffern scheitert. Aus, bis es unter *Experimentelle Funktionen* gewählt wird; jede Ergänzung steht im Schattenmodus-Protokoll.
- *English:* Filling unclear digits from two more readers (experiment that affects the result). When a compared digit stays unclear, the app also reads the counter with the roller reader and the row reader. Only when both read all compared positions alike, the row reader is sure and neither contradicts a digit read with certainty is the unclear position filled. The reading then passes the same checks as any other (second picture, flow limit). Meant for dull or slanted camera pictures on which text recognition of single digits fails. Off until chosen under *Experimental functions*; every fill is written to the shadow mode log.

## 0.6.6 – 04.12.2026

- **Menü einheitlich.** Einstellungen und Werkzeuge sehen jetzt durchgehend gleich aus: Der Impulszähler und „Gaspreis und Kosten“ sind Listenzeilen wie die übrigen Einstellungen, die Werte von Kamera-Diagnose, Systemauslastung und „Kamera ausrichten“ stehen als Zeilen statt in Kacheln (lange Werte wurden dort mitten im Wort umbrochen), und die Hauptaktion jedes Bereichs hat die Akzentfarbe.
- **Gaspreis weiter oben.** „Gaspreis und Kosten“ steht in den Einstellungen jetzt direkt unter den Prüfregeln und nicht mehr unter dem Bildausschnitt.
- **Kamera ausrichten:** Nach „Fertig, Licht aus“ bleibt die Meldung stehen; ein noch laufender Bildabruf überschrieb sie mit „Live-Bild läuft“.
- *English:* One look for the whole menu: the pulse counter and “Gas price and costs” are list rows like the other settings, the values of camera diagnosis, system load and “Align the camera” are rows instead of tiles (long values broke in the middle of a word), and the main action of each section uses the accent colour. “Gas price and costs” now sits right below the check rules. Align the camera: the message after “Done, light off” stays; a picture still on its way used to overwrite it.

## 0.6.5 – 04.12.2026

- **Kamera ausrichten.** Unter *Werkzeuge › Kamera ausrichten* gibt es ein Live-Bild zum Aufhängen oder Nachrichten der Kamera: Das Licht bleibt an (bei der Zählerkamera über ihren Schalter „Blitz dauerhaft an“, sonst wird das Licht laufend neu eingeschaltet), das Bild erneuert sich alle zwei Sekunden, dazu stehen Schärfe, Helligkeit und Kontrast. Währenddessen pausieren die automatischen Prüfungen; wird die Seite geschlossen, endet der Modus nach kurzer Zeit von selbst und schaltet das Licht aus.
- **Assistent prüft den Zählerstand sofort.** Ein eingetragener Stand mit zu wenigen Nachkommastellen (etwa „10660,2“ bei zwei verglichenen Stellen) ging bisher durch alle Schritte und scheiterte erst beim Speichern auf einer kahlen Fehlerseite. Jetzt sagt der Schritt „Zählerstand ablesen“ gleich, wie viele Nachkommastellen fehlen.
- *English:* Aligning the camera: *Tools › Align the camera* shows a live picture for hanging up or adjusting the camera. The light stays on (through the meter camera's “permanent flash” switch, otherwise the light is switched on again and again), the picture refreshes every two seconds, with sharpness, brightness and contrast beside it. Automatic checks pause meanwhile; when the page is closed, the mode ends by itself shortly and switches the light off. The assistant checks the reading at once: a reading with too few decimals passed all steps and failed only on saving, on a bare error page; the step now says how many decimals are needed.

## 0.6.4 – 03.12.2026

- **Nicht verglichene Nachkommastellen werden nicht mehr angezeigt.** Wer nur bis zur zweiten Nachkommastelle vergleicht, sah in der Übersicht bei fast jeder Prüfung ein „?“ für die dritte Rolle („10659,95?“), weil sie meist zwischen zwei Ziffern steht. Gelesener Stand, Leseversuche und die Anzeige während der Prüfung zeigen jetzt nur noch die Stellen, die auch verglichen werden. Am Lesen und Prüfen ändert sich nichts.
- *English:* Decimals that are not compared are no longer shown. With two compared decimals the overview showed a “?” for the third roller on almost every check, because it usually stands between two digits. The read value, the reading attempts and the display during a check now show only the positions that are compared. Reading and checking are unchanged.

## 0.6.3 – 03.12.2026

- **Speichern-Knopf der Einstellungen bleibt sichtbar.** Unter *Einstellungen › Automatische Prüfung* stand der Knopf zum Speichern ganz am Ende des langen Formulars, mehrere Bildschirmlängen unter Feldern wie dem Prüfintervall. Er bleibt jetzt beim Scrollen am unteren Bildschirmrand stehen.
- **Speichern wird sichtbar bestätigt.** Nach jedem Speichern erscheint unten kurz eine grüne Meldung („✓ … gespeichert“). Bisher stand der Hinweis nur an einer Stelle der Seite, die oft außerhalb des sichtbaren Bereichs lag.
- *English:* The save button of the settings stays in view: under *Settings › Automatic checks* it sat at the very end of the long form, several screens below fields such as the check interval; it now sticks to the bottom of the screen while scrolling. Saving is confirmed visibly: after every save a short green message appears at the bottom; the note used to sit in a part of the page that was often out of view.

## 0.6.2 – 03.12.2026

- **Zwei weitere Leser im Schattenmodus (Experimente).** *Zeilen-Leser:* liest die ganze Ziffernreihe als eine Textzeile mit dem Modell PP-OCRv6 tiny, ohne die Stege zwischen den Rollen. *Begradigen:* misst aus den Ziffern selbst, wie schräg und perspektivisch verzerrt die Reihe im Bild liegt, entzerrt sie in einem Schritt und liest sie erneut (mit der bewährten Erkennung und, falls vorhanden, mit Rollen- und Zeilen-Leser). Beide lesen nur mit, wenn „Experimentelle Funktionen testen“ und das jeweilige Experiment gewählt sind und der Rechner Leistung frei hat; die Ergebnisse stehen im Schattenmodus-Protokoll und entscheiden nichts. Vorbild ist das Projekt VisionState (Apache-2.0, siehe SOURCES.md).
- *English:* Two more readers in shadow mode (experiments). *Row reader:* reads the whole digit row as one line of text with the PP-OCRv6 tiny model, without the dividers between the rollers. *Straightening:* measures from the digits themselves how slanted and distorted the row lies in the picture, undoes it in one step and reads the row again (with the established recognition and, where available, the roller and row readers). Both only read along when experimental functions and the experiment are switched on and the machine has spare capacity; results go to the shadow mode log and decide nothing. Modelled on the VisionState project (Apache-2.0, see SOURCES.md).

## 0.6.1 – 03.12.2026

- **Einrichtungsassistent neu: sechs kurze Schritte.** Kamera auswählen, Zähler beschreiben, Zählerstand ablesen, Ziffern finden, Gaspreis und Kosten, Fertig. Jeder Schritt beginnt mit einem Satz, was zu tun ist, und zeigt nur die Felder, die fast jeder braucht. Alles Weitere (Vergleichsgenauigkeit, Prüfplan, Korrekturen, Benachrichtigungsziele) liegt je Schritt unter „Erweitert“. An den Einstellungen selbst und ihren Werten ändert sich nichts.
- **Gaspreis sichtbar.** Arbeitspreis und Grundpreis haben im Assistenten einen eigenen Schritt, die Umrechnung in kWh steht direkt darunter. In den Einstellungen heißt der Bereich jetzt „Gaspreis und Kosten“, ist aufgeklappt und beginnt mit den Preisen.
- **Kameradiagnose mit Werten der Kamera.** Unter *Werkzeuge › Kameradiagnose* stehen jetzt auch das WLAN-Signal und der Grund des letzten Neustarts der Zählerkamera, in einfachen Worten bewertet (schwaches WLAN, Spannungseinbruch, Absturz; Einschalten und Software-Neustart sind normal). Die App findet beide Sensoren selbst am Gerät der Kamera in Home Assistant; fehlen sie, entfällt die Zeile.
- **Rollen-Leser im Schattenmodus (Experiment).** Ein zusätzlicher Leser bestimmt für jede Rolle, wie weit sie gedreht ist, und wertet alle Rollen gemeinsam aus – gedacht für halb gedrehte Rollen. Verfahren und Modell stammen aus dem Projekt VisionState (Apache-2.0, siehe SOURCES.md). Er liest nur mit, wenn „Experimentelle Funktionen testen“ und das Experiment gewählt sind und der Rechner Leistung frei hat; das Ergebnis steht im Schattenmodus-Protokoll neben dem der bewährten Prüfung und entscheidet nichts. Das App-Abbild wird dadurch größer; lässt sich die Laufzeit beim Bau nicht laden, fehlt nur dieser Leser.
- *English:* The setup assistant is new: six short steps (choose the camera, describe the meter, read the meter, find the digits, gas price and costs, done). Each step starts with one sentence on what to do and shows only the fields nearly everyone needs; everything else sits under “Advanced” in its step. Settings and their values are unchanged. The gas price is visible: work price and base price have a step of their own with the conversion to kWh right below, and the settings section is now called “Gas price and costs”, is open and starts with the prices. The camera diagnosis also shows the Wi-Fi signal and the reason of the last restart of the meter camera in plain words; the app finds both sensors itself on the camera's device in Home Assistant, and leaves the line out when they are missing. Roller reader in shadow mode (experiment): an additional reader measures how far each roller has turned and decodes all rollers together, meant for half-turned rollers. Method and model come from the VisionState project (Apache-2.0, see SOURCES.md). It only reads along when experimental functions and this experiment are switched on and the machine has spare capacity; its result goes to the shadow mode log and decides nothing. The app image grows; if the runtime cannot be fetched during the build, only this reader is missing.

## 0.6.0 – 03.12.2026

- **Digitale Anzeigen: „?“ statt falscher Ziffer.** Liegt ein Segment an der Grenze zwischen „an“ und „aus“ (halb verdeckt, überstrahlt) und ergäbe die Stelle je nach Lesart zwei verschiedene Ziffern, bleibt sie offen. Die Prüfung ergänzt offene Stellen wie bisher aus dem letzten bestätigten Stand, statt eine falsch gelesene Ziffer zu übernehmen. Eine durchgehende Linie (Rand der Anzeige) gilt nicht mehr als „1“.
- **Ziffernzeile wird zuverlässiger gefunden.** Lange gerade Linien (Displayrahmen) werden vor der Suche entfernt, damit Ziffern am Rand nicht mit dem Rahmen verschmelzen; eng stehende, zusammengewachsene Ziffern werden getrennt; Ober- und Unterkante der Ziffern werden abschnittsweise aus dem Bild bestimmt; jede Stelle darf etwas höher, tiefer oder kleiner sitzen (schräg gesehene Anzeige); große Zeilen werden vor Aufdrucken und Beschriftungen geprüft. Gemessen an 108 frei verfügbaren Fotos einer LCD-Zähleranzeige mit starker Spiegelung: vorher 20, jetzt 93 Bilder vollständig richtig, falsch gelesene Ziffern von 161 auf 22 (von 499).
- **Einrichtung für Digitalanzeigen ohne Rahmensuche.** Mit der Anzeigeart „digital“ wartet die Automatik nicht mehr auf die Selbsteinrichtung der Rollensuche: Die Prüfungen laufen sofort und finden die Ziffernzeile selbst. „Selbsteinrichtung starten“ verwirft die gemerkte Zeile und sucht sie mit der nächsten Prüfung neu; die Hintergrundsuchen der Rollenzähler (letzte Stelle) starten bei Digitalanzeigen nicht.
- *English:* Digital displays: “?” instead of a wrong digit. When a segment sits at the limit between lit and unlit (half hidden, glare) and the position would give two different digits, it stays open. The check fills open positions from the last confirmed reading as before, instead of taking a misread digit. A line running through the whole strip (edge of the display) no longer counts as “1”. The digit row is found more reliably: long straight lines (display frame) are removed before the search, digits grown together are split, top and bottom of the digits are measured section by section, each position may sit a little higher, lower or smaller, and large rows are tried before print and labels. Measured on 108 freely available photos of an LCD meter display with strong glare: 93 pictures fully correct instead of 20, misread digits down from 161 to 22 (of 499). Setup for digital displays without a frame search: with display type “digital” the automatic checks no longer wait for the roller self-setup; they run at once and find the digit row themselves. “Start self-setup” drops the remembered row and searches it again with the next check; the background searches for roller meters do not start for digital displays.

## 0.5.64 – 03.12.2026

- **Stromzähler: Impulse der LED zählen.** Neue Einstellung *Zählerart* (Gas, Wasser, Strom) in der Einrichtung; bei Strom melden die Zählerstand-Sensoren kWh als Energie. Der Impulszähler-Baustein der Firmware versteht jetzt auch ein Lichtsensor-Modul vor der blinkenden LED („Wirk“ / „imp/kWh“): Filter, Filterart und Polarität lassen sich in der Board-Datei einstellen (`impuls_filter: 20ms`, `impuls_filter_modus: EDGE` für die LED). Die App kennt die üblichen Impulsraten von 500 bis 10 000 Imp./kWh, lernt sie aus den Foto-Ablesungen oder nimmt den eingestellten Wert. Ein Zählerstand mit nur einer Nachkommastelle darf beim Abgleich eine Zehntel-Stelle hinter den Impulsen liegen, und die Meldung nennt die Einheit.
- *English:* Electricity meters: counting the LED pulses. New setting *meter type* (gas, water, electricity) in the setup; for electricity the reading sensors report kWh as energy. The firmware pulse counter package now also handles a light sensor module in front of the blinking LED (“imp/kWh”): filter, filter mode and polarity can be set in the board file (`impuls_filter: 20ms`, `impuls_filter_modus: EDGE` for the LED). The app knows the usual rates from 500 to 10,000 imp./kWh, learns them from the photo readings or uses the configured value. A reading with only one decimal may lag one tenth behind the pulses in the comparison, and the message names the unit.

## 0.5.63 – 03.12.2026

- **Digitale Zähler (LCD) lesen.** Mit der Anzeigeart „digital“ sucht die App das Ziffernfeld einer Digitalanzeige selbst (feine Striche gegen ihre Umgebung, Zeilen gleich hoher Zeichen, die Zeile mit den meisten lesbaren 7-Segment-Ziffern gewinnt), gleicht schräg stehende LCD-Ziffern aus und liest jede Ziffer aus ihren sieben Segmenten statt mit der Texterkennung, die solche Ziffern nicht lesen kann. Gilt für den Test mit eigenem Foto und die automatischen Prüfungen; die gefundene Zeile wird für die nächsten Bilder wiederverwendet. Bisher fand die App auf einem Stromzähler den Typenschild-Schriftzug statt der Anzeige. Im Test mit künstlichen Anzeigen (schräg, kontrastarm, verrauscht) wurden fast alle Ziffern richtig gelesen; auf einem echten Foto mit starker Spiegelung bleiben verdeckte Ziffern unklar.
- *English:* Reading digital meters (LCD). With display type “digital” the app finds the digit field of a digital display itself (thin strokes against their surroundings, rows of equally tall marks, the row with the most readable seven-segment digits wins), straightens slanted LCD digits and reads each digit from its seven segments instead of text recognition, which cannot read such digits. Applies to the own-photo test and the automatic checks; the found row is reused for the next pictures. Before, the app took the type plate lettering of an electricity meter for the display. In tests with synthetic displays (slanted, low contrast, noisy) almost all digits were read correctly; on a real photo with strong glare, hidden digits stay unclear.

## 0.5.62 – 03.12.2026

- **Optionaler Impulszähler (Reed-Kontakt).** Ein Reed-Kontakt am Magneten der letzten Rolle kann jetzt an den ESP der Zählerkamera: Die Firmware bringt den Baustein `common/impulszaehler.yaml` mit (in der Board-Datei einkommentieren, Pin wählen). In der App unter *Einstellungen → Impulszähler* den Sensor eintragen. Das Foto bleibt die Hauptquelle: Jede bestätigte Ablesung wird mit den Impulsen gegengeprüft, und zwischen den Fotos führt der neue Sensor `sensor.rf1_zaehlerstand_live` den Stand Impuls für Impuls fort (nie rückwärts). Den Wert je Impuls lernt die App aus den Ablesungen selbst oder er wird fest eingestellt; ein Neustart des ESP wird erkannt.
- *English:* Optional pulse counter (reed contact). A reed contact at the magnet of the last roller can now be wired to the ESP of the meter camera: the firmware includes `common/impulszaehler.yaml` (uncomment it in the board file and choose a pin). Enter the sensor in the app under *Settings → Pulse counter*. The photo stays the main source: every confirmed reading is checked against the pulses, and between photos the new sensor `sensor.rf1_zaehlerstand_live` carries the reading forward pulse by pulse (never backwards). The value per pulse is learned from the readings or set by hand; a restart of the ESP is detected.

## 0.5.61 – 30.11.2026

- **Einstellungen: Felder als Listenzeilen.** Die Felder unter *Bildquelle*, *Automatische Prüfung* (samt Fallback-Zählerstand) und *Benachrichtigungen* stehen jetzt als Zeilen in einer gemeinsamen Liste, wie von Smartphones gewohnt: hohe Zeilen mit feinen Trennlinien, Schalter als eigene Zeile. Auf breiten Bildschirmen steht die Beschriftung links und das Eingabefeld rechts, auf dem Handy untereinander. An den Einstellungen selbst ändert sich nichts. Übersicht, Einrichtungsassistent und manueller Test folgen.
- *English:* Settings: fields as list rows. The fields under *Image source*, *Automatic checks* (including the fallback reading) and *Notifications* are now rows of one grouped list, as on smartphones: tall rows with fine dividers, switches as rows of their own. On wide screens the label sits on the left and the input on the right, on phones they are stacked. The settings themselves are unchanged. Overview, setup assistant and manual test will follow.

## 0.5.60 – 29.11.2026

- **Bild nur vom Zählerfeld für das Dashboard.** Nach jeder automatischen Ablesung legt die App zusätzlich `/media/rf1/zaehlerfeld.jpg` ab: nur die Ziffern mit den farbigen Prüfrahmen, knapp um die Rahmen zugeschnitten – keine Seriennummer, nichts außerhalb des Zählerfelds. In Home Assistant lässt sich daraus mit der Integration „Local File“ eine Kamera-Entität machen, die sich mit jeder Ablesung aktualisiert.
- *English:* Picture of only the digit field for dashboards. After every automatic reading the app also stores `/media/rf1/zaehlerfeld.jpg`: only the digits with the coloured check frames, cut closely around the frames – no serial number, nothing outside the digit field. Home Assistant's "Local File" integration turns it into a camera entity that updates with every reading.

## 0.5.59 – 29.11.2026

- **Selbsteinrichtung liest unscharfe, blasse Kamerabilder ohne Vorwissen.** Auf einem flauen, leicht unscharfen Bild fand die Einrichtung das Zählwerk zwar sofort, las aber kaum eine Ziffer: Die Texterkennung scheitert an weichen, kontrastarmen Einzelziffern und las dabei vereinzelt sogar falsch (eine 9 als 4). Ohne gelernte Ziffernbilder – also bei einer neuen Installation oder nach dem vollständigen Reset – kam die Einrichtung so nicht zum Ziel.
  - Die Ziffernrahmen der Zählwerkssuche werden jetzt einzeln auf ihre Ziffer gezogen. Bisher lagen sie gleichmäßig verteilt und rutschten zur letzten Rolle hin bis zu einem Drittel neben die Ziffer.
  - Bleibt eine Ziffer unklar, liest die App alle Ziffernfelder zusätzlich als eine Zeile: die Felder mittig zugeschnitten, vergrößert und nebeneinander gesetzt, in drei Varianten. Nur wo alle Varianten übereinstimmen, füllt diese Zeile unklare Stellen; widerspricht sie einer einzeln gelesenen Ziffer, gilt diese Stelle als unklar statt geraten. 1 und 7 aus der Zeile zählen nur, wenn auch der Formvergleich sie bevorzugt.
  - Im Test mit vier echten Kamerabildern ohne Ziffernbibliothek: vorher kaum lesbar, jetzt alle Ziffern richtig oder als „?“ markiert, keine falsche Ziffer. Die Einrichtung bestätigte den Rahmen in unter einer Minute statt gar nicht.
- *English:* The self-setup reads blurred, washed-out camera pictures without prior knowledge. On such pictures the setup found the counter at once but read hardly a digit: text recognition fails on soft low-contrast single digits and occasionally misread them (a 9 as 4). Without learned digit images – a new installation or after the full reset – the setup could not finish. The digit frames of the counter search are now moved onto their digits one by one; they used to be spread evenly and drifted up to a third of a roller beside the digit. When a digit stays unclear, all digit cells are also read as one line (cut to their middle, enlarged, set side by side, three variants). Only where all variants agree does the line fill unclear places; where it contradicts a digit read on its own, that place becomes unclear instead of guessed. A 1 or 7 from the line counts only when the shape comparison prefers it too. Tested with four real camera pictures without a digit library: all digits correct or marked “?”, no wrong digit; the setup confirmed the frame in under a minute instead of not at all.

## 0.5.58 – 29.11.2026

- **Werkseinstellungen mit „Statistik behalten“ behalten die gelernten Ziffernbilder.** Die App lernt im Betrieb, wie die Ziffern deines Zählers aussehen, und liest damit auch dunkle oder unscharfe Rollen sicher. Bisher löschte auch der Reset mit „Statistik behalten“ diese Ziffernbibliothek; eine neue Einrichtung konnte danach Rollen nicht mehr lesen, die die Prüfungen vorher zuverlässig gelesen hatten. Wer „Statistik behalten“ wählt, behält denselben Zähler – jetzt auch dessen Ziffernbilder. Der vollständige Reset löscht weiterhin alles.
- *English:* A factory reset with “keep statistics” keeps the learned digit images. The app learns while running what the digits of your meter look like and reads dim or blurred rollers with them. The reset with “keep statistics” used to delete this digit library too, and a new setup could then no longer read rollers that the checks had read reliably before. Keeping the statistics means keeping the same meter – now including its digit images. The full reset still deletes everything.

## 0.5.57 – 29.11.2026

- **Kennzahlen zu jeder Prüfung.** Das Debug-Protokoll hält jetzt zu jeder Prüfung fest, was sie gekostet hat: Dauer, Rechenzeit, Zahl der Durchläufe der Texterkennung (und wie viele davon gleichzeitig liefen), Arbeitsspeicher der App und freier Arbeitsspeicher des Geräts. Unter *Werkzeuge › Systemauslastung* steht die letzte Prüfung in einer Zeile. Damit lässt sich belegen, wie viel Last die App erzeugt und ob Verbesserungen wirken. Am Lesen selbst ändert sich nichts.
- **Einstellungen und Werkzeuge als Listen.** Die Bereiche unter *Einstellungen* und *Werkzeuge* sind jetzt gruppierte Listen mit hohen Zeilen über die ganze Breite, wie von Smartphones gewohnt; der Pfeil rechts zeigt, ob ein Bereich offen ist. Auf Geräten mit Touch-Bedienung sind die Knöpfe unter *Werkzeuge zur Erkennung* größer und untereinander angeordnet. Weitere Seiten folgen.
- *English:* Figures for every check: the debug log now records what each check cost – duration, processor time, number of text recognition runs (and how many ran at once), memory of the app and free memory of the device. *Tools › System load* shows the last check in one line. Reading itself is unchanged. Settings and tools as lists: the sections under *Settings* and *Tools* are now grouped lists with tall full-width rows, as on smartphones; the arrow on the right shows whether a section is open. On touch devices the buttons under *Recognition tools* are larger and stacked. More pages will follow.

## 0.5.56 – 29.11.2026

- **Datum zur Version.** Neben der Versionsnummer steht jetzt, von wann die Version ist: unten in der App, in README, Anleitung und Roadmap. Im Changelog trägt jede Version ab 0.5.19 ihr Veröffentlichungsdatum.
- *English:* The version number now comes with its release date: at the bottom of the app, in the README, guide and roadmap. In the changelog every version from 0.5.19 on carries its release date.

## 0.5.55 – 29.11.2026

- **Eigenes Foto im manuellen Test.** Ein hochgeladenes Foto mit anderer Größe als die Kamerabilder (etwa ein Handyfoto vom ganzen Zähler) bekam bisher den gespeicherten Rahmen der Kamera übergestülpt und lieferte nur Fragezeichen. Jetzt sucht die App das Zählwerk im Foto selbst, schneidet es aus und vergrößert kleine Ziffern vor dem Lesen.
- **Kleine Zählwerke in großen Bildern.** Findet die normale Suche kein Zählwerk, sucht die Selbsteinrichtung das Bild zusätzlich in überlappenden Streifen mit doppelter Auflösung ab. So wird auch ein Zählwerk gefunden, das nur einen kleinen Teil des Bildes ausmacht (Hochkantfoto, weit entfernte Kamera).
- **Anleitung überarbeitet:** Kameralage (schräg, seitlich, auf dem Kopf), Selbstreparatur, eigenes Foto im manuellen Test, aktuelle Liste der Experimente und das Schattenmodus-Protokoll; interner Arbeitsplan aus der Anleitung entfernt; Testhinweis im README auf die ESPHome-Zählerkamera aktualisiert.
- **Grenze:** Stark komprimierte Fotos (etwa aus einem Messenger) können einzelne Ziffern verfälschen, zum Beispiel eine „6“ als „0“. Am besten das Foto in voller Auflösung verwenden.
- *English:* Own photo in the manual test: an uploaded picture of another size than the camera pictures (e.g. a phone photo of the whole meter) used to get the camera's saved frame and returned only question marks; the app now searches the counter in the photo, cuts it out and enlarges small digits before reading. Small counters in large pictures: when the normal search finds nothing, automatic setup also searches the picture in overlapping bands at twice the resolution. Documentation revised: camera position, self-repair, own photo in the manual test, current list of experiments and the shadow mode log; internal work plan removed from the guide. Limit: strongly compressed photos (e.g. from a messenger) can falsify single digits, such as a "6" read as "0"; use the photo in full resolution.

## 0.5.54 – 28.11.2026

- **Selbstreparatur findet den neuen Rahmen schneller.** Passt der gespeicherte Rahmen nicht mehr (etwa weil sich die Kamera um ein paar Pixel gesetzt hat), prüft die Reparatur jetzt zuerst den Rahmen, den beide Leseprofile gleich lesen. Bisher kam der größere, alte Rahmen zuerst: Seine Winkelvarianten verbrauchten die Zeit jedes Bildes, und der neu gefundene Rahmen wurde nicht mehr gezählt. So konnte eine Reparatur mehrmals hintereinander scheitern, obwohl sie den richtigen Rahmen schon gelesen hatte.
- **Reparatur darf zu Ende bestätigen.** Hat die Reparatur einen ersten Treffer, bekommt sie einmalig 15 weitere Versuche und 5 Minuten, um ihn zu bestätigen. Bisher endete sie oft direkt nach dem ersten Treffer und begann zwei Stunden später wieder von vorn.
- **Schattenmodus „Stillstand“:** Eine Rolle gilt jetzt auch dann als bewegt, wenn sie sich deutlich stärker verändert hat als die übrigen Rollen desselben Bildpaars. Die feste Schwelle hatte bewegte Zählwerke meist als stehend gemeldet. Weiterhin nur Protokoll, es wird nichts daraus entschieden.
- *English:* The automatic repair finds the new frame faster: when the saved frame no longer fits (for example after the camera settled by a few pixels), the repair first takes the frame both read profiles read alike. Before, the larger old frame came first; its angle variants used up the time of every picture and the frame found anew was no longer counted, so a repair could fail several times although it had already read the right frame. A repair with a first hit gets 15 more attempts and 5 minutes once to finish confirming it. Shadow mode “standstill”: a roller also counts as moved when it changed clearly more than the other rollers of the same pair of pictures; the fixed threshold reported most moving counters as stationary. Still log only.

## 0.5.53 – 26.11.2026

- **Selbsteinrichtung in jeder Lage der Kamera.** Die Selbsteinrichtung sucht die Ziffernreihe jetzt von mehreren Startwinkeln aus und richtet sie nach der gemessenen Neigung fein aus. Ein Zählwerk, das etwa 30° schräg im Bild steht, wurde bisher trotz der erweiterten Suche oft nicht oder um ein bis zwei Rollen verschoben gefunden.
- **Farbe der Nachkommarollen als Lagehinweis.** Der Farbwechsel zwischen den ganzen und den (meist roten) Nachkommarollen zeigt ohne Ablesen, wo das Zählwerk liegt. Ein Rahmen, der eine oder zwei Rollen daneben sitzt, wird zurechtgerückt oder verworfen; sitzen die farbigen Rollen links, steht das Zählwerk auf dem Kopf und der Rahmen wird gleich um 180° gedreht vorgeschlagen. In Graustufenbildern fehlt dieser Hinweis, dort hilft der Rand des Zählwerkfensters.
- **Seitlich montierte Zähler.** Für die Suche in hochkant gedrehten Bildern wurde das Bild bisher so stark verkleinert, dass die Ziffern unter die Mindestgröße fielen. Hochkant-Bilder behalten jetzt den Maßstab von Querformat-Bildern.
- **Dunkle erste Rollen.** Liest eines der beiden Leseprofile eine vordere Stelle nicht, die sich seit dem letzten bestätigten Stand nicht geändert haben kann, wird sie aus diesem Stand übernommen. Bisher blieb ein richtig sitzender Rahmen so Bild für Bild unbestätigt. Liest ein Profil dort eine andere Ziffer, gilt das weiter als Widerspruch.
- **Bekannte Grenze:** Ein Negativbild der Kamera (Bildeffekt „Negativ“) erkennt die Selbsteinrichtung nicht. Bitte den Effekt an der Kamera ausschalten. Graustufen funktionieren.
- *English:* The self-setup works in every position of the camera: it now searches the row of digits from several start angles and levels it by the measured tilt; a counter about 30° askew was often not found, or found one or two rollers off. The colour change between the whole and the (usually red) decimal rollers shows where the counter lies without reading it: a frame one or two rollers beside it is moved or dropped, and with the coloured rollers on the left the counter stands upside down and the frame is proposed turned by 180°. Grey pictures lack this cue; there the edge of the counter window helps. Meters mounted sideways: portrait pictures keep the scale of landscape ones in the search; before, their digits fell below the minimum size. Dim leading rollers: a leading digit that one of the two read profiles cannot read, and that cannot have changed since the last confirmed reading, is taken from that reading; a profile reading another digit there still counts as a contradiction. Known limit: a negative camera picture (image effect “negative”) is not recognised by the self-setup; please switch the effect off. Greyscale works.

## 0.5.52 – 26.11.2026

- **Selbsteinrichtung findet auch stark schräge Zählwerke.** Hängt die Kamera so, dass das Zählwerk 21° bis 69° schräg im Bild steht (etwa 30°), fand die Selbsteinrichtung es bisher nie: Sie suchte nur bis 20° Neigung und daneben in rechten Winkeln. Sie misst und sucht jetzt bis 45° Neigung, zusammen mit den rechten Winkeln ist damit jede Lage abgedeckt.
- **Markiertes Ziffernfeld mit Neigung.** Wer das Ziffernfeld von Hand markiert, bekommt jetzt auch innerhalb der Markierung die gemessene Neigung. Bisher suchte die App dort nur fast gerade und landete bei einem schrägen Zählwerk auf den geraden Zeilen der Seriennummer.
- *English:* The self-setup also finds counters hanging far askew: with the counter 21° to 69° askew in the picture (e.g. 30°), the self-setup never found it, because it searched only up to 20° tilt plus right angles. It now measures and searches up to 45° tilt, which together with the right angles covers every position. A digit field marked by hand now gets the measured tilt inside the marking as well; before, the app searched it almost level only and settled on the straight lines of the serial number when the counter hung askew.

## 0.5.51 – 26.11.2026

- **Breite Bildschirme nutzen.** Ab etwa 1400 Pixel Breite (Full HD) stehen Übersicht, Werkzeuge und Einstellungen in zwei Spalten: Zählerstand, Status und Verbrauch links, die Bilder der Prüfung und der Selbsteinrichtung rechts; unter Werkzeuge links die Werkzeuge, rechts der manuelle Test. Die Seiten sind dadurch nur noch etwa halb so lang. Auf Handy und Tablet bleibt alles wie bisher.
- **Einrichtungsassistent behält die Selbsteinrichtung.** Wer den Assistenten nach einer erfolgreichen Selbsteinrichtung noch einmal durchging, sah „Manuell einrichten“ vorausgewählt, weil die gefundenen Rahmen intern als feste Rahmen gespeichert werden. Jetzt steht dort wieder „Automatische Selbsteinrichtung (empfohlen)“. Speichern behält die gefundenen Rahmen, solange Bildquelle und Ziffernzahl gleich bleiben; eine neue Selbsteinrichtung startest du wie bisher mit „Selbsteinrichtung starten“ in den Einstellungen.
- **Firmware-Installer unter Werkzeuge.** Unter Werkzeuge › Zählerkamera-Firmware öffnet ein Knopf den Installer, auch um bei einer schon geflashten Kamera das WLAN neu einzutragen.
- **Installer-Seite: WLAN einrichten ohne neu zu flashen.** Ein eigener Knopf „WLAN einrichten“ verbindet sich mit einer schon geflashten Zählerkamera und trägt das WLAN ein. Nach der Installation wartet der Installer jetzt bis zu 30 Sekunden auf die Kamera, bevor er die WLAN-Abfrage auslässt; die Seite sagt, dass der erste Start etwas dauert. Neue Hilfe „Nach der Installation kommt keine WLAN-Abfrage“.
- *English:* Wide screens are used: from about 1400 pixels width (Full HD), overview, tools and settings show two columns – reading, status and consumption on the left, the pictures of the check and the self-setup on the right; under tools the tools on the left and the manual test on the right. Pages are about half as long; phones and tablets stay as before. The setup wizard keeps the self-setup: after a successful self-setup, walking through the wizard again showed “Set up manually”, because the frames found are stored as fixed frames internally. It now shows “Automatic setup (recommended)” again, and saving keeps the frames as long as image source and number of digits stay the same; a new self-setup starts with “Start self-setup” in the settings as before. The firmware installer is now also under Tools › Meter camera firmware, also to enter the Wi-Fi again on a camera that is already flashed. Installer page: a separate “Set up Wi-Fi” button connects to an already flashed meter camera and enters the Wi-Fi without flashing again. After an installation the installer now waits up to 30 seconds for the camera before it skips the Wi-Fi prompt, and the page says that the first start takes a moment. New help entry “No Wi-Fi prompt after the installation”.

## 0.5.50 – 26.11.2026

- **Keine Nachprüfung mehr für eine drehende Rolle.** Solange Gas fließt, steht die letzte verglichene Rolle fast immer zwischen zwei Ziffern. Bisher las die App sie bei jeder Prüfung bis zu 25 Sekunden lang nach, verschob dafür probeweise ihren Rahmen und meldete nach drei solchen Prüfungen „Rahmen der letzten Stelle sitzt daneben“. Jetzt erkennt sie am laufenden Verbrauch, dass sich die Rolle dreht: Die Prüfung wird sofort mit einer Nachkommastelle weniger bestätigt, ohne Nachprüfung, ohne Nacharbeit im Hintergrund und ohne den Hinweis auf den Rahmen. Steht der Zähler still und bleibt die Stelle trotzdem unklar, prüft die App wie bisher nach.
- *English:* No more re-check for a turning roller: while gas flows, the last compared roller is between two digits most of the time. The app used to re-read it for up to 25 seconds on every check, moved its frame for trials and reported “Frame of the last digit is off” after three such checks. It now sees from the running consumption that the roller is turning: the check is confirmed one decimal coarser at once, without a re-check, without background work and without the frame notice. When the meter stands still and the digit stays unclear, the app re-checks as before.

## 0.5.49 – 26.11.2026

- **Keine Sprünge durch falsch gelesene Ziffern mehr.** Wurde eine Ziffer auf zwei Bildern hintereinander gleich falsch gelesen (etwa eine 1 als 7), galt der Stand bisher als bestätigt und der Zähler sprang um mehrere Zehntel nach oben; die richtigen Werte danach wurden verworfen, bis der echte Stand aufgeholt hatte. Die App prüft jetzt jeden Stand ohne Vergleichswert gegen den Durchfluss, den dein Zähler in den letzten Tagen wirklich erreicht hat (doppelter üblicher Tageshöchstwert, mindestens 1,5 m³/h). Ein größerer Sprung wird nicht übernommen; die App wartet auf die nächste Ablesung. Solange noch zu wenige Ablesungen vorliegen, gilt wie bisher der eingestellte Höchstdurchfluss.
- **Manueller Test mit eigenem Bild funktioniert wieder.** Ein hochgeladenes Bild wird jetzt wirklich für den ganzen Test verwendet. Bisher holte die App bei einer Kamera als Bildquelle ab dem zweiten Leseversuch wieder ein frisches Kamerabild, und unter „Originalbild zum Ablesen“ stand danach das Kamerabild statt des eigenen Bilds. Handyfotos waren außerdem meist zu groß und wurden abgelehnt; große Fotos verkleinert die App jetzt vor dem Hochladen von selbst.
- **Zähler-Demo zeigt das Bild sofort.** Während die Demo ein Bild prüft, sind das Bild und die Schritte der Prüfung direkt zu sehen; das Ergebnis und die gelesenen Ziffern kommen dazu, sobald die Prüfung fertig ist.
- *English:* No more jumps from misread digits: a digit read wrong the same way on two pictures in a row (a 1 as a 7, for example) used to count as confirmed, the reading jumped up by several tenths and the correct values afterwards were discarded until the real reading had caught up. Every reading without a comparison value is now checked against the flow your meter really reached in the last days (twice the usual daily peak, at least 1.5 m³/h); a larger jump is not taken over and the app waits for the next reading. Until enough readings exist, the configured maximum flow applies as before. The manual test with your own image works again: an uploaded image is now used for the whole test. With a camera as image source the app used to fetch a fresh camera picture from the second read attempt on, and “Original image for reading” then showed the camera picture instead of yours. Phone photos were usually too large and were rejected; the app now makes large photos smaller on its own before the upload. The meter demo shows the picture at once: while a demo picture is checked, the picture and the steps of the check are visible right away, and the result and the digits read follow when the check is done.

## 0.5.47 – 26.11.2026

- **Weniger Last für Home Assistant.** Die App schickt ihre Sensoren nur noch an Home Assistant, wenn sich etwas geändert hat; unveränderte Werte gehen höchstens alle 30 Minuten erneut hinaus, damit sie auch einen Neustart von Home Assistant überstehen. Antwortet Home Assistant nicht, wartet die App mit dem nächsten Versuch schrittweise länger (30 Sekunden bis 5 Minuten), statt einen startenden oder überlasteten Home Assistant sofort wieder zu belasten.
- **Lesen schont den Rechner.** Die Ziffern werden höchstens zu dritt gleichzeitig gelesen und immer mit einem Prozessorkern weniger, als der Rechner hat; bei hoher Auslastung oder knappem Arbeitsspeicher nacheinander. Jeder Leseprozess nutzt nur noch einen Thread, und die App läuft mit niedrigerer Priorität als Home Assistant.
- **Die Oberfläche fragt seltener nach.** Geöffnete Seiten fragen den Stand nur noch während einer Einrichtung oder Prüfung jede Sekunde ab, sonst alle 5 Sekunden; ein verdeckter Tab oder eine geschlossene Seitenleiste fragt gar nicht mehr.
- **Sauberes Beenden.** Beim Stoppen oder Aktualisieren endet die App sofort und geordnet, statt bis zum harten Abbruch zu warten.
- **Systemstatus mit mehr Kennzahlen.** Der Systemstatus nennt jetzt auch, wie viele Zustände die App an Home Assistant geschickt oder als unverändert ausgelassen hat, sowie Threads und offene Dateien der App.
- *English:* Less load on Home Assistant: the app sends its sensors only when something changed (unchanged values at most every 30 minutes, so they survive a restart of Home Assistant) and waits longer step by step (30 seconds up to 5 minutes) when Home Assistant does not answer. Reading digits spares the machine: at most three reads at a time and always one CPU core fewer than the machine has, one after another under high load or low memory; every OCR process uses one thread, and the app runs with a lower priority than Home Assistant. Open pages poll every second only during a setup or check, otherwise every 5 seconds, and not at all while hidden. The app stops cleanly at once when it is stopped or updated. The system status also shows the state writes sent and skipped, threads and open files.

## 0.5.46 – 23.11.2026

- **Tages-, Monats- und Jahresverbrauch samt Kosten direkt aus der App.** Die App liefert jetzt den Verbrauch für heute, diesen Monat und dieses Jahr als eigene Sensoren, in m³ und – mit eingetragenen Umrechnungswerten – in kWh. Unter „Verbrauch auch in kWh“ lassen sich zusätzlich Arbeitspreis (Cent/kWh) und Grundpreis (€/Jahr) von der Gasabrechnung eintragen. Dann rechnet die App auch die Gaskosten aus: kWh mal Arbeitspreis plus der anteilige Grundpreis für die bisherigen Tage. Die Werte beginnen um Mitternacht und zum Monats- und Jahreswechsel von selbst neu, Hilfsmittel wie Verbrauchszähler in Home Assistant braucht es dafür nicht mehr. Die Übersicht zeigt Monat und Jahr unter „Verbrauch“. Beim ersten Start zählt die App rückwirkend, soweit ihre Verbrauchsstatistik reicht (etwa eine Woche); ein früherer Monats- oder Jahresbeginn ist als „seit Beginn der Zählung“ gekennzeichnet.
- *English:* Daily, monthly and yearly consumption including costs directly from the app: new sensors for today, this month and this year in m³ and, once the conversion values are set, in kWh. Below “Consumption in kWh too” you can also enter the energy price (cents/kWh) and the standing charge (€/year) from your gas bill; the app then works out the gas costs (kWh × energy price plus the share of the standing charge for the days so far). The values start again on their own at midnight and at the change of month and year, so no utility meter helpers are needed in Home Assistant. The overview shows month and year below “Consumption”. On the first start the app counts back as far as its consumption statistics reach (about a week); an earlier start of the month or year is marked “since the app started counting”.

## 0.5.45 – 23.11.2026

- **Alle Schattenverfahren einzeln wählbar.** Unter „Experimentelle Funktionen (Schattenbetrieb)“ stehen jetzt neben den beiden Experimenten auch die vier Verfahren, die ins Schattenmodus-Protokoll schreiben: unklare Nachkommastellen schätzen, Stillstand per Bildvergleich erkennen, Ausrichtung des Kamerabilds erkennen und Rahmen nach Feldern mit Ziffer vorsortieren. Jedes lässt sich auf „Aus“ oder „Schattenmodus“ stellen. Die vier sind wie bisher an, sobald experimentelle Funktionen eingeschaltet sind. Bisher liefen sie nur mit dem Hauptschalter und tauchten in der Auswahl gar nicht auf.
- *English:* All shadow procedures can be chosen one by one: below “Experimental functions (shadow mode)” the four procedures that write the shadow mode log now appear next to the two experiments (estimate unclear decimals, detect standstill by picture comparison, detect the orientation of the camera picture, presort frames by fields with a digit), each set to “Off” or “Shadow mode”. As before they are on as soon as experimental functions are switched on; until now they only followed the main switch and did not appear in the choice at all.

## 0.5.44 – 23.11.2026

- **Kamera-Diagnose zählt richtig.** Das erste Bild einer Gegenprüfung, das noch auf die zweite Aufnahme wartet, zählt nicht mehr als fehlgeschlagene Prüfung. Es hat noch kein Ergebnis. Die Erfolgsquote in der Diagnose war dadurch zu niedrig.
- *English:* The camera diagnosis counts correctly: the first picture of a cross-check that still waits for the second one no longer counts as a failed check, as it has no result yet. The success rate in the diagnosis was too low because of it.

## 0.5.43 – 23.11.2026

- **Stillstand im Schattenmodus vergleichbar.** Der Stillstand per Bildvergleich wird jetzt mit den Stellen verglichen, die beide Prüfungen gelesen haben. Dafür müssen die vollen Kubikmeter und mindestens eine Nachkommastelle gelesen sein. Bisher zählte kein Eintrag, weil bei zwei verglichenen Nachkommastellen die dritte nie gelesen wird.
- **Kamera-Diagnose nennt eine niedrige Erfolgsquote.** Waren in den letzten 24 Stunden weniger als die Hälfte der Prüfungen erfolgreich, steht das jetzt mit Zahlen bei den Hinweisen, samt Verweis auf die Leseversuche.
- *English:* Standstill in shadow mode can be compared now: the picture comparison is checked against the digits both checks read (whole cubic metres and at least one decimal); before, no entry counted because with two compared decimals the third one is never read. The camera diagnosis names a low success rate: when fewer than half of the checks of the last 24 hours succeeded, the hints say so with numbers and point to the reading attempts.

## 0.5.42 – 23.11.2026

- **Kamera-Diagnose.** Unter den Werkzeugen steht jetzt „Kamera-Diagnose“. Sie zeigt, wie gut das Bild der letzten Prüfung zum Lesen taugt: Größe und Zeit des Bildes sowie Helligkeit, Kontrast und Schärfe des Zählwerks. Dazu kommt, wie viele Prüfungen in den letzten 24 Stunden liefen, wie viele davon erfolgreich waren und wie oft die Bildquelle kein neues Bild lieferte. Darüber stehen klare Hinweise, etwa „Zählwerk sehr dunkel: Licht oder Belichtung der Kamera prüfen“ oder „Keine Auffälligkeiten“. Die App holt dafür kein neues Bild und schaltet kein Licht.
- *English:* Camera diagnosis: below the tools, “Camera diagnosis” shows how well the picture of the last check can be read (size and time of the picture, brightness, contrast and sharpness of the counter), how many checks ran in the last 24 hours, how many succeeded and how often the image source delivered no new picture – with plain hints on top such as “Counter very dark: check the light or the exposure of the camera” or “Nothing unusual”. The app fetches no new picture for this and switches no light.

## 0.5.41 – 23.11.2026

- **Vorsortierung der Rahmen im Schattenmodus.** Die Einrichtung probiert auf jedem Bild mehrere mögliche Rahmen nacheinander aus, und jedes Lesen kostet einige Sekunden. Jetzt zählt die App zur Probe vor dem Lesen, wie viele Ziffernfelder eines Rahmens überhaupt ein Zeichen zeigen. Im Schattenmodus-Protokoll steht dann, an welcher Stelle der gefundene Rahmen geprüft wurde und an welcher er stünde, wenn die Rahmen mit den meisten gefüllten Feldern zuerst drankämen. Die Reihenfolge der Einrichtung ändert sich dadurch noch nicht. Das läuft nur mit „Experimentelle Funktionen testen“.
- *English:* Presorting the frames in shadow mode: the setup tries several possible frames per picture one after another, and each reading costs seconds. On trial, the app now counts before reading how many digit fields of a frame show a character at all; the shadow mode log shows at which place the found frame was tested and where it would be if frames with the most filled fields came first. The order of the setup does not change yet. Runs only with “Test experimental functions”.

## 0.5.40 – 23.11.2026

- **Farbige Leseversuche.** In der Tabelle der Leseversuche ist jetzt zu sehen, was je Versuch zählte. Grüne Ziffern gehen in den Stand ein. Rote, durchgestrichene Ziffern wurden verworfen, weil die anderen Versuche etwas anderes lasen. Blasse Stellen wurden nicht gelesen. Die Ergebniszeile zeigt den Stand wie auf dem Zählwerk: volle Kubikmeter auf dunklen, Nachkommastellen auf roten Rollen. Der Rahmen jeder Rolle ist grün, wenn alle Versuche übereinstimmen, gelb, wenn sie schwankten, und rot, wenn die Stelle unklar blieb.
- *English:* Coloured reading attempts: the table of reading attempts now shows what counted per attempt – green digits count for the reading, red struck-through digits were rejected because the other attempts read something else, faint positions were not read. The result row shows the reading like the counter (whole cubic metres on dark rollers, decimals on red ones), each roller framed green when all attempts agreed, yellow when they varied and red when the position stayed unclear.

## 0.5.39 – 23.11.2026

- **Protokoll für den Support teilen.** Unter „Debug-Protokoll“ steht jetzt „Für den Support herunterladen“ mit Wahl des Zeitraums: letzte Stunde, 6 Stunden, 24 Stunden, 3 Tage oder alles. Die Datei enthält Zählerstände, Uhrzeiten und Leseergebnisse der Prüfungen. Gerätenamen, Namen und Adressen der Bildquelle, Netzwerk- und E-Mail-Adressen und alles, was nach einem Schlüssel aussieht, ersetzt die App vorher selbst. So lässt sich das Protokoll öffentlich an eine Fehlermeldung hängen, ohne selbst etwas zu schwärzen. Das Fehlerformular verweist darauf.
- *English:* Share the log with the support: below “Debug log”, “Download for the support” takes a period (last hour, 6 hours, 24 hours, 3 days or everything). The file holds meter readings, times and reading results of the checks; device names, names and addresses of the image source, network and e-mail addresses and anything that looks like a key are replaced by the app first, so the log can be attached to a public bug report without blacking out anything. The bug report form points to it.

## 0.5.38 – 23.11.2026

- **Countdown bei verdeckter Stelle.** Die Karte „Ziffer verdeckt“ zeigt jetzt, wie lange die App noch auf den eingetragenen Zählerstand wartet. Danach setzt sie die verdeckte Nachkommastelle selbst ein: eine 0 oder die kleinste Ziffer, mit der der Stand nicht unter den letzten bekannten fällt. Alle anderen Stellen werden weiter gelesen, volle Kubikmeter nie geschätzt. Die Prüfung dafür kommt direkt nach Ablauf der Zeit und nicht erst mit der nächsten planmäßigen Prüfung.
- *English:* Countdown for a hidden digit: the “Digit hidden” card now shows how long the app still waits for an entered reading; then it fills the hidden decimal itself with a 0, or with the smallest digit that keeps the reading from falling below the last known one. All other digits are still read and whole cubic metres are never estimated. The check that does it comes right when the time is up, not only with the next scheduled check.

## 0.5.37 – 23.11.2026

- **Ausrichtung des Kamerabilds im Schattenmodus.** Nach jeder gespeicherten Einrichtung prüft die App zur Probe, ob das Bild richtig gedreht und gespiegelt ist. Dazu nutzt sie zwei Hinweise: die Beschriftung auf dem Zähler, deren Leserichtung die Texterkennung bestimmt, auch gespiegelt, und die roten Nachkommarollen vieler Gaszähler, die aufrecht rechts liegen. Das Ergebnis steht im Schattenmodus-Protokoll neben der gespeicherten Drehung. Die App ändert dabei nichts. Das läuft nur mit „Experimentelle Funktionen testen“.
- *English:* Orientation of the camera picture in shadow mode: after every saved setup the app checks on trial whether the picture is turned and mirrored correctly, from the labels on the meter (the text recognition tells their reading direction, also mirrored) and from the red decimal rollers of many gas meters, which sit on the right when upright. The result goes to the shadow mode log next to the saved rotation; nothing is changed. Runs only with “Test experimental functions”.

## 0.5.36 – 23.11.2026

- **Eigenes Schattenmodus-Protokoll.** Neue Verfahren, die nur zur Probe mitlaufen, schreiben jetzt in ein eigenes Protokoll statt ins Debug-Protokoll. Jeder Eintrag zeigt, was das Verfahren gefunden hat, was die bewährte Prüfung mit demselben Bild ergab und ob beides zusammenpasst. Unter „Schattenmodus-Protokoll“ steht für jedes Verfahren, wie oft es lief und wie oft es passte oder abwich. Das Protokoll lässt sich herunterladen.
- **Nur mit „Experimentelle Funktionen testen“.** Die Schätzung unklarer Nachkommastellen und der Stillstand per Bildvergleich laufen jetzt nur noch, wenn der Schalter an ist, so wie die Experimente schon bisher. Ist er aus, laufen sie nicht mit, erzeugen keine Last und schreiben nichts.
- *English:* Own shadow mode log: methods that only run on trial now write to their own log instead of the debug log. Each entry shows what the method found, what the established check gave for the same picture and whether both agree; “Shadow mode log” lists per method how often it ran, matched or differed, and the log can be downloaded. The estimate of unclear decimals and the standstill comparison now run only with “Test experimental functions” switched on, like the experiments before; with the switch off they do not run, cause no load and write nothing.

## 0.5.35 – 23.11.2026

- **Die Richtung des Zählwerks entscheidet die freie Lesung.** Hängt ein Zähler seitlich, liefert derselbe Rahmen um 180° verdreht oft trotzdem einen passenden Stand. Beim Lesen ergänzt die App unklare volle Kubikmeter aus dem bekannten Stand. So las auch das kopfstehende Bild die richtigen vollen Kubikmeter, und nur die Nachkommastellen waren Unsinn. Der Vergleich mit dem letzten Stand behielt dann den falschen Rahmen. Jetzt liest die Einrichtung einen Rahmen und denselben Rahmen andersherum zusätzlich ohne diese Ergänzung. Es gewinnt die Richtung, deren Ziffern klar besser zum Zähler passen, auch wenn ein Rahmen eine Ziffer versetzt sitzt. Das gilt auch für einen schon bekannten Rahmen und für den ersten Teiltreffer.
- **Kein Stand unter dem zuletzt gelesenen.** Bleibt die Richtung so offen, nimmt die Einrichtung keinen Rahmen, der deutlich weniger liest als der Stand, den die Kamera zuletzt gelesen hat. Beim 180°-Vergleich gilt so ein Stand auch nicht mehr als der nähere. Bisher gewann der niedrigere, falsche Stand, weil er näher am letzten gebuchten Stand lag.
- **Fehlerprotokoll:** Pro Einrichtungsbild steht dort, was beide Richtungen frei gelesen haben und wie gut das zum Zähler passt. Die Liste der verworfenen Rahmen nennt den neuen Grund „liest weniger als der zuletzt gelesene Stand“.
- *English:* The direction of the counter follows the free reading: on a meter hanging sideways, the same frame turned by 180° often still gave a fitting reading, because the app completes unclear whole cubic metres from the known reading; the picture upside down read the right whole cubic metres with garbage decimals, and the comparison with the last reading kept the wrong frame. The setup now also reads a frame and the same frame the other way round without that completion, and the direction whose digits clearly fit the meter better wins, even with a frame one roller off – also for a frame known before and for the first partial hit. When the direction stays open, the setup takes no frame that reads clearly less than the reading the camera saw last, and such a reading no longer counts as the closer one in the 180° comparison (before, the lower wrong reading won because it lay closer to the last booked reading). The debug log shows per setup picture what both directions read freely and how well it fits; the list of rejected frames names the new reason “reads less than the last reading seen”.

## 0.5.34 – 23.11.2026

- **Kamerabild in 90°-Schritten drehen.** Unter dem geprüften Ausschnitt stehen jetzt „↺ Bild 90° nach links drehen“ und „↻ Bild 90° nach rechts drehen“. Sie ersetzen den Knopf „Um 180° drehen“, denn zwei Klicks ergeben 180°. Wie beim Spiegeln dreht die App ab dann jedes Kamerabild so, auch bei den Prüfungen danach, und die Einrichtung sucht das Zählwerk neu. Ein seitlich hängender Zähler liegt so waagerecht und wird mit der normalen Suche gefunden. Unter den Knöpfen steht, wie das Kamerabild gerade gedreht oder gespiegelt ist.
- *English:* Turn the camera picture in quarter turns: below the tested cut-out, “Turn the picture 90° left” and “… right” replace the 180° button (two clicks make 180°). Like mirroring, every camera picture is turned that way from then on, also for the later checks, and the setup searches the counter again – a meter hanging sideways then lies level and is found by the normal search. A note below the buttons says how the camera picture is turned or mirrored now.

## 0.5.33 – 23.11.2026

- **Die automatische Prüfung zeigt ihre Schritte wie die Einrichtung.** Neben dem Testbild steht jetzt „So läuft die Prüfung“ mit fünf Schritten: Kamerabild holen, Ziffern lesen, unklare Stellen nachprüfen, mit dem letzten Stand abgleichen, Zählerstand übernehmen. Während einer Prüfung ist der laufende Schritt markiert, beim Lesen mit dem aktuellen Versuch. Danach sieht man, wo die letzte Prüfung stehen geblieben ist, etwa bei unklaren Ziffern. Bei einer bestätigten Prüfung ist alles abgehakt, samt übernommenem Stand.
- **„Aktuelles Testbild“ statt „Letztes Testbild“.** Sobald eine Prüfung den Zählwerkausschnitt hat, zeigt die Übersicht ihn, beschriftet als „Bild dieser Prüfung“. Am Ende ersetzt ihn das farbige Ergebnis. Vorher stand dort während einer Prüfung das abgeblendete Bild der vorigen, und das hat verwirrt.
- **Zähler-Demo im selben Stil.** Die Demo zeigt die gelesenen Ziffern mit derselben Grafik wie die automatische Prüfung: grün gelesen, gelb schwankend, rot unklar, grau nicht verglichen. Daneben steht eine Schrittübersicht: Bild laden, Zählwerk ausrichten, Ziffern lesen, Ergebnis.
- **Hintergrundaufgaben:** „Unklares Ergebnis nachprüfen“ zeigt während einer laufenden Prüfung nicht mehr das Ergebnis der vorigen Prüfung (etwa „Zeitbudget aufgebraucht“), sondern „wird nach dieser Prüfung ausgewertet“.
- *English:* The automatic check shows its steps like the setup: beside the test image, “How the check runs” lists getting the camera image, reading the digits, re-checking unclear digits, comparing with the last reading and taking over the meter reading – the running step is marked (with the current attempt while reading), and afterwards you see where the last check stopped. “Current test image” replaces “Latest test image”: as soon as a check has its cut-out, the overview shows it as the picture of this check, replaced by the coloured result at the end (before, the dimmed picture of the previous check stood there during a check). The meter demo uses the same picture of the read digits as the automatic check and a step overview. In the background tasks, “Re-checking an unclear result” no longer shows the previous check's result while a check runs.

## 0.5.32 – 23.11.2026

- **„Um 180° drehen“ wirkt sofort.** Der Klick bricht die Prüfung des aktuellen Bildes ab und holt direkt ein neues Bild. Bisher wartete die App, bis das laufende Bild fertig ausgewertet war, und das konnte einige Minuten dauern. Die neue Richtung steht sofort in der Anzeige. Das nächste Bild prüft zuerst nur den gedrehten Rahmen, statt wieder alle Rahmen zu durchsuchen. Liest der gedrehte Rahmen nicht, sucht die App wie gewohnt weiter.
- **180°-Vergleich auch mit unklaren Nachkommastellen.** Liest der gedrehte Rahmen die vollen Kubikmeter, aber nicht die Nachkommastellen, zählt sein Stand trotzdem für den Vergleich mit dem letzten bekannten Stand. Liegt er deutlich näher daran, wird der andere Rahmen verworfen. Außerdem liest die App immer genau den gedrehten Zwilling des Rahmens. Andere Rahmen in der Gegenrichtung mit anderem Zuschnitt, die nur Unsinn gelesen hatten, verhindern die Gegenprobe nicht mehr.
- *English:* “Turn by 180°” takes effect at once: the click ends the evaluation of the current picture and takes a new one right away (before, the app finished the running picture, which could take minutes); the new direction shows at once, and the next picture first tests only the turned frame instead of searching all frames again. The 180° comparison also works with unclear decimals: when the turned frame reads the whole cubic metres but not the decimals, its reading still counts against the last known reading, and the exact turned twin is always read, so other frames in the opposite direction that read garbage no longer prevent the cross-check.

## 0.5.31 – 23.11.2026

- **Ausrichtung direkt in der Einrichtung korrigieren.** Unter dem geprüften Ausschnitt stehen zwei Knöpfe:
  - „Steht auf dem Kopf? Um 180° drehen“: Die laufende Einrichtung prüft mit dem nächsten Bild in der gedrehten Richtung weiter. Ein zweiter Klick dreht wieder zurück. Die gewählte Richtung gilt auch dann, wenn der letzte bekannte Stand etwas anderes nahelegt.
  - „Spiegelverkehrt? Bild spiegeln“: Für Kameras, die das Bild seitenverkehrt liefern. Ab dann spiegelt die App jedes Kamerabild, auch bei den späteren Prüfungen, und die Einrichtung sucht das Zählwerk neu. Ein zweiter Klick hebt das Spiegeln wieder auf.
- **Seitlich hängender Zähler wird nicht mehr nur kopfüber gesucht.** Fand die Einrichtung einen seitlichen Zähler beim ersten Bild in der falschen Richtung, blieb nur diese Richtung in der Liste. Sie las nie eindeutig, und die richtige Richtung wurde nicht mehr geprüft. Solange nichts eindeutig gelesen ist, liest die App seitliche Rahmen jetzt auf jedem Bild auch um 180° gedreht. So kommt die richtige Richtung in die Liste.
- *English:* Correct the orientation right in the setup: below the tested cut-out, “Upside down? Turn by 180°” makes the running setup continue in the turned direction with the next picture (a second click turns it back, and the chosen direction wins even if the last known reading suggests otherwise), and “Mirror-inverted? Mirror the picture” mirrors every camera picture from then on, also for the later checks, and makes the setup search the counter again (a second click undoes it). A meter hanging sideways is no longer searched only upside down: when the first picture found it in the wrong direction, only that direction stayed in the list, never read clearly, and the right one was not tested again. While nothing reads clearly, sideways frames are now also read turned by 180° on every picture.

## 0.5.30 – 23.11.2026

- **Angezeigter Zählerstand springt nicht mehr zurück.** Nach einer neuen Einrichtung konnte die App eine verdeckte Stelle aus einem später eingetragenen, aber niedrigeren Stand ergänzen. Der angezeigte Zählerstand fiel dann unter den zuvor angezeigten. Ein eingetragener oder noch unbestätigter Stand, der unter einem bereits gezählten liegt, ersetzt diesen jetzt nicht mehr als Untergrenze. Der Zähler läuft nie rückwärts. Der angezeigte Zählerstand geht nur noch zurück, wenn die App einen früheren Wert nachweislich als Lesefehler erkannt hat. Der Gesamtverbrauch war davon nie betroffen.
- *English:* The shown meter reading no longer steps back: after a new setup the app could fill a hidden digit from a reading entered later but lower than the one counted before, and the shown reading fell below the previous one. An entered or still unconfirmed reading below a counted one no longer replaces it as the lower bound (the meter never runs backwards), and the shown reading only goes back once the app has proven an earlier value a misread. The total consumption was never affected.

## 0.5.29 – 23.11.2026

- **„Zählwerk finden“ wird erst abgehakt, wenn das Zählwerk wirklich gefunden ist.** Bisher galt der Schritt als erledigt, sobald es Rahmen-Kandidaten gab, auch wenn der geprüfte Rahmen quer über dem Zähler oder verdreht lag. Jetzt läuft der Schritt, bis ein Rahmen einen plausiblen Stand gelesen hat, und zeigt so lange, wie viele Rahmen getestet wurden und mit welcher Drehung. Ein Rahmen, der nur geprüft wird, ist im Kamerabild gestrichelt und heißt „Rahmen wird geprüft“. Erst ein passender Rahmen ist durchgezogen.
- **Kein um 180° verdrehter Rahmen mehr.** Ein seitlich hängender Zähler lässt sich auch kopfüber als Zahl lesen. Die Einrichtung konnte so einen verdrehten Rahmen bestätigen, dessen Stand einige Kubikmeter über dem letzten lag. Jetzt liest sie zu einem neuen Rahmen auch den um 180° gedrehten und nimmt den, der näher am letzten bekannten Zählerstand liegt.
- **Strengere Prüfung gegen den letzten Stand.** Ein neuer Rahmen darf seit dem letzten gezählten Stand nur so viel Verbrauch zeigen, wie der gelernte Durchfluss erlaubt. Ohne gelernten Wert ist es die Hälfte des eingestellten Höchstdurchflusses, mindestens 1,5 m³/h. Das gilt jetzt auch für Rahmen, deren letzte Stelle gezielt nachgelesen wurde, und für Teiltreffer. Beide waren bisher davon ausgenommen. Ein sauber gelesener, aber unpassender Rahmen beendet die Suche nicht mehr vorzeitig.
- **Verworfene Rahmen mit Lesewert.** Unter „Verworfen“ steht jetzt auch, was ein Rahmen gelesen hat und warum er nicht zum letzten Stand passte.
- **Gelernter Durchfluss bleibt beim Zurücksetzen.** Wer beim Zurücksetzen die Verbrauchsstatistik behält, behält jetzt auch den gelernten Durchfluss.
- *English:* “Find the counter” is ticked only once the counter has really been found: before, the step counted as done as soon as there were frame candidates, even when the tested frame lay across the meter or turned. Now it keeps running until a frame has read a plausible value and shows how many frames were tested and at which rotation; a frame that is only being tested is drawn dashed and labelled as such. A meter hanging sideways can also be read upside down as a number, and the setup could confirm such a frame several cubic metres above the last reading – now it also reads a new frame turned by 180° and takes the one closer to the last known reading. A new frame may claim only as much consumption since the last counted reading as the learned flow allows (without a learned value half the configured maximum, at least 1.5 m³/h); this now also applies to frames whose last digit was read again and to partial hits, which skipped the check before, and a cleanly read but implausible frame no longer ends the search early. Rejected frames show what they read, and a reset that keeps the consumption statistics now keeps the learned flow as well.

## 0.5.28 – 22.11.2026

- **Einrichtungsansicht nutzt die Breite.** Auf breiten Bildschirmen steht links die Schrittliste und rechts das gerade geprüfte Kamerabild mit Ausschnitt, darunter „Bilder bisher“. Vorher blieb die rechte Hälfte oft leer, und das Bild stand ganz unten. Der Fortschrittsbalken steht jetzt oben unter der Statuszeile. Die Liste der gefundenen Rahmen ist eingeklappt und steht am Ende. Auf dem Handy liegt alles untereinander.
- **Rahmen im Kamerabild springt nicht mehr.** Der gelbe Rahmen erschien beim Laden eines neuen Bildes kurz als Punkt unter dem Bild, bevor er an seinen Platz rückte.
- **Bildqualitäts-Hinweis über die volle Breite.** Der Text stand in einer schmalen Spalte neben dem Schalter.
- *English:* The setup view uses its width: on wide screens the steps sit on the left and the picture being tested on the right, with the pictures so far below it – before, the right half often stayed empty and the picture sat at the very bottom. The progress bar moved up under the status line, and the list of found frames is folded away at the end. On phones everything stacks. The yellow frame in the camera picture no longer flashes as a dot below a newly loaded picture, and the image quality note spans the full width.

## 0.5.27 – 22.11.2026

- **App startet wieder.** Seit 0.5.25 fehlte eine neue Programmdatei im App-Image, die App brach beim Start sofort ab. Die Datei ist jetzt enthalten. Ein neuer Test prüft künftig vor jeder Version, dass alles, was die App lädt, auch im Image landet.
- *English:* The app starts again: since 0.5.25 a new program file was missing from the app image, so the app stopped right at start. The file is included now, and a new test checks before every release that everything the app loads ends up in the image.

## 0.5.26 – 22.11.2026

- **Zusätze der Zählerkamera per Schalter.** Die Firmware bringt Zusätze mit, die nicht jeder braucht, etwa den WLAN-Kanal oder den WLAN-Zugangspunkt. Sie sind ab Werk aus. Ist die Zählerkamera gefunden, zeigt der Einrichtungsassistent dafür Schalter. Ein Klick schaltet einen Zusatz ein oder aus, ohne neu zu flashen. Home Assistant übernimmt das nach etwa 30 Sekunden.
- *English:* Extras of the meter camera as switches: the firmware brings extras not everyone needs, such as the Wi-Fi channel or access point, off by default. Once the meter camera has been found, the setup wizard shows switches for them; one click turns an extra on or off without flashing again, and Home Assistant applies it after about 30 seconds.

## 0.5.25 – 22.11.2026

- **Neue Zählerkamera mit einem Klick in Home Assistant.** Hat Home Assistant eine frisch installierte Zählerkamera im Netz gefunden, zeigt der Einrichtungsassistent sie unter „Zählerkamera bauen“ an. Ein Klick auf „In Home Assistant hinzufügen“ übernimmt sie, danach wählt der Assistent die Kamera von selbst aus. Der Umweg über Einstellungen → Geräte & Dienste entfällt. Braucht Home Assistant für die Kamera noch eine Angabe, sagt der Assistent das und verweist dorthin.
- *English:* Add a new meter camera to Home Assistant in one click: once Home Assistant has discovered a freshly installed meter camera, the setup wizard shows it under “Build a meter camera”. One click on “Add to Home Assistant” takes it over, and the wizard then picks the camera by itself – no detour via Settings → Devices & services. If Home Assistant still needs an answer for the camera, the wizard says so and points there.

## 0.5.24 – 22.11.2026

- **Zählerkamera mit einem Klick.** Für die gängigsten Kameraboards gibt es jetzt eine fertige ESPHome-Firmware: AI-Thinker ESP32-CAM, ESP32-S3-CAM (Freenove und AI-Thinker), Seeed XIAO ESP32S3 Sense und Waveshare ESP32-S3-ETH mit Netzwerkkabel. Board an den Computer stecken, auf der Installer-Seite „Installieren“ drücken, WLAN eintragen – fertig. ESPHome-Kenntnisse braucht es dafür nicht. Die Firmware erkennt den Kamerachip selbst (OV2640, OV3660, OV5640) und bringt Blitz, Belichtung, Verstärkung sowie Schalter zum Spiegeln und Umdrehen des Bildes mit. Neue Versionen erscheinen in Home Assistant als normales Firmware-Update. Wer selbst weiterbauen will, übernimmt die Kamera mit „Adopt“ in den ESPHome Device Builder.
- **Bildquelle im Einrichtungsassistenten als Karten.** Statt einer Auswahlliste stehen im ersten Schritt vier Karten: Zählerkamera bauen, Kamera aus Home Assistant, Kamera mit Vergleichswert sowie AI on the Edge / SLFork. Unter „Zählerkamera bauen“ wählst du das Board und öffnest den Installer. Sobald die neue Kamera in Home Assistant angekommen ist, wählt der Assistent sie von selbst aus. Für Überwachungskameras oder ein Handy mit Bildadresse gibt es einen direkten Weg zur passenden Home-Assistant-Integration.
- **Gerätesuche robuster.** Ein Sensor, der auf „_ip_address“ endet und zu keinem Gerät gehört, konnte die Suche nach Kameras und AI-on-the-Edge-Geräten abbrechen lassen. Das ist behoben.
- *English:* Meter camera in one click: ready-made ESPHome firmware for the most common camera boards (AI-Thinker ESP32-CAM, ESP32-S3-CAM by Freenove and AI-Thinker, Seeed XIAO ESP32S3 Sense, Waveshare ESP32-S3-ETH with network cable). Plug the board into a computer, press “Install” on the installer page, enter your Wi-Fi – done, no ESPHome knowledge needed. The firmware detects the camera chip itself and brings flash, exposure, gain and switches to mirror or flip the picture; new versions show up as a normal firmware update in Home Assistant, and “Adopt” in the ESPHome Device Builder takes it over for your own changes. The first step of the setup wizard now shows four cards instead of a list; “Build a meter camera” opens the installer for the chosen board and picks the new camera by itself once it has arrived in Home Assistant. A sensor ending in “_ip_address” without a device can no longer break the device search.

## 0.5.23 – 22.11.2026

- **Schrift auf dem Typenschild hält die Suche nicht mehr auf.** Las ein aufrechter Rahmen auf dem Typenschild ein paar verstreute Ziffern, etwa fünf Ziffern mit zweien hinter dem Komma, galt das Bild schon als richtig herum, und die Einrichtung probierte keine gedrehten Rahmen aus. Jetzt zählen dafür nur fast vollständig gelesene volle Kubikmeter. Bei einem schon quer oder auf dem Kopf eingerichteten Zähler hält nur noch eine übereinstimmend gelesene aufrechte Zählerreihe die Suche auf.
- *English:* Digits on the label no longer stop the search: when an upright frame read a few scattered digits on the label (for example five digits, two of them decimals), the picture already counted as upright and the setup tried no turned frames. Only mostly read whole cubic metres count for that now. For a counter already set up sideways or upside down, only an upright row read consistently stops the search.

## 0.5.22 – 22.11.2026

- **Neue Suche auch bei schon quer eingerichtetem Zähler.** War der Zähler schon um 90 Grad gedreht eingerichtet, las der alte Rahmen oft die vollen Kubikmeter. Die Einrichtung hielt die Suche damit für erledigt und probierte keine gedrehten Rahmen mehr aus – auch nicht die mit Schräglage aus 0.5.21. Jetzt zählt dafür nur noch ein aufrechter Rahmen. Außerdem darf die automatische Nachjustierung bei einem quer oder auf dem Kopf eingerichteten Zähler ebenfalls nach gedrehten Rahmen suchen.
- *English:* A new search also for a counter already set up sideways: the old frame often read the whole cubic metres, so the setup took the search as done and never tried turned frames again – not even the tilted ones from 0.5.21. Only an upright frame counts for that now. The automatic readjustment may also search turned frames for a counter set up sideways or upside down.

## 0.5.21 – 22.11.2026

- **Quer und zugleich schief hängender Zähler.** Lag das Zählwerk um 90 Grad gedreht im Bild und hing es zusätzlich ein paar Grad schief, suchte die Einrichtung nach der Vierteldrehung nur einen genau geraden Rahmen. Der schnitt am anderen Ende die Nachkommastellen ab, sie blieben dauerhaft unlesbar. Jetzt misst die Einrichtung auch nach einer Vierteldrehung die verbleibende Schräglage und übernimmt sie in die Drehung des Rahmens. Das gilt ebenso für einen auf dem Kopf stehenden Zähler.
- *English:* A counter turned by a right angle that also hangs a few degrees askew: after the quarter turn the setup only looked for a perfectly straight frame, which cut off the decimals at the far end, so they stayed unreadable. The setup now measures the remaining tilt after a quarter turn and keeps it in the frame's rotation; the same applies to an upside-down counter.

## 0.5.20 – 22.11.2026

- **Übersicht bleibt nicht mehr leer.** War die Oberfläche auf Englisch eingestellt und meldete die letzte Prüfung zwei gerade drehende Rollen, ließ sich die Übersicht nicht mehr öffnen. Die Überschrift dafür hatte an dieser Stelle keine englische Fassung. Sie ist ergänzt, und eine fehlende Übersetzung kann die Seite künftig nicht mehr abbrechen – notfalls erscheint die deutsche Überschrift.
- *English:* The overview no longer stays blank: with the interface in English and a last check that reported two turning rollers, the page could not be opened because that heading had no English wording there. It has been added, and a missing translation can no longer break the page – the German heading is shown instead.

## 0.5.19 – 22.11.2026

- **Spiegelung nur mit passenden Ziffern übernehmen.** Ohne Vergleichssensor prüfte die Bestätigung einer Spiegelung die sichtbaren Stellen gegen nichts. So konnte ein Rahmen übernommen werden, der eine volle Kubikmeter-Stelle falsch las (z. B. 5 statt 2). Jetzt müssen die gelesenen vollen Kubikmeter zum eingetragenen Zählerstand passen – mit dem, was der Zähler seitdem höchstens weitergelaufen sein kann. Passt es nicht, übernimmt die App den Rahmen nicht, sagt das in der Einrichtung und sucht weiter. Ein kürzlich eingetragener Zählerstand prüft die Rahmen von Anfang an mit.
- **Schätzung unklarer Nachkommastellen im Schattenmodus.** Bleibt eine Nachkommastelle ohne Spiegelung unlesbar, rechnet die App jetzt nur mit, welche Werte vom letzten bestätigten Stand aus erreichbar wären, und schreibt das ins Debug-Protokoll. Am Ergebnis der Prüfung ändert sich nichts.
- **Aufgeräumte Kommentare im Quelltext.** Kommentare beschreiben nur noch Version und Sachverhalt.
- *English:* Without a comparison sensor, confirming a reflection no longer accepts a frame whose whole cubic metres contradict the reading entered by hand; the setup says so and keeps looking. A recently entered reading checks such frames from the start. For decimals that stay unreadable without a reflection, the app now only computes in shadow mode which values would be reachable from the last confirmed reading and writes that to the debug log; check results are unchanged. Source comments tidied up.

## 0.5.18

- **Aufgeräumte Konfigurationsseite in Home Assistant.** Die Seite „Konfiguration“ der App stammte noch aus den ersten Versionen: Pflichtfelder für ESP-Adresse, Bildausschnitt und Ziffernbreite mit Beispielwerten, die längst in der App selbst eingestellt werden. Sichtbar ist jetzt nur noch die Zeitzone, mit dem Hinweis, dass alles andere in der App eingerichtet wird. Die alten Felder bleiben als optionale „Altwerte“ erhalten (Home Assistant blendet sie standardmäßig aus), damit ältere Installationen ihre Werte behalten.
- *English:* Tidied configuration tab in Home Assistant: only the time zone is shown, with a note that everything else is set up in the app. The old fields remain as optional “legacy” entries (hidden by default) so older installations keep their values.

## 0.5.17

- **Rahmen mit verdeckter Stelle erscheint in der Kandidatenliste.** Bestätigte die Einrichtung einen Rahmen trotz Spiegelung („Rahmen passt, eine Stelle verdeckt“), fehlte er unter „Gefundene Rahmen“, weil er keine Lese-Prozentzahl hat. Jetzt steht er dort mit Drehung, gelesenen Stellen, Trefferzahl und „Stelle X verdeckt (Spiegelung)“. Auch „Rahmen bestätigen“ zählt diese Bilder jetzt mit (z. B. 1/3 statt 0/3).
- **Spiegelung bestätigen und Zählerstand direkt eintragen.** Erkennt die Einrichtung eine Spiegelung, fragt sie jetzt nach: Ein Feld in der Einrichtungsansicht nennt die verdeckte Stelle und nimmt den aktuellen Zählerstand auf. Mit „Bestätigen und übernehmen“ übernimmt die App den Rahmen mit dem nächsten Bild, statt auf drei Bilder zu warten, und nutzt den Stand in den weiteren Prüfungen, um die verdeckte Stelle zu ergänzen.
- **Klarere Prozentwerte bei den Kandidaten.** Statt „Ziffern gefunden 0 % · gelesen 62 %“ steht jetzt „Felder mit Ziffer“ und „Lese-Übereinstimmung“. Der erste Wert wird nur noch aus der Mitte jedes Feldes bestimmt; bisher verwarf er echte Ziffern, deren Rahmen die dunklen Spalten zwischen den Rollen berührt, und zeigte dann 0 %.
- **„Zähler erfolgreich eingerichtet“ lässt sich schließen.** Das Feld hat ein ✕ zum Ausblenden. Kam die Einrichtung erst mit der ersten bestandenen Prüfung zum Abschluss (Spiegelung, stehender Zähler), verschwindet es nach einer Minute statt erst mit der nächsten Prüfung.
- **Prüfungen schneller, Hintergrundarbeit wirklich in der Pause.** Neue Leseverfahren (Schattenmodus) testet die App nur noch in der Pause zwischen zwei Prüfungen, nicht mehr direkt im Anschluss an jede Prüfung. Ist nur die verdeckte Stelle und die gerade drehende letzte Rolle unklar, entfällt die lange Nachprüfung; die anderen unklaren Stellen liest die App in der Pause noch einmal.
- **Einmal eingetragen reicht.** Nach der ersten Eingabe des Zählerstands fragt die App bei einer verdeckten Stelle nicht mehr erneut. Jede bestätigte Prüfung dient als neuer Bezugsstand; liegt die letzte doch zu lange zurück, schätzt die App die verdeckte Nachkommastelle sofort. Neben „Zählerstand übernehmen“ gibt es zusätzlich das Häkchen „Zählerstand speichern und diese Frage dauerhaft ausblenden“.
- **Verständliche Texte bei den Hintergrundaufgaben.** Statt interner Kürzel (z. B. „hidden_known“) steht dort, warum etwas ausgelassen wurde. Die Anzeige behauptet nicht mehr, eine Aufgabe laufe „parallel zur automatischen Prüfung“, wenn sie gar nicht läuft.
- **Keine kahle Fehlerseite mehr bei „Automatische Prüfung jetzt starten“.** Läuft schon eine Prüfung, kommt man zurück zur Übersicht mit einem kurzen Hinweis.
- *English:* The frame confirmed with a digit hidden by a reflection is now listed under “Found frames” (rotation, digits read, hits, “digit X hidden”), and “Confirm frame” counts these pictures (e.g. 1/3 instead of 0/3). A detected reflection is now confirmed by the user, who enters the current reading right there; the frame is taken with the next picture and the reading is used to fill in the hidden digit. The candidate percentages read “fields with a digit” and “reading agreement”; the first is judged from the middle of each field only. The setup success notice can be closed and disappears a minute after a setup that was completed by its first passed check. Shadow tests run only in the pause between two checks, and no long recheck is done when only the hidden digit and the turning last roller are unclear, so checks are faster. Background texts say in plain words why something was skipped. After the reading was entered once, the app no longer asks again; each confirmed check is a new anchor, otherwise the hidden decimal is estimated right away. “Start automatic check now” no longer shows a bare error page.

## 0.5.16

- **Kein „Treffer“ mehr auf leerer Fläche.** Lag bei der Einrichtung eine Rahmenreihe um eine Stelle verschoben, saß der erste Rahmen auf dem leeren Gehäuse neben dem Zählwerk – und die Texterkennung las dort trotzdem eine „1“ (grün markiert). Jetzt prüft die App die Mitte jedes Rahmens: Ist sie völlig glatt, während die übrigen Rahmen Ziffern zeigen, zählt eine dort gelesene Ziffer als unklar. Die verschobene Reihe verliert damit gegen die richtig sitzende.
- *English:* No more “hits” on a blank surface: when a frame row was shifted by one field during setup, the OCR read a “1” on the bare housing next to the counter. A digit read in a frame whose middle is completely plain (while the other frames show digits) now counts as unclear, so the shifted row loses against the correct one.

## 0.5.15

- **Schalter wie auf dem Smartphone.** Alle Optionen zum Anhaken sind jetzt weiche, abgerundete Kacheln mit Schiebeschalter; eingeschaltete Kacheln sind farbig hinterlegt. Die ganze Kachel ist Tippfläche, Tastatur und Bildschirmleser funktionieren weiter.
- **„Hintergrundaufgaben anzeigen“ dezenter.** Der Schalter steht nicht mehr oben links, sondern klein am Ende der automatischen Kontrolle.
- **Ruhigeres Testbild.** Eine Rolle, die für das Ergebnis nicht verglichen wurde (z. B. die drehende letzte Rolle), ist grau statt rot. Eine aus dem Zählerstand ergänzte verdeckte Stelle ist gelb – im Testbild und in der großen Zählerstandsanzeige.
- **Hintergrundaufgaben reihum.** Sind mehrere Aufgaben fällig, erledigt die App je Pause zwischen zwei Prüfungen eine davon und wechselt ab, statt alles in eine Pause zu quetschen. Eine als verdeckt bekannte Stelle wird auch im Hintergrund nicht mehr nachgelesen.
- *English:* All options are now soft tiles with a slide switch, like on a smartphone. “Show background tasks” sits quietly at the end of the automatic check. In the test picture an uncompared (turning) roller is grey instead of red, and a hidden digit filled in from the meter reading is yellow, also in the big meter reading. Background tasks take turns, one per pause between the checks; a digit known to be hidden is not re-read in the background.

## 0.5.14

- **Bestandene Prüfung wird als bestanden gezeigt.** Wurde eine verdeckte Stelle aus dem Zählerstand ergänzt oder drehte sich die letzte Rolle, stand das bisher wie ein Problem da. Jetzt meldet die Übersicht „Alles OK“ mit Haken; die Einschränkung steht nur noch als Anmerkung darunter. Die Bildunterschrift nennt die ergänzte verdeckte Stelle richtig.
- **Verdeckte Stelle wird nicht mehr aufwendig nachgeprüft.** Ist bekannt, dass eine Stelle durch eine Spiegelung verdeckt ist, entfällt die Nachprüfung dieser Stelle. Eine Prüfung dauert dadurch deutlich kürzer.
- **Nach einer Einrichtung mit Spiegelung zuerst zwei Nachkommastellen.** Die App verglich danach sofort alle drei Nachkommastellen. Jetzt startet sie wie nach jeder Einrichtung mit zwei und sucht die letzte Rolle später im Hintergrund.
- **Spiegelung per Tipp auf den Rahmen markieren.** Im Einrichtungsassistenten markiert ein Tipp auf einen Ziffernrahmen die Stelle als verdeckt oder hebt die Markierung auf; Ziehen verschiebt den Rahmen wie bisher. Darunter steht, was markiert ist.
- **Die Selbsteinrichtung nutzt die markierte Stelle.** Eine von Hand markierte Stelle gilt ab dem ersten Bild als verdeckt. Übersicht und Einrichtung zeigen, welche Stelle als verdeckt behandelt wird.
- **Testbild gehört erkennbar zu seiner Prüfung.** Unter dem Bild steht die Uhrzeit der Prüfung. Läuft gerade eine neue Prüfung, ist das Bild der vorigen abgeblendet und so beschriftet.
- **Auslastung bei den Hintergrundaufgaben.** Unter der Liste stehen Prozessor, Arbeitsspeicher, Temperatur und die Zeit bis zur nächsten Prüfung.
- *English:* A passed check is shown as passed, also when a hidden digit was filled in or the last roller was turning. A digit known to be hidden is no longer rechecked intensively, so checks are much shorter. After a setup with a reflection the app starts with two decimals. Tapping a digit frame marks or unmarks it as hidden; the automatic setup uses the mark, and overview and setup show it. The test picture names the time of its check and is dimmed while a new check is running. The background tasks show the machine load and the time until the next check.

## 0.5.13

- **Keine erneute Nachfrage direkt nach der Eingabe.** Lief beim Eintragen des Zählerstands gerade eine Prüfung, kannte sie den neuen Stand noch nicht und fragte sofort wieder danach. Diese Prüfung fragt jetzt nicht mehr nach, sondern startet direkt die nächste, die den eingetragenen Stand nutzt.
- *English:* A check that was already running while the meter reading was entered no longer asks for the reading again; the next check starts right away and uses the entry.

## 0.5.12

- **Bild des Zählwerks unter der Eingabe „Ziffer verdeckt“.** Wenn die App nach dem Zählerstand fragt, zeigt sie darunter das ausgeschnittene Zählwerk der letzten Aufnahme – ohne Rahmen und Beschriftung. Der eingetragene Stand wird der Aufnahmezeit dieses Bildes zugeordnet.
- **Verdeckte Nachkommastelle wird notfalls geschätzt.** Trägt fünf Minuten lang niemand den Zählerstand ein, scheitert die Prüfung nicht mehr dauerhaft: Die App setzt für die verdeckte Nachkommastelle den kleinsten Wert ein, der nicht unter dem letzten bekannten Stand liegt, und weist im Ergebnis darauf hin. Stellen der vollen Kubikmeter werden nie geschätzt.
- **Eingabe verschwindet nach der Übernahme.** Nach „Zählerstand übernehmen“ wird die Eingabe ausgeblendet und kommt nur wieder, wenn eine spätere Prüfung die Stelle erneut nicht ergänzen kann.
- *English:* When the app asks for the meter reading, it now shows the cut-out counter of the last picture below the input, without frames. The entered reading is assigned to the time that picture was taken. The input disappears once the reading was taken over. If nobody enters the reading for five minutes, a hidden decimal is estimated (lowest value not below the last known reading); digits of the full cubic metres are never estimated.

## 0.5.11

- **Eingetragener Zählerstand wird jetzt wirklich übernommen.** Ist eine Stelle durch eine Spiegelung verdeckt und dreht sich gleichzeitig die letzte Rolle (bei laufendem Gas der Normalfall, z. B. „10511.?3?“), blieb die Prüfung trotz eingetragenem Zählerstand „unklar“. Die App ergänzt die verdeckte Stelle nun auch dann und bestätigt diese Prüfung mit einer Nachkommastelle weniger.
- **Nach der Eingabe bleibt man auf der Übersicht.** Bisher sprang die Seite in die Einstellungen. Jetzt steht oben „Zählerstand übernommen. Die nächste Prüfung startet jetzt.“
- **Die Eingabe „Ziffer verdeckt“ ist nicht mehr zu übersehen.** Sie steht hervorgehoben ganz oben in der automatischen Kontrolle; direkt am Zählerstand weist „Eingabe nötig“ darauf hin.
- **Schrittliste der Einrichtung springt nicht mehr zurück.** Ein einmal erreichter Schritt bleibt abgehakt. Unter dem laufenden Schritt steht der Ablauf des aktuellen Bildes. Rechts daneben (auf breiten Bildschirmen) zeigt „Bilder bisher“ je Bild ✓, ✗ oder ○ mit Grund, gelesenem Wert und Dauer.
- **Zwei Prozentwerte statt einem.** Je Rahmen zeigt die Einrichtung jetzt „Ziffern gefunden“ (sitzt in jedem Feld eine Ziffer? – ohne Texterkennung) und „gelesen“ (wie einheitlich die Ziffern gelesen wurden). Sitzt in mindestens 85 % der Felder eine Ziffer, reicht für die Grobeinrichtung eine Lese-Übereinstimmung von 60 % statt 80 %. Der Zählerstand selbst wird weiterhin Bild für Bild bestätigt.
- *English:* An entered meter reading is now really used when a digit is hidden by a reflection while the last roller is turning; the check is confirmed one decimal coarser. After entering the reading you stay on the overview and get a confirmation. The “digit hidden” input sits highlighted at the top. The setup step list no longer jumps back; it shows the cycle of the current picture and a checklist of the pictures so far. Each frame now shows two percentages (digits found / read); with digits found in at least 85 % of the fields, 60 % reading agreement is enough for the coarse setup instead of 80 %.

## 0.5.10

- **Der Rahmen der Einrichtung liegt immer auf dem Bild, zu dem er gehört.** Kam ein neues Kamerabild, blieb das vorige noch sichtbar, bis das neue geladen war – der Rahmen der neuen Aufnahme lag so lange auf dem alten Bild. Jetzt verschwindet das alte Bild sofort, und der Rahmen erscheint erst zusammen mit seinem Bild.
- **Dauerhaft verdeckte Nachkommastelle wird wirklich ergänzt.** Verdeckt eine Spiegelung die erste Nachkommastelle, fragt die App einmal nach dem aktuellen Zählerstand und zählt von da an mit. Bisher rechnete sie dabei mit dem eingestellten Höchstdurchfluss (6 m³/h): Zwischen zwei Prüfungen waren damit immer mehrere Werte möglich, ergänzt wurde nie. Jetzt gilt der gelernte Durchfluss (mindestens 1,5 m³/h), und solange eine langsame Rolle verdeckt ist, prüft die App etwa alle 2 Minuten, damit immer nur ein Wert infrage kommt. Ist der letzte sichere Stand zu alt geworden, fragt sie erneut.
- *English:* The setup frame is only shown together with the picture it belongs to. A first decimal hidden for good is now really filled in: the app asks once for the reading, uses the learned flow limit instead of the configured maximum and checks about every 2 minutes while a slow roller is hidden.

## 0.5.9

- **Einrichtung läuft auch mit einem schmalen Lichtreflex auf einer Rolle durch.** Lag ein dünner, heller Lichtbalken quer über einer Ziffer, las die App diese Stelle dauerhaft nicht (z. B. „10511.?5?“), hielt das für eine drehende Rolle und lief nach 20 Minuten in die Zeitgrenze. Bisher galt nur ein großflächig überstrahltes Ziffernfeld als Spiegelung. Jetzt erkennt die App auch den schmalen Reflex, speichert die Einrichtung nach drei übereinstimmenden Bildern als „mit Spiegelung“ und schätzt die verdeckte Stelle aus dem Verlauf – mit Hinweis in der Oberfläche.
- *English:* The setup now also completes when a narrow streak of light hides one digit. Until now only a largely washed-out digit frame counted as a reflection; the setup kept waiting for the “turning” roller and timed out after 20 minutes.

## 0.5.8

- **Zwischenschritte der Einrichtung werden wieder sauber angezeigt.** In 0.5.7 rutschten die Unterpunkte in die schmale Spalte der Zeitleiste und standen Wort für Wort untereinander. Sie nutzen jetzt die volle Breite.
- **Klarere Texte bei den Hintergrundaufgaben.** Das Häkchen heißt jetzt „Hintergrundaufgaben anzeigen“; die Aufgaben tragen verständliche Namen wie „Letzte Nachkommastelle bestimmen“, „Unklares Ergebnis nachprüfen“ und „Neue Leseverfahren testen (Schattenmodus)“ statt interner Begriffe.
- *English:* The setup's intermediate steps use the full width again instead of being squeezed into the timeline's marker column. Clearer wording for the background tasks (“Show background tasks”, “Pinning down the last decimal”, “Re-checking an unclear result”, “Testing new reading methods”).

## 0.5.7

- **Nach einer gröberen Prüfung schaut die App schnell noch einmal hin.** Drehte sich bei der Gegenprüfung gerade die letzte Rolle, bestätigt die App den Stand mit einer Nachkommastelle weniger. Bisher wartete sie dann das volle Prüfintervall. Jetzt holt sie nach etwa 45 Sekunden ein neues Bildpaar, wenn die Rolle wieder steht, damit schnell der volle Wert dasteht – vor allem direkt nach der Einrichtung. Das passiert einmal pro Serie, damit ein laufender Zähler nicht doppelt so oft geprüft wird. Unter dem Zählerstand steht, warum die App so kurz wartet.
- **Häkchen „Hintergrundarbeit anzeigen“ auf der Übersicht.** Ist es gesetzt, zeigt die Übersicht alles, was die App neben der automatischen Prüfung tut: Feinsuche der letzten Stelle, Wartezeit-Arbeit, Schattenmodus und Nacharbeit – jeweils mit Zustand (läuft, wartet, fertig), Schritt, Bild, gelesenem Wert, Fortschritt und Ergebnis. Die Anzeige aktualisiert sich alle paar Sekunden.
- **Zwischenschritte in der Einrichtung.** Der laufende Punkt der Schrittliste klappt auf und zeigt seine kleinen Schritte, z. B. Bild angefordert, Licht geprüft, Zählwerk gesucht, gelesener Kandidat, Bestätigung 1 von 3 oder „Kein neues Kamerabild – wird wiederholt“. Erledigte Punkte lassen sich wieder aufklappen.
- **Schattenmodus: Stillstand per Bildvergleich.** Die App vergleicht jede Rolle mit derselben Rolle der vorigen Prüfung und schreibt die Differenz ins Debug-Protokoll (`stationary`). Sie entscheidet damit noch nichts, erst werden echte Werte gesammelt.
- *English:* A check that was one decimal coarser because the last roller was turning now gets a new picture pair after about 45 seconds (once per series) instead of waiting the full interval; the overview says why. New box “Show background work” on the overview lists fine search, waiting-time work, shadow mode and follow-up live with state, step, picture, reading, progress and result. The running setup step unfolds its intermediate steps. Shadow mode logs a per-roller picture comparison with the previous check (`stationary`).

## 0.5.6

- **Die Suche nach der letzten Rolle blockiert nichts mehr.** Im Hintergrund suchte die App bisher immer weiter nach der achten Ziffer und brauchte dafür nach jeder Prüfung bis zu einer halben Minute Rechenzeit. Der Schattenmodus fiel deshalb fast immer wegen Auslastung aus, und die Nacharbeit in der Wartezeit lief gar nicht. Jetzt haben Schattenmodus und Nacharbeit Vorrang. Die Suche läuft nur noch, wenn das Gerät Luft hat.
- **Nach sechs Stunden ohne Erfolg gibt die App die Suche auf.** Die Automatik prüft dann weiter mit einer Nachkommastelle weniger, auch im Präzisionsmodus. Ein Hinweis sagt, warum: Entweder ist die Bildqualität zu schlecht, oder die letzte Ziffer ließ sich trotz mehrerer Versuche nicht lesen. Eine neue Einrichtung startet die Suche erneut.
- **Präzisionsmodus mit doppelter Bestätigung.** Beim Einschalten fragt die App nach, ob du ihn wirklich willst. Die Beschreibung erklärt jetzt auch, was passiert, wenn die letzte Ziffer nicht lesbar ist.
- *English:* The background search for the last roller no longer blocks shadow experiments and waiting-time work; it only runs with spare CPU capacity. After six hours without success it stops, checks continue with one decimal place less (also in precision mode), and a note explains why. Switching on precision mode now asks for a second confirmation.

## 0.5.5

- **Keine falsche Fehlermeldung mehr während der Feinsuche im Hintergrund.** Sucht die App im Hintergrund noch die dritte Nachkommastelle, bekommt sie nur die Bilder der normalen Prüfungen (etwa alle 11 Minuten). Der Einrichtungsstatus meldete dazwischen „Kein neues Kamerabild“ (rot), obwohl die Suche ganz normal weiterlief. Jetzt steht dort „Optimierung läuft“ mit der restlichen Rechenzeit.
- *English:* The setup status no longer shows a red “no new camera image” while the background search for the third decimal waits for the next routine check; it shows “optimisation running” instead.

## 0.5.4

- **Der Zählerstand springt nicht mehr kurz zurück.** Dreht sich gerade die hintere Rolle, prüft die App eine Runde lang mit einer Nachkommastelle weniger. Der Sensor zeigte dann z. B. 10507.8 nach 10507.86 – scheinbar weniger als vorher. Jetzt bleibt der genauere letzte Wert stehen, solange der gröbere dazu passt. Die Verbrauchsbuchung war davon nicht betroffen.
- *English:* The meter reading no longer steps back briefly when one check has to use one decimal fewer (e.g. 10507.8 after 10507.86); the more precise previous value is kept as long as the coarser one agrees with it.

## 0.5.3

- **Das Licht bleibt an, bis wirklich ein helles Bild da ist.** Ein Bild zu verwerfen (0.5.2) reichte nicht: Die Kamera gab nach dem Einschalten teils mehrere Sekunden lang noch Bilder von vorher heraus. Die App lässt das Licht jetzt an und holt im Sekundentakt weitere Bilder (bis zu sechs), bis eines hell ist. Nach einem Neustart der App, wenn sie die übliche Helligkeit noch nicht kennt, endet das Warten, sobald ein Bild deutlich heller ist als das erste.
- Die Kamera-Verstärkung wird erst erhöht, wenn auch nach diesem Warten alle Bilder dunkel bleiben. Vorher wurde sie wegen der alten, dunklen Bilder unnötig hochgedreht.

## 0.5.2

- **Kein Bild mehr „ohne Blitz“.** Die Kamera liefert auf eine Anfrage zuerst ihr zuletzt gespeichertes Bild, und das war oft noch vor dem Einschalten des Lichts aufgenommen. Die App holt nach dem Einschalten jetzt ein Bild und verwirft es; erst das nächste wird ausgewertet. Bisher wurde ein dunkles Bild nur erkannt, wenn die App schon wusste, wie hell ein Bild mit Licht ist – nach einem Neustart der App nicht, dann wurde das dunkle Bild benutzt und sogar als Maßstab gemerkt.

## 0.5.1

Nachkontrolle direkt nach 0.5.0 am echten Zähler.

- **Eine laufende Einrichtung bricht nicht mehr ab, wenn du einen Hinweis ausblendest.** Der neue Knopf „Hinweis ausblenden“ (Bildqualität) änderte eine Einstellung, und die Einrichtung hielt das für eine geänderte Konfiguration: Sie endete nach dem ersten Bild als „abgebrochen“, obwohl das Zählwerk gelesen und bestätigt war. Reine Anzeige-Einstellungen zählen jetzt nicht mehr als Änderung.

## 0.5.0

Beta. Großer Umbau in einem Stück: Die App ist in Bereiche aufgeteilt, liest im Normalbetrieb weniger und zeigt mehr von dem, was sie tut. Bitte nach dem Update einmal die Übersicht ansehen.

**Lesen und Prüfen**

- **Nur noch die Ziffern, die gebraucht werden.** Die Routineprüfung liest die Nachkommarollen jenseits der Vergleichsgenauigkeit nicht mehr; die letzte, ständig drehende Rolle war die langsamste.
- **Vordere drei Stellen werden übernommen statt gelesen**, sobald eine vollständige Prüfung sie bestätigt hat. Spätestens nach 10 Prüfungen oder einer Stunde liest die App wieder alles, bei einer Abweichung sofort.
- **Arbeit in der Wartezeit:** Zwischen zwei Prüfungen holt die App kein neues Bild und schaltet kein Licht. Sie schaut nur mit dem Bild der letzten Prüfung nochmals hin, wenn es einen Anlass gibt (Ziffern unklar, Experiment wegen Auslastung übersprungen), höchstens sechs Lesungen je Pause und nur auf einem ruhigen Gerät. Gemerkt wird die Nacharbeit der letzten zwei Prüfungen (Prüfung und Gegenprüfung); solange etwas offen ist, steht das dezent im Status. Das Ergebnis steht im Debug-Protokoll und ändert nie den Zählerstand.
- **Von Hand gesetzte Rahmen bleiben, wie du sie gesetzt hast.** Die App richtet sie nicht mehr nach und speichert keine eigene Feinkorrektur darüber. Von der Selbsteinrichtung gefundene Rahmen werden weiter nachgeführt.
- **Einrichtung:** Eine Bestätigung zählt nicht mehr, wenn derselbe Rahmen danach einen kleineren Stand liest. Teil-Treffer stehen im Einrichtungsstatus.
- **Nach einem Werksreset** springt der Sensor nicht mehr auf den alten gebuchten Stand zurück.
- **Verbrauchsstatistik:** Zeiträume über einen Wechsel der Genauigkeit hinweg gelten als geschätzt; das Diagramm nennt die Auflösung und beschriftet die Spitze.

**Oberfläche**

- **Manueller Test:** „Jetzt prüfen“ steht oben im Testbereich. Während des Lesens zeigt die App, was sie bisher gelesen hat. Nach dem Test lässt sich der Ziffernrahmen direkt am Bild dieses Tests korrigieren, auch an einem hochgeladenen.
- **Ziffernrahmen getrennt speichern:** „Für Automatik speichern“ oder „Für manuellen Test speichern“. Der zweite Knopf ändert nur den Test und startet keine automatische Prüfung.
- **Zähler-Demo mit echten Bildern:** vier echte Kamerabilder eines Gaszählers, gelesen wie bei der automatischen Prüfung. Zu sehen ist nur das Zählwerk, alles andere ist übermalt.
- **Schattenmodus sichtbar:** Unter Werkzeuge zeigt „Schattenmodus und Arbeit im Hintergrund“, wie oft ein Experiment lief und ob es dasselbe gelesen hat wie die normale Prüfung, dazu die Bildhinweise der Prüfungen (zu dunkel, zu hell, wenig Kontrast), wie sie bisher nur die Einrichtung zeigte.
- **Experimente haben Stufen:** Aus oder Schattenmodus. „Aktiv testen“ ist sichtbar, aber in dieser Version noch für kein Experiment freigegeben.
- **Neues Experiment „Digitalanzeige: Segmente direkt lesen“** für Zähler mit Sieben-Segment-Anzeige, nur im Schattenmodus.
- **Systemauslastung** unter Werkzeuge: Prozessor, Arbeitsspeicher, Anteil der App und Temperatur, soweit das Gerät sie meldet.
- **Kamera nicht verfügbar:** Meldet Home Assistant die gewählte Kamera als nicht verfügbar oder gibt es sie nicht mehr, sagt die App genau das. Nicht verfügbare Kameras stehen in der Auswahl hinten.
- Nach „Ausschnitt übernehmen“ landest du mit Bestätigung auf der Übersicht. Der Hinweis zur Bildqualität lässt sich ausblenden. Die Demo wartet auf ein beschäftigtes Gerät, statt sofort zu scheitern.
- Kontakt für Rückmeldungen: amr@eifel-layer.de.

**Unter der Haube**

- Regeln, Einrichtungsspeicher, Einrichtungsablauf, Statusanzeige, Systemwerte, Leseplan, Wartezeit-Arbeit und Auswertung des Schattenmodus liegen in eigenen Modulen mit eigenen Tests. Die Abläufe selbst bleiben in `run.py`.
- Eine Einrichtung wird in den Tests auf echten, übermalten Kamerabildern nachgespielt.

**Noch nicht enthalten:** „Aktiv testen“ für Experimente, die neue Kandidatenbewertung mit zwei Prozentwerten, die Digitalanzeige in der Selbsteinrichtung, Infrarot-Nachtsicht als Blitz, die neu geordneten Einstellungen und das überarbeitete Handbuch mit Bildschirmfotos.

## 0.4.4

Nachkontrolle direkt nach 0.4.3: Die Einrichtung lief weiter den strengen Weg.

- **Die einfache Einrichtung gilt jetzt bei jeder Vergleichsgenauigkeit.** Steht sie auf „Volle Kubikmeter“ oder einer Nachkommastelle, verlangte die Einrichtung ohne Referenzwert trotzdem alle drei Nachkommastellen, also auch die schnell laufende letzte Rolle. Sie bestätigte dann nie. Jetzt genügen bei jeder Einrichtung und Selbstreparatur eines Zählers mit drei Nachkommarollen die ersten zwei Nachkommastellen; die Korrekturen aus 0.4.2 und 0.4.3 greifen damit auch hier.
- **Debug-Protokoll:** Der Start einer Einrichtung zeigt die Vergleichsgenauigkeit und die Art der Einrichtung.

## 0.4.3

Nachkontrolle direkt nach 0.4.2: Die Einrichtung las das Zählwerk richtig („10501.50?“), bestätigte es aber nicht.

- **Die Korrekturen aus 0.4.2 gelten auch, wenn zwei Nachkommastellen verglichen werden.** Das ist die Voreinstellung nach einem Werksreset. Bisher bekam nur die Einstellung mit drei Nachkommastellen die einfache Einrichtung, mit zwei lief der strenge Weg: 15 Lesungen je Bild und keine Bestätigung.
- **Gespeicherte Rahmen früherer Läufe werden bei einer neuen Einrichtung nicht mehr verwendet.** Nach dem Umhängen der Kamera lasen sie nur Unsinn oder wurden sogar wieder gewählt. Rahmen einer älteren App-Version werden nie übernommen.
- **Rahmen bleiben bei dem Winkel, für den sie eingepasst wurden.** Der Winkelvergleich bevorzugte bei gleicher Lesung die kleinere Drehung (z. B. −9° statt −12°). Die Rahmen blieben dabei stehen und saßen an den äußeren Rollen eine halbe Ziffer zu hoch oder zu tief.
- **Debug-Protokoll zeigt je Einrichtungsbild, welcher Rahmen was gelesen hat** (bis zu 24 Lesungen mit Verfahren, Ausschnitt, Winkel, Leseprofil), dazu Teil-Treffer und die Art der Einrichtung.

## 0.4.2

Ausgelöst am 21.11.2026: Nach einem Werksreset lief die Einrichtung in den Timeout, die Automatik las nichts mehr. Nachgestellt mit echten Kamerabildern.

- **Rahmen folgen dem Zähler statt einem gleichmäßigen Raster:** Die roten Nachkommarollen stehen weiter auseinander als die schwarzen, und eine schräg hängende Kamera vergrößert den Abstand zusätzlich. Die Rahmen bekommen jetzt ein eigenes Raster mit wachsendem Ziffernabstand, werden nach rechts breiter und folgen einer leicht ansteigenden Zeile. Rollen ohne lesbare Ziffer (Spiegelung, Rolle dreht gerade) setzt das Raster, nicht mehr ein gleichmäßiger Abstand.
- **Letzte Rolle nicht mehr am Bildrand:** Der Ausschnitt des Zählwerks endete genau an der letzten Rolle, ihr Rahmen saß auf der Kante. Der Ausschnitt lässt jetzt links und rechts Platz.
- **Rahmen sitzen in der Höhe auf den Ziffern:** Ein zu hoch sitzender Rahmen zeigte die helle Fensterkante über einer unten abgeschnittenen Ziffer. Die Texterkennung las dann eine 1 als 4 („40501“ statt „10501“, im Protokoll der Nacht vielfach zu sehen). Die Höhe jedes Rahmens wird jetzt an den Ziffernstrichen ausgerichtet.
- **Einrichtung, während eine Rolle dreht oder zwischen zwei Ziffern steht:** Fließt Gas (oder bleibt die zweite Nachkommarolle genau zwischen zwei Ziffern stehen), zählt ein Bild trotzdem, wenn alle anderen Stellen übereinstimmen. Nach vier solchen Bildern wird der Ausschnitt vorläufig gespeichert, statt nach 20 Minuten abzubrechen.
- **Kein verschobener Rahmen mehr durch drehende Rollen:** Las die Einrichtung eine Stelle erst in einem leicht verschobenen Rahmen, wurde dieser verschobene Rahmen gespeichert. Bei einer drehenden Rolle zeigte er die nächste Ziffer und saß danach dauerhaft daneben. Die gelesene Ziffer zählt weiter, der Rahmen bleibt an seinem Platz.
- **Einrichtung deutlich schneller:** Die Ziffern einer Zeile werden nebeneinander gelesen (je Prozessorkern eine, höchstens vier). Liest das gefundene Zählwerk vollständig, entfallen die übrigen Kandidaten und der Winkelvergleich für dieses Bild (vorher 18 Lesungen je Bild, jetzt 5).
- **Zählwerk wird auch gefunden, wenn zwei oder drei Nachkommarollen gerade drehen.**
- **Unmögliche führende Ziffer wird nicht mehr geglaubt:** Zwischen dem letzten bestätigten Stand und dem höchstmöglichen Stand stehen die vorderen Ziffern fest. Liest die Texterkennung dort genau eine andere Ziffer und stimmen mindestens zwei weitere, wird die Stelle aus dem möglichen Bereich ergänzt.
- **Selbstreparatur, die auf kleinen Rechnern wirklich fertig wird:** Sie startet nach 40 Minuten fehlgeschlagener Lesungen (vorher zwei Stunden), hat zehn Minuten und 40 Versuche (vorher vier Minuten und 20, das waren zwei Bilder), bestätigt wie die Einrichtung mit zwei Nachkommastellen und versucht es alle zwei Stunden erneut, solange die Lesungen scheitern.
- **Ein besserer Rahmen behält seinen besten Wert:** Las derselbe Rahmen auf einem späteren Bild schlechter, wurde sein früherer, besserer Prozentwert überschrieben (z. B. auf 75 %) und er rutschte in der Kandidatenliste nach hinten oder fiel heraus. Jetzt zählt der beste Wert über alle Bilder; nur die Zusatzprüfung mit weiteren Leseprofilen auf demselben Bild darf ihn noch senken.
- **Treffer auch mit einer Nachkommastelle weniger:** Lesen beide Leseprofile alle Vorkommastellen und eine Nachkommastelle gleich (z. B. 10494,2), zählt das als Treffer für das Zählwerk in der Kandidatenliste und bei der Wahl des besten Rahmens.
- **Kein Dauer-Warnhinweis im 7-Ziffern-Betrieb:** Solange die 8. Ziffer im Hintergrund gesucht wird, gilt der Vergleich von zwei der drei Nachkommastellen als Normalbetrieb.

## 0.4.1

- **Kandidatenliste zeigt jedes Zählwerk mit Treffern:** Rahmen mit Treffern fielen aus der Liste, sobald fünf andere Rahmen mit höherem Prozentwert (aber ohne Treffer) kamen – die Liste wurde nur aus diesen fünf Plätzen gebaut. Jetzt steht jedes Zählwerk mit Treffern immer in der Liste, mit seinem besten Rahmen, Winkel und zuletzt gelesenem Wert. Sortiert wird nach Treffern, dann nach Prozent.

## 0.4.0

- **Einrichtung misst die Schräglage zuerst:** Vor jeder Texterkennung bestimmt die App die Neigung des Zählwerks im Bild (ca. 0,2 s) und sucht zuerst dort und ±1°/±2° daneben. Ein um −14° gedrehter Zähler wird so gleich auf dem ersten Bild gefunden, statt dass das Winkelraster ihn erst nach vielen Bildern erreicht.
- **Ein Zählwerk, ein Eintrag:** Rahmen desselben Zählwerks (höchstens ±2° Unterschied, mindestens 80 % Überlappung) werden zusammengefasst. Ihre Treffer zählen pro Bild gemeinsam, die Kandidatenliste zeigt „n Treffer“ und „n ähnliche Rahmen zusammengefasst“. Ein Rahmen mit Treffern fällt nicht mehr aus der Liste, und der gerade bestätigte Rahmen steht immer darin.
- **Der beste Rahmen wird gespeichert, nicht der erste:** Lesen mehrere Rahmen desselben Zählwerks über mindestens zwei Bilder unterschiedlich gut, speichert die Einrichtung den mit den meisten sicher gelesenen Stellen (z. B. −14° statt −12°).
- **Schwache Kandidaten nur als Suchhilfe:** Rahmen unter der Bestätigungsschwelle (z. B. 70–75 %) werden nicht mehr einzeln bestätigt, sobald ein anderer Rahmen die Schwelle erreicht; sie stehen als „nur Suchhilfe“ in der Liste.
- **Gemeinsamer Vorfilter, schnellere Auswertung:** Sobald die Größe des Zählwerks bekannt ist (bewährter Rahmen, bestätigter Kandidat oder zwei Treffer), werden viel kleinere Zeilen (Seriennummer, Kleingedrucktes) und weit verdrehte Rahmen ohne Texterkennung verworfen und unter „Verworfen (n)“ mit Grund angezeigt. Vierteldrehungen werden nur noch ohne bekannte Größe probiert. Liest das erste Leseprofil kaum Ziffern, entfällt das zweite, und der Winkelvergleich läuft nur für lesbare Kandidaten – das spart auf langsamen Rechnern viele Sekunden je Bild.
- **Automatik-Nachprüfung dreht zuerst, dann verschiebt sie senkrecht:** Bleiben hintere Stellen unklar, prüft die App auf dem schon vorhandenen Bild zuerst den gespeicherten Winkel ±1° und ±2°, danach die Rahmen der Nachkommastellen 2–6 px nach oben und unten. Was auf einem Bild nicht mehr fertig wird, setzt sie beim nächsten Automatikbild fort; die Anzeige sagt z. B. „Winkel −1° (3 von 10, wird beim nächsten Bild fortgesetzt)“.
- **Zeitbudget nach diesem Rechner:** Die Nachprüfung misst die Dauer je Lesung (gleitender Mittelwert) und plant danach 25–60 s und die Zahl der Versuche je Bild. Im Debug-Protokoll stehen `budget`, `read_s` und der Plan (`plan`).
- **Stille Selbstverbesserung:** Liest ein anderer Winkel oder eine senkrecht verschobene Rahmenlage über mindestens drei Bilder messbar besser (im Mittel mehr sicher gelesene Stellen, auf mindestens zwei Bildern besser, nie ein widersprechender Wert), wird sie dauerhaft gespeichert. Die bisherige Einstellung bleibt als Rückfallebene; nach zwei Fehlprüfungen kehrt die App zu ihr zurück. Debug-Protokoll: `optimize_saved` (alt/neu, Grund) und `optimize_rollback`.
- **Eigene Ziffernbibliothek (Experiment 2):** Aus jeder bestätigten Ablesung merkt sich die App die Form der sicher gelesenen Ziffern dieses Zählers. Bleibt eine Stelle (z. B. die erste Nachkommastelle „8“) unklar, wird sie nur ergänzt, wenn sie eindeutig einer gelernten Ziffer gleicht und die allgemeinen Vorlagen nicht widersprechen; Gegenprüfung mit zweitem Bild und Durchfluss-Plausibilität bleiben. Keine Extrabilder. Die Bibliothek wird beim Werksreset gelöscht. Debug-Protokoll: `library`.
- **Oberfläche:** Experimentelle Funktionen (Schattenbetrieb) jetzt auch im Einrichtungsassistenten; „Die letzten Leseversuche“ bleiben nach der Prüfung offen sichtbar, bis die nächste beginnt; Einstellungen „Automatische Prüfung“ als gleichmäßiges Raster mit Hilfetexten unter den Feldern; Aufklappbereiche mit drehendem Pfeil und Hover-Stil klar erkennbar; Kandidatenliste mit Treffern, Zusammenfassung, „nur Suchhilfe“ und „Verworfen (n)“.
- **Debug-Protokoll:** Ein Werksreset wird jetzt vermerkt (`factory_reset`).

## 0.3.4

- **Einrichtung sucht feiner um den passenden Winkel:** Das Winkelraster reicht jetzt in kleinen Schritten bis ±20° (bisher Sprung von 12° auf 18°, −14° fehlte), und rund um den Winkel, der schon am besten las (z. B. −12°), sucht die Einrichtung in 1°-Schritten weiter (−13°, −14°). Die Suche nach dem dunklen Ziffernfenster läuft im ganzen Bereich bis ±20°.
- **Keine ±90°/180°-Rahmen mehr, wenn das Zählwerk schon gefunden ist:** Rechte Winkel gehören nicht mehr zum normalen Suchraster. Die Einrichtung probiert sie beim ersten Bild nur noch, wenn kein aufrechter Rahmen die Ziffern schon weitgehend las (bei Kameras ohne Vergleichswert) – vorher kostete das bei drehender letzter Rolle viele Minuten.

## 0.3.3

- **Auch die zweite Nachkommastelle wird ergänzt:** Bei drei Nachkommastellen ergänzt die App wie in 0.3.2 nun auch eine unklare zweite Nachkommastelle (heute 18:31 „10493,1?3“ drei Minuten nach bestätigten 10493,193), wenn mit dem gelernten Durchfluss nur ein Wert möglich ist. Die schnellste, zuletzt verglichene Rolle und die Vorkommastellen werden nie so ergänzt.
- **„Experimentell · Mehrere Zähler“ entfernt:** Das Textfeld beobachtete nur andere Home-Assistant-Sensoren und rechnete daraus Verbrauch – das kann Home Assistant selbst (Verbrauchszähler-Helfer, Energie-Dashboard), und es hatte nichts mit weiteren Kamera-Zählern zu tun. Feld, Abfrage und Hintergrunddienst sind weg; frühere Einträge werden nicht mehr beachtet und beim Zurücksetzen auf Werkseinstellungen gelöscht. Echte mehrere Zähler (eigene Kamera, eigene Rahmen und Historie) bleiben Ziel für Version 1.0 und bekommen dann einen Assistenten.

## 0.3.2

- **Hintergrundsuche ohne Extrabilder:** Die Suche nach der 8. Ziffer, die Rahmen-Nachsuche und die Feinjustierung nach der Einrichtung werten jetzt nur noch die Bilder der normalen automatischen Prüfungen mit aus. Sie fordern keine eigenen Bilder (und keinen zusätzlichen Blitz) mehr an – bisher kam nach der Einrichtung alle 13 Sekunden ein Extrabild. Die Restzeit-Anzeige („noch höchstens … min“) und der Zeitbalken entfallen; stattdessen steht dort „läuft nebenbei mit den normalen Prüfbildern mit“.
- **Erste Nachkommastelle zuverlässiger:** Ist nur die erste Nachkommastelle unklar (z. B. „10492,?5“) und kommt seit dem zuletzt bestätigten Stand (10492,80) mit dem gelernten Durchfluss nur ein Wert in Frage, ergänzt die App die Stelle (10492,85). Der Durchfluss wird aus den bestätigten Ablesungen der letzten 7 Tage gelernt (doppelter Höchstwert, mindestens 1,5 m³/h, nie über der eingestellten Grenze) und erst nach 12 Messungen genutzt. Die Gegenprüfung mit einem zweiten Bild bleibt. Debug-Protokoll: `method: slow_roller`.
- **„Letzter bestätigter Abgleich“ bleibt gefüllt:** Er zählt jetzt auch Ablesungen, die mit einem zweiten Bild gegengeprüft wurden, und die Bestätigung aus der Einrichtung. Ein vorübergehender Wechsel der verglichenen Nachkommastellen löscht ihn nicht mehr. Steht dort „–“, erklärt ein Hinweis beim Darüberfahren den Grund.

## 0.3.1

- **Einrichtung bestätigt das gefundene Zählwerk wieder (kritisch):** Jede fein nachjustierte Fassung desselben Rahmens (z. B. −12° statt −13°, Ziffernrahmen leicht verschoben) galt bisher als neuer Kandidat und setzte die Bestätigungen zurück – heute 16 Bilder mit richtiger Lesung (10492,09 → 10492,18 …), aber 0 von 3 Bestätigungen und Abbruch nach 20 Minuten. Jetzt zählt jedes Bild desselben Zählwerks (Außenrahmen ≥ 80 % deckungsgleich, Drehung ±2°, gleiche Ziffernzahl) als Bestätigung; die Zählerstandsfolge muss weiterhin zum möglichen Durchfluss passen, sodass ein versetzter Rahmen nicht bestätigt wird.
- **Abgebrochene Einrichtung startet nach dem Update von selbst neu:** Ist die letzte Selbsteinrichtung am Zeitlimit gescheitert und hat die Automatik seitdem nichts sicher gelesen, beginnt die App nach dem Update einmal selbst eine neue Einrichtung – auch wenn noch ein alter Rahmen gespeichert ist. Niemand muss etwas antippen.
- **Keine 30-Minuten-Pause mehr, während die Lesefehler-Korrektur sammelt:** Liegt eine Ablesung nur unter einem vermutlich falsch gebuchten Stand und passt zur laufenden Korrektur, zählt sie nicht mehr als Fehlprüfung. Die Automatik prüft im normalen kurzen Takt weiter und schließt die Korrektur nach 15 Minuten ab, statt eine halbe Stunde zu pausieren (heute 13:57–14:41).
- **Schutz gegen falsche „Korrekturen“:** Ein niedrigerer Stand wird nur dann als Korrektur gesammelt, wenn er höchstens 2 m³ oder das Doppelte des möglichen Durchflusses seit dem gespeicherten Stand darunter liegt. Ein um eine Stelle versetzter Rahmen („04912…“ statt „10491…“) kann so nie den Zählerstand ersetzen; solche Ablesungen bleiben normale Fehlprüfungen.
- **Bewährter Rahmen aus älteren Versionen bleibt Startpunkt:** Ein vor 0.2.10 gespeicherter Rahmen wird auch dann zuerst geprüft, wenn sich seitdem eine Einstellung ohne Einfluss auf das Bild geändert hat (passende Ziffernzahl vorausgesetzt). Die Einrichtung bestätigt ihn wie bisher an frischen Bildern. Neue Einträge merken sich zusätzlich die Kamera.

## 0.3.0

- **„So weit ist die Einrichtung“:** Während der Selbsteinrichtung zeigt die Übersicht oben eine senkrechte Fortschrittsliste aller Arbeitsschritte: Kamerabild holen · Zählwerk finden · Rahmen und Drehung prüfen · Rahmen bestätigen (n/3) · Einrichtung speichern · im Hintergrund: letzte Stelle verfeinern (optional). Erledigte Schritte bekommen ein Häkchen und ein kurzes Ergebnis (z. B. „2 Bilder“, „beste Übereinstimmung 88 %“), der laufende Schritt ist hervorgehoben und nennt in Klartext, was gerade passiert („Rahmen 2 von 4 · Drehung −13° · 1 von 3 Bestätigungen“), ausstehende Schritte sind grau. Darunter eine kleine Statistik (Bilder, getestete Rahmen, bisherige Dauer, beste Übereinstimmung). Ohne Animation bei „Bewegung reduzieren“.
- **Gefundene Rahmen immer sichtbar:** Die Kandidatenliste steht während der Einrichtung aufgeklappt unter der Fortschrittsliste – je Rahmen Nummer, Drehung, Übereinstimmung und letzte Lesung; der gerade geprüfte Rahmen ist hervorgehoben.
- **Prüfdetails ausgeklappt mit Ziffern je Versuch:** Während einer automatischen Prüfung sind die Prüfdetails aufgeklappt (wer sie zuklappt, behält das) und zeigen eine kleine Tabelle: Spalten = Ziffernstellen (Vorkomma/Nachkomma getrennt, nicht verglichene Stellen blass), Zeilen = Versuche, darunter das Ergebnis je Stelle (grün einig, gelb abweichend, rot unklar). Auf dem Handy seitlich scrollbar.
## 0.2.10

- **Kein falscher Kubikmeter mehr bei uneinigen Lesungen:** Heute Mittag lasen 3 von 5 Lesungen eines Bildes 10491,4 und 2 von 5 10490,4 – die App nahm die Mehrheit, der Zähler stand aber bei 10490,6. Widersprechen sich Lesungen bei einer Vorkommastelle mit mindestens zwei Stimmen je Ziffer, bleibt die Stelle jetzt offen (lieber unklar als falsch). Ausnahme: eine Rolle, die gerade weiterdreht (rechts daneben steht 9 oder 0). Der zu hohe Stand korrigiert sich über die vorhandene Lesefehler-Korrektur (nach drei stimmigen niedrigeren Ablesungen über mindestens 15 Minuten); dafür werden niedrigere Ziffern nicht mehr als „unmöglich“ ausgeblendet, wenn der gespeicherte Stand selbst falsch ist; zu viel gebuchter Verbrauch wird nicht doppelt gezählt, die nächsten Buchungen gleichen ihn aus.
- **Kamera zu dunkel eingestellt? Die App regelt nach:** Bleibt das Bild auch mit eingeschaltetem Blitz deutlich dunkler als gewohnt, erhöht die App die Verstärkung der Kamera (ESPHome-Regler am selben Gerät, z. B. „Verstärkung“) in kleinen Schritten, höchstens alle 5 Minuten und höchstens bis 20. Debug-Protokoll: `exposure_adjust`. Vorher wartet sie nach einem dunklen Bild ein zweites Mal etwas länger auf den Blitz.
- **Zählerstand-Sensor bleibt nach einer Einrichtung verfügbar:** Bis zur ersten neuen Ablesung zeigt `sensor.rf1_ocr_zaehlerstand` den zuletzt gebuchten Stand (`is_fallback: true`) statt „nicht verfügbar“.
- **Bewährter Rahmen geht nicht mehr verloren:** Der zuletzt bewährte Rahmen gilt jetzt für dieselbe Kamera und dieselbe Ziffernzahl – unabhängig von Bildquellen-Modus, Vergleichssensor, Licht, Ziffernfarbe oder Anzeigeart. Bisher reichte eine solche Änderung im Assistenten, und die nächste Einrichtung begann wieder bei „Ziffernreihe finden“ (`known_good: false`).
## 0.2.9

- **Bilder ohne Blitz erkennen und neu aufnehmen:** Die App merkt sich, wie hell Bilder mit Blitz normalerweise sind. Ist ein Bild deutlich dunkler (Licht noch nicht an oder kurz vorher von außen ausgeschaltet, z. B. durch einen „Blitz dauerhaft an“-Schalter am ESP), schaltet sie das Licht ein, wartet und nimmt sofort ein neues Bild. So wird aus einem dunklen Bild keine Fehlprüfung („1????.???“) mehr. Das gilt für Prüfungen, Einrichtung und Vorschau.
- **Funktionierender Rahmen bleibt Ausgangspunkt:** Jede mit einem zweiten Bild bestätigte Prüfung merkt sich den Rahmen als „bewährt“. Wird die Einrichtung erneut gestartet (auch über den Assistenten), prüft sie diesen Rahmen zuerst, statt bei null zu beginnen. Bisher geschah das nur nach bestimmten Einrichtungen, darum begann die Einrichtung heute früh wieder mit „Ziffernreihe finden“.
- **Debug-Protokoll:** Jeder Start einer Einrichtung oder Hintergrundsuche wird mit Auslöser protokolliert (`setup_start`: Nutzer, Update, Wiederholung, Selbstreparatur, 8. Ziffer, Rahmen-Nachsuche), dunkle Bilder als `dark_picture`.
## 0.2.8

- **Neu-suchen-Knopf auf dem Handy wieder klein:** Im Einrichtungsassistenten zog eine Regel für schmale Bildschirme den Knopf ↻ neben „In Home Assistant gefunden“ auf volle Breite; die Auswahlliste war kaum noch zu sehen. Der Knopf ist jetzt immer 44 × 44 px groß, die Liste nutzt den Rest der Zeile.
## 0.2.7

- **Geräte neu suchen:** Im Einrichtungsassistenten steht neben „In Home Assistant gefunden“ ein kleiner Knopf ↻ („Neu suchen“). Antwortet Home Assistant gerade nicht (z. B. direkt nach einem Neustart) oder ist die Liste leer, sucht die App nach einigen Sekunden einmal selbst erneut und sagt, wenn Home Assistant nicht erreichbar ist.
## 0.2.6

- **Versionsnummer unten auf jeder Seite:** Übersicht, Einstellungen, Werkzeuge und Einrichtung zeigen unten dezent „AI Meter Reader 0.2.6“ mit Link zu den Änderungen.
## 0.2.5

- **Lieber unklar als falsch:** Am Kamerabild von heute Nacht liest die Texterkennung eine unscharfe 6 in mehreren Einstellungen übereinstimmend als 5 und eine unscharfe 7 als 4. Die Ziffernvorlagen sahen jeweils die richtige Ziffer vorn, wurden aber überstimmt. Jetzt gilt: Liegt die gelesene Ziffer in den Vorlagen deutlich hinter der besten (bzw. bei 5/6 schon knapp), bleibt die Stelle offen. Auch die Rahmenverschiebung übernimmt eine Ziffer nur noch, wenn die Vorlagen keine andere Ziffer klar bevorzugen (1/7 ausgenommen, die verwechseln die Vorlagen selbst).
## 0.2.4

- **Unklare Nachkommastellen werden wieder per Rahmenverschiebung gerettet:** Bei Kameras galt für die ganze Prüfung ein Zeitfenster von 20 Sekunden. Seit die Ziffernvorlagen mitlesen, war es nach zwei, drei Lesungen aufgebraucht, und die Verschiebung einzelner Rahmen startete gar nicht mehr („Versuch 5 von 15“). Sie liest das schon aufgenommene Bild und bekommt jetzt ein eigenes Budget von 25 Sekunden. Rahmen der Nachkommastellen werden dabei weiter seitlich verschoben (bis zu einem Viertel der Rahmenbreite), und der rote Rand des Nachkommafelds gilt nicht mehr als „abgeschnittene Ziffer“. Am Kamerabild von heute Nacht wird die 1 an der 7. Stelle so gelesen, die vorher nie erkannt wurde.
- **Keine 7 statt 1:** Die Ziffernvorlagen halten die 1 dieses Zählers (mit langer Fahne) leicht für eine 7. Zwischen 1 und 7 übernimmt die App eine Vorlage jetzt nur noch bei deutlichem Abstand.
- **Debug-Protokoll:** Neues Feld `recovery` je Prüfung – ob die Rahmenverschiebung versucht wurde, warum nicht, mit welchem Ergebnis und wie lange.
## 0.2.3

- **Funktionierende Einrichtung bleibt erhalten:** Ein Tippen auf einen vorgeschlagenen Ziffernbereich im Vorschaubild startet die Selbsteinrichtung nicht mehr sofort neu, sondern markiert den Bereich nur; gestartet wird erst mit dem Knopf darunter. Startet eine neue Einrichtung trotzdem, prüft sie den zuletzt bestätigten Rahmen immer zuerst – auch wenn ein anderer Suchbereich gewählt ist. So setzt sich kein Rahmen auf dem Gehäuserand durch, solange der alte Rahmen weiter liest.
- **Richtige Stelle im Hinweis:** „Die Suche nach der 8. Ziffer wird automatisch wiederholt“ statt „1. Ziffer“, wenn gerade nur eine Ziffer im Hintergrund gelesen wird.
## 0.2.2

- **Blitzreflex nie als Ziffer lesen:** Die erste Automatik nach der Einrichtung zeigte, dass die Texterkennung in der überstrahlten Stelle eine 7 oder 5 „erfindet“. Eine Stelle unter dem Reflex wird jetzt gar nicht mehr gelesen und nur aus dem letzten bekannten Stand ergänzt. Der Reflex wird zusätzlich auch bei eng gezeichneten Ziffernrahmen erkannt.
## 0.2.1

- **Unscharfe Ziffern lesen (Härtetest mit absichtlich unscharfer, schräger Kamera und Blitzreflex):** Neben der Texterkennung vergleicht die App jede Ziffer mit unscharf gerechneten Ziffernvorlagen. Liest Tesseract eine Stelle nicht, übernimmt die App die Vorlage nur bei klarem Abstand zur zweitbesten Ziffer; widerspricht die Vorlage einer gelesenen Ziffer deutlich, bleibt die Stelle offen. An den Kamerabildern des Härtetests werden die 0 und die 8 jetzt gelesen, die vorher nie erkannt wurden.
- **Verdeckte und unsichere Vorkommastellen aus dem letzten bekannten Stand:** Fehlen danach noch Vorkommastellen (z. B. unter dem Blitzreflex), ergänzt die App sie aus dem zuletzt bekannten Zählerstand und dem maximalen Durchfluss – nur wenn genau ein Wert passt oder die Vorlagen einen Wert klar bevorzugen. Das hilft der Selbsteinrichtung und der Automatik; die übliche Gegenprüfung mit zwei Bildern bleibt.
## 0.2.0

- **Ziffernrahmen auf die Ziffer zentriert:** Die Einrichtung rückt jeden Rahmen seitlich auf die hellen Striche der Ziffer. Bisher konnte ein Lichtreflex den Rahmen so verschieben, dass eine 8 halb abgeschnitten war.
- **Spiegelung selbst erkennen (Fire and Forget):** Überstrahlt der Blitz dauerhaft dieselbe Ziffer, schließt die Selbsteinrichtung mit den übrigen Ziffern ab und merkt sich die verdeckte Stelle wie eine markierte Spiegelung. Die Automatik ergänzt sie aus dem letzten bestätigten Stand, wenn nur ein Wert zum maximalen Durchfluss passt; sonst fragt die Übersicht einmal nach dem aktuellen Zählerstand.
- **Experimentelle Funktionen im Schattenbetrieb:** Neuer Schalter (standardmäßig aus) mit Häkchen je Experiment. Erstes Experiment: Perspektivkorrektur (Kippung). Gelesen wird nur bei freier Rechenleistung, es zählt nur das bewährte Ergebnis; das Debug-Protokoll speichert beide (`experiment`). Endpunkt `/testbild-streifen` (nur mit Experimentiermodus) liefert den ausgeschnittenen Ziffernstreifen als Base64.
- **Fehler melden:** Knopf unter Werkzeuge → Debug-Protokoll und Link im Hinweis bei wiederholten Fehlprüfungen; öffnet ein vorausgefülltes GitHub-Issue ohne private Daten. Issue-Vorlage im Repository.

## 0.1.26

- Fire and Forget: Findet die Selbsteinrichtung nach drei schnellen Wiederholungen noch keinen sicheren Rahmen, versucht die App es danach stündlich von selbst erneut, statt stehen zu bleiben. Wird die Kamera später scharfgestellt oder die Spiegelung des Blitzes beseitigt, richtet sich die App ohne Antippen ein. Der Hinweis nennt die häufigsten Ursachen (unscharfes Bild, Spiegelung auf den Ziffern).

## 0.1.25

- Zählwerk mit ESPHome-Kameras finden: Die Selbsteinrichtung sucht das Zählwerkfenster jetzt zuerst über die hellen Ziffern selbst (lokaler Kontrast) statt nur über ein dunkles Fenster. Ein Lichtreflex auf einer Ziffer, der rote Nachkommabereich, ein Strichcode oder die Seriennummer darunter stören nicht mehr. Die Schräglage der Ziffernreihe wird gemessen und das Bild vor dem Lesen gerade gedreht.
- Ziffernrahmen im gefundenen Fenster werden auch bei dunklem, ungleichmäßig beleuchtetem Bild an die Ziffern angepasst.
- Fire and Forget: Nach einem App-Update startet die Selbsteinrichtung einmal von selbst neu, wenn noch kein bestätigter Rahmen vorliegt. Eine laufende Automatik bleibt unberührt.

## 0.1.24

- Blitz der Kamera standardmäßig an: Bei ESPHome- und Home-Assistant-Kameras sucht die App selbst das Licht, das zum selben Gerät gehört (z. B. die Blitz-LED des ESP), und schaltet es für jede Aufnahme ein. Neuer Schalter „Blitz der Kamera verwenden“ (Standard an). Ein eingetragenes externes Licht hat Vorrang.

## 0.1.23

- „Licht für die Aufnahme“: Der Beispieltext im leeren Feld sah wie ein eingetragener Wert aus („light.esp_gaszaehler_blitz“). Jetzt steht dort „leer = ohne Licht, z. B. light.kamera_blitz“.

## 0.1.22

- Licht für die Aufnahme bleibt nicht mehr an: Nach dem Ausschalten liest die App den Zustand zurück und wiederholt den Befehl bis zu viermal, wenn das Licht noch „an“ meldet. Ein ausgelasteter Kamera-ESP hatte „Licht aus“ verzögert oder gar nicht umgesetzt.
- Anleitung: ESPHome-Beispiel mit Abschaltung nach 30 Sekunden im ESP selbst, aktueller Bildrate (Standbilder höchstens eine Sekunde alt) und ohne Drehung/Spiegelung durch ESPHome.

## 0.1.21

- Blitzlicht für Home-Assistant- und ESPHome-Kameras: Neues Feld „Licht für die Aufnahme“ bei der Bildquelle (Assistent und Einstellungen). Die App schaltet das Licht wie AI on the Edge für jede Aufnahme kurz ein, wartet 1,5 Sekunden, holt das Bild und schaltet es wieder aus – auch wenn der Abruf fehlschlägt. Ein Licht, das vorher schon an war, bleibt an.
- Anleitung: ESPHome-Konfiguration für die ESP32-CAM mit Blitz-LED als Licht-Entität.

## 0.1.20

- Laufendes Gas: Sind die Vorkommastellen und die erste Nachkommastelle sicher und nur die letzten zwei verglichenen Stellen unklar (z. B. „10482.8??“), bestätigt die App diese Prüfung mit zwei Nachkommastellen weniger, statt sie scheitern zu lassen. Gebucht wird nur bis zur bestätigten Stelle. Scheitert die Prüfung trotzdem, zählt sie wie bei einer drehenden letzten Rolle nicht für die Pause.
- Adaptives Prüfintervall für alle Bildquellen: Die App lernt den Durchfluss jetzt auch aus Ständen, die mit einem zweiten Bild bestätigt wurden, und prüft früher, wenn eine Rolle bald umspringt. Bisher nur bei AI on the Edge / SLFork. Neue Installationen und Werksresets haben es eingeschaltet; bestehende Einstellungen bleiben.

## 0.1.19

- Einrichtung schneller und ohne Unsinn: Liest ein Kandidat das Zählwerk schon gut (mindestens die eingestellte Übereinstimmung, z. B. 88 %), prüft die App Kandidaten ohne Erkennung (0 %) oder mit mehr als 40 Prozentpunkten Abstand nicht mehr intensiv nach, etwa um 90° gedrehtes Kleingedrucktes oder die Seriennummer.
- Hinweis zur Grobprüfung: „Grobprüfung: Die App testet mehrere feste Rahmen und Winkel und schaltet danach auf die Feinjustierung um …“.

## 0.1.18

- Winkel nach der Einrichtung: Misst die Einrichtung eine Schräglage über ±0,5°, behält sie wie bisher höchstens ±0,5° als Feinwinkel und gibt den Rest als Startwert an die laufende Schräglagenkorrektur. Die ersten automatischen Prüfungen arbeiten so sofort mit dem gemessenen Winkel, statt sich über viele Prüfungen heranzutasten (Beobachtung: −0,5° gespeichert, −1,5° gemessen, die 8 wurde als 6 gelesen).
- Nachprüfung lernt mit: Rettet ein leicht verschobener Rahmen eine Prüfung, wird diese Verschiebung als Kandidat an die lokale Feinausrichtung übergeben. Gespeichert wird sie wie dort erst nach drei frischen Bildern mit zwei verschiedenen Zählerständen; bei Fehlprüfungen nimmt die App sie zurück.
- Einrichtung ohne Ergebnis: Endet eine selbst gestartete Einrichtung ergebnislos, startet die App sie nach 5 Minuten automatisch neu (höchstens dreimal), statt dauerhaft auf „wartet auf Einrichtung“ zu stehen.
- Hinweis bei der Suche nach der 8. Ziffer: „(noch höchstens 4 min)“ statt „Noch höchstens 4 von 4 min“.

## 0.1.17

- Debug-Protokoll für die Selbsteinrichtung: Je ausgewertetem Bild ein Eintrag `setup_image` mit Anzahl der Bildanforderungen, verworfenen Doppelbildern, Abruffehlern, Abruf- und Auswertedauer, Bestätigungen und Lesestand; am Ende ein Eintrag `setup_end` mit Ergebnis und Dauer. Damit lässt sich klären, warum die Einrichtung manchmal nur alle paar Minuten ein neues Bild zählt.
- Texte überarbeitet (DE und EN): Statusmeldungen beschreiben, was die App tut, statt wie eine Aufforderung zu klingen („Nächstes Kamerabild wird angefordert …“ statt „Warte auf ein neues Kamerabild …“). Hinweise wie „Bitte … prüfen“ sind direkte Handlungshinweise („Prüfe …“).
- Veraltete Angabe korrigiert: Nach drei Fehlprüfungen pausiert die App für die eingestellte Zeit (Standard 30 Minuten), nicht mehr eine Stunde.
- Klarere Meldungen zur siebten Ziffer, zur gestörten Erkennung nach zwei Stunden, zum Zurücksetzen, zur Stundenverteilung im Verbrauch und zu Leseprofilen.

## 0.1.16

- Texte nach der Einrichtung: „In den nächsten 20 Minuten optimiert die App im Hintergrund noch Rahmen und Winkel.“ und „Optimierung läuft (noch höchstens X min): Alle Ziffern sind gelesen, die App verbessert noch Rahmen und Winkel.“ Die doppelte Minutenangabe entfällt; der Hinweis zu 2 von 3 Nachkommastellen steht jetzt am Ende.
- Texte überarbeitet: Statusmeldungen der Einrichtung als Zustand statt als Aufforderung („Ausschnitt und Drehung werden geprüft …“ statt „Prüfe …“), klarere Meldungen zu dritter Nachkommastelle, Rohbild-Fallback, Gegenprüfung und eingeschränkter Genauigkeit (DE und EN).

## 0.1.15

- **Schräglage pendelt sich dauerhaft ein:** Der gelernte Ausgleich bleibt erhalten, wenn die App einzelne Rahmen (z. B. die letzte Stelle) neu setzt; bisher begann er dann wieder bei null. Er korrigiert jetzt in kleineren Schritten (70 % der gemessenen Abweichung, ab 0,2°) und läuft dauerhaft weiter mit.
- **Mehr Messpunkte:** Gemessen wird über alle Ziffern bis zur vorletzten (bisher nur die Vorkommastellen). Ziffern, deren rechter Nachbar gerade 8 oder 9 zeigt, lässt die Messung aus – der Übertrag hebt sie schon leicht an.

## 0.1.14

- **Schneller wieder prüfen:** Nach einer Fehlprüfung prüft die App nach 2 statt 5 Minuten erneut, wenn der Rechner gerade Luft hat (Prozessorlast). Die Pause nach drei Fehlprüfungen ist jetzt einstellbar (Einstellungen → „Pause nach drei Fehlprüfungen“), Standard 30 statt 60 Minuten.
- **Keine Pause und kein „Bitte prüfen“, wenn nur die letzte Rolle unklar ist:** Dann war alles andere gelesen; die App schaut einfach bald wieder hin. Auch „Rahmen der letzten Stelle sitzt daneben“ ist kein gelber Warnhinweis mehr, weil die App das selbst behebt.
- **Ganze Rahmenreihe leicht verschieben:** Bleibt eine Prüfung unklar, versucht die App bis zu drei Mal, alle Rahmen gemeinsam ein Stück nach oben, unten oder zur Seite zu setzen. Übernommen wird ein Wert nur, wenn zwei Leseverfahren übereinstimmen, keine Ziffer angeschnitten ist und der Wert plausibel ist.
- **Hinweise führen zur Einstellung:** Ein Klick auf den Hinweis „… Fehlprüfungen … Nächster Versuch gegen …“ öffnet direkt die passende Einstellung.

## 0.1.13

- Meldung nach erfolgreicher Einrichtung: „Die Automatik läuft. In den nächsten 20 Minuten stimmt die App die Rahmen noch im Hintergrund fein ab.“ statt „… prüft sie häufiger“.
- **kWh im Einrichtungsassistenten:** Zustandszahl und Brennwert oder der fertige Umrechnungsfaktor lassen sich jetzt auch im Assistenten eintragen (aufklappbar, optional), nicht nur unter Einstellungen.
- Hinweis im Einrichtungsassistenten aktualisiert: Die dritte Nachkommastelle sucht die App nach der Einrichtung automatisch im Hintergrund und justiert die Rahmen selbst nach – nicht mehr „kann später intensiv gesucht oder manuell markiert werden“.

## 0.1.12

- **Schräglagenmessung korrigiert:** Sie misst nur noch innerhalb der Ziffernrahmen und erkennt helle Fensterkanten (Zeilen, die fast über den ganzen Rahmen leuchten) als solche. Vorher geriet die beleuchtete Kante des Zählwerkfensters mit in die Messung und ergab Werte wie 16°, die verworfen wurden – der Ausgleich blieb dadurch wirkungslos.

## 0.1.11

- **Neusuche des Rahmens wird angezeigt:** Sitzt der Rahmen der letzten Stelle neben der Rolle und sucht die App ihn im Hintergrund neu, steht das jetzt unter dem Zählerstand („… wird gerade im Hintergrund neu gesucht“, mit Restzeit). Danach steht dort zwei Stunden lang, wann der Rahmen automatisch neu gesetzt wurde.
- Debug-Protokoll: Die Schräglagenmessung schreibt jetzt bei jeder Prüfung den Messwert oder den Grund, warum nicht gemessen wurde.

## 0.1.10

- **Fehler behoben – Teiltreffer an der letzten Stelle:** Das Nachschieben fehlender Ziffern (0.1.5) konnte den Rahmen der letzten Rolle neben der Rolle lassen; eine angeschnittene 9 wurde als 4 gelesen und übernommen. Jetzt wird die letzte Rolle vor dem Nachschieben auf die Rollenmitte gesetzt (wie die Suche aus 0.1.4) und nur noch nach oben und unten verschoben.
- **Angeschnittene Ziffern werden nicht mehr gelesen:** Läuft eine Ziffer in einem verschobenen Rahmen an den linken oder rechten Rand, verwirft die App diese Lesung – beim Nachschieben, bei der Suche nach der 8. Ziffer und bei deren Neusuche.
- Die langfristige Feinjustierung der Rahmen verschiebt die letzte Rolle nicht mehr seitlich.

## 0.1.9

- **Selbsteinrichtung zählt stabiler hoch:** Findet die Einrichtung dieselbe Ziffernreihe auf dem nächsten Bild wieder, nur ein paar Pixel oder ein Grad anders, zählt das jetzt als Bestätigung. Bisher galt das als neuer Rahmen, und die Zählung sprang auf 1/3 zurück. Absichtlich nachjustierte Rahmen zählen weiterhin neu.

## 0.1.8

- **Feinwinkel schon in der Selbsteinrichtung:** Die grobe Suche findet die Ziffern weiterhin in ganzen Grad. Für jeden gefundenen Rahmen misst die Einrichtung auf den Einrichtungsbildern zusätzlich die Schräglage der Ziffernreihe und speichert den Mittelwert als Feinwinkel (bis ±0,5°) gleich mit. Was darüber hinausgeht, gleichen die normalen Prüfungen aus.

## 0.1.7

- **Bilddrehung in 0,1°-Schritten:** z. B. −1,5° statt nur −1° oder −2°.
- **Schräglage automatisch ausgleichen:** Bei manuellem Ausschnitt misst die App bei jeder Prüfung, wie schief die Ziffernreihe liegt (Linie durch die Ziffernmitten, robust gegen eine drehende Rolle). Stimmen sieben Messungen überein und weichen sie um mindestens 0,3° ab, dreht sie das Bild fein nach (höchstens ±2°). Steht im Debug-Protokoll unter `tilt`.
- **Letzter Stand als Lesehilfe:** Vorkommastellen, die nach dem letzten bestätigten Stand und dem maximalen Durchfluss unmöglich sind, zählen nicht mehr mit. Beispiel 19.11.: `10478.65?` statt `1047?.65?`, weil die 8 manchmal als 6 gelesen wurde.
- **Verbrauch auch in kWh:** Unter Einstellungen Zustandszahl und Brennwert von der Gasabrechnung eintragen oder nur den fertigen Umrechnungsfaktor; dann gibt es zusätzlich `sensor.rf1_verbrauch_gesamt_kwh` für das Energie-Dashboard.
- **Kompaktere Formulare:** Auswahl- und Eingabefelder in Einstellungen, Werkzeugen und Einrichtung sind kleiner.
- **Ehrlicherer Fehlertext:** Sind nur einzelne Ziffern unklar, heißt es „Einzelne Ziffern waren nicht eindeutig lesbar. Die App versucht es automatisch weiter.“ statt des Rats, Kamera, Fokus und Licht zu prüfen.

## 0.1.6

- Nachschieben fehlender Ziffern jetzt für bis zu **drei** unklare Stellen (z. B. `1047?.?4?`). Kamera und Winkel ändern sich zwischen zwei Prüfungen praktisch nie; meist sitzen dann nur einzelne Rahmen leicht daneben. Weiterhin höchstens 10 zusätzliche Einzelziffer-Lesungen, und die übrigen Ziffern müssen sicher gelesen sein.

## 0.1.5

- **Fehlende Ziffern nachschieben:** Bleiben nach den OCR-Versuchen eine oder zwei Ziffern unklar (z. B. `10477.9??`), verschiebt die App nur deren Rahmen in kleinen Schritten und liest sie neu, bis beide mit zwei übereinstimmenden OCR-Profilen gelesen sind (höchstens 10 zusätzliche Einzelziffer-Lesungen). Übernommen wird der Wert nur, wenn er zum Vergleichs- bzw. Vorwert passt. Bisher ging das nur für genau eine Ziffer.
- **Präzisionsmodus als experimentell gekennzeichnet:** kurzer Hinweis, dass der Wert genau ist, die schnell laufende letzte Rolle aber oft nicht sicher erkannt wird.

## 0.1.4

- **8. Ziffer über die Rollenmitte:** Die Suche bestimmt zuerst waagerecht die Mitte der letzten Rolle (die etwas weiter entfernt sitzt als die übrigen Ziffern) und verschiebt den Rahmen danach nur noch nach oben und unten. Die Mitte wird nur verwendet, wenn das Verfahren auf demselben Bild die bekannte Nachbarziffer wiederfindet; sonst gelten die bisherigen Positionen.
- **Engerer Suchbereich:** keine Sprünge mehr um eine halbe Ziffernbreite zur Seite, die eine halbe Ziffer in den Rahmen holten und zu Teiltreffern führten.
- **Rahmen sitzt daneben:** Ist die letzte verglichene Stelle mehrmals hintereinander unklar, meldet die App nicht mehr „Rolle drehte sich gerade“, sondern „Rahmen der letzten Stelle sitzt daneben“ und sucht ihn im Hintergrund neu (höchstens einmal pro Stunde).
- **Ruhigere Hinweise:** Eine einzelne Fehlprüfung oder eine bestandene Prüfung mit Hinweis wird dezent angezeigt, ohne gelbe Warnung und ohne „Bitte prüfen“. Erst ab drei Fehlprüfungen in Folge wird der Hinweis deutlich.

## 0.1.3

- Restzeit der Hintergrundsuche nur noch einmal: „Noch höchstens 9 von 20 min“.
- Sieben-Ziffern-Modus gilt als normaler Betrieb: grünes „Alles OK. Die 8. Ziffer wird noch abgesichert.“ statt gelber Warnung; der doppelte Optimierungstext im Automatik-Kasten entfällt.
- Meldungen wie „Einrichtung gespeichert.“ verschwinden nach 10 Sekunden und kommen beim automatischen Neuladen nicht wieder.

## 0.1.2

- **Verbrauch erst nach Bestätigung buchen:** Ein neuer Stand zählt erst, wenn die nächste Prüfung (mindestens 4 Minuten später) ihn bestätigt. Ein zu hoher Lesefehler wird verworfen, bucht nichts und blockiert nichts – kein Warten mehr auf einen falschen Höchststand. Der Startwert der Einrichtung wird genauso bestätigt.
- **Debug-Protokoll** unter „Werkzeuge“: letzte Prüfungen mit allen OCR-Durchläufen, Entscheidung und Verbrauchsstand, zum Ansehen und Herunterladen.
- Hinweis zur 8. Ziffer zeigt jetzt die eingestellte und die vorübergehend verglichene Genauigkeit sowie den Start der Hintergrundsuche.
- Fehlprüfungen nennen den Grund (z. B. „Ablesung passt nicht zum letzten Stand“, „Rolle drehte sich gerade“); nach drei Fehlprüfungen steht die Uhrzeit des nächsten Versuchs dabei.
- Tipp zum Prüfintervall nur noch bei wirklich unlesbaren Ziffern; Status-Chip zeigt „Prüft …“ während einer Prüfung.
- Knöpfe für die dritte Nachkommastelle klein unter „Erweitert“; kompaktere Navigation auf dem Handy.
- **Genauigkeit vereinfacht:** Standard sind 2 Nachkommastellen; die dritte nur mit Präzisionsmodus. Der alte strenge Präzisionsmodus („alle drei Stellen müssen stimmen“) entfällt.
- **Drehende Rolle:** Ist nur die letzte verglichene Stelle unklar, bestätigt die App die Prüfung einmalig mit einer Nachkommastelle weniger, statt sie scheitern zu lassen.
- **Farbige Rollen:** Die OCR nutzt den Farbkanal mit dem stärksten Kontrast (z. B. für rote Nachkommarollen). Im Test mit öffentlichen Ziffernbildern verschiedener Zähler rund zehn Prozentpunkte mehr richtig erkannte Ziffern.
- README: Hinweis, dass bisher nur ein Gaszähler praktisch getestet ist.

## 0.1.1

- Nach der bestätigten Sieben-Ziffern-Einrichtung wird die separat laufende Suche nach der achten Ziffer nach App-Neustarts und erfolglosen Suchläufen automatisch wiederaufgenommen. Zwischen erneuten Starts liegt mindestens eine Stunde; eine laufende Suche wird nicht unterbrochen.
- Die Übersicht unterscheidet jetzt eindeutig zwischen **3 eingestellten Nachkommastellen** und **2 vorläufig verglichenen**. Die achte Ziffer bleibt unbestätigt, bis sie tatsächlich nachgeprüft wurde. Ein solcher Teilmodus wird nicht mehr fälschlich als vollständig grüner Erfolg dargestellt.
- Der vorläufige Zwei-Stellen-Vergleich prüft exakt die ersten sieben Ziffern **ohne Rundung anhand der unbestätigten achten Stelle**; er kann dadurch bei `10475.15?` und Referenz `10475.155` korrekt den siebenstelligen Präfix bestätigen. Regulär eingestellte Vergleichsgenauigkeiten behalten ihre Rundungsregel.
- Bestehender siebenstelliger Prüf- und Verbrauchsstand sowie gespeicherte Einstellungen bleiben unverändert. Tests decken Zeitplanung, Neustart, Geltungsbereich und den Anzeigezustand ab.

## 0.1.0

Neustart der Versionierung mit frischer Historie. Funktionsstand entspricht der bisherigen Entwicklung (Rückblick in [docs/HISTORY.md](../docs/HISTORY.md)), dazu:

- Hintergrundsuche heißt „Optimierung läuft“, sobald alle Ziffern gelesen sind, mit Höchstdauer und Restzeit.
- Veraltete Ansicht wird erkannt: „Nicht aktuell“ am Zählerstand, Neu-laden-Knopf, automatisches Neuladen nach App-Neustart. Anzeigefehler werden getrennt gemeldet und ins App-Protokoll geschrieben.
- Einrichtungsassistent im neuen Design mit Schrittanzeige; das Layout springt beim Aufklappen nicht mehr.
- Dokumentation neu und knapp geschrieben.
