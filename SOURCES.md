# Quellen und verwendete Projekte / Sources and credits

| Quelle / Source | Verwendung / Use |
| --- | --- |
| [Home Assistant Apps](https://contributors.home-assistant.io/apps/) | Supervisor, App-Store, Ingress und Kameras / Supervisor, app store, ingress and cameras |
| [AI on the Edge](https://github.com/jomjol/AI-on-the-edge-device) und [SLFork-Prozessdaten](https://github.com/Slider0007/AI-on-the-edge-device/blob/develop/docs/API/REST/process_data.md) | Bilder und Referenzwerte / images and reference readings |
| [ESPHome-Kamera](https://esphome.io/components/esp32_camera/) | Optionale Bildquelle / optional image source |
| [Tesseract OCR](https://github.com/tesseract-ocr/tesseract), [Pillow](https://github.com/python-pillow/Pillow), [websocket-client](https://github.com/websocket-client/websocket-client), [Debian](https://www.debian.org/) | Laufzeit und Bildverarbeitung / runtime and image processing. Lizenzhinweise stehen bei den jeweiligen Projekten und in den installierten Debian-Paketen. / License notices are available from the projects and installed Debian packages. |

Das Projektlogo wurde vom Maintainer bereitgestellt. / The maintainer supplied the project logo.

## VisionState (Apache License 2.0)

Der Rollen-Leser (`rf1_ocr_test/wheel_shadow.py`, seit 0.6.8 Standard für unklare Ziffern) übernimmt Verfahren und Modell aus [VisionState](https://github.com/oleost/VisionState) (Copyright der VisionState-Autoren, [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)). Die Funktionen zum Zuschneiden der Rollenbilder und zum gemeinsamen Auswerten der Rollenstellungen folgen `visionstate/backend/visionstate/readers.py` und wurden für diese App geändert (eigene Ziffernrahmen statt gleich breiter Teile, Laufzeit optional). Das Modell `wheels-v1.onnx` ([Quelle](https://huggingface.co/oleost/visionstate-wheel-reader), Apache-2.0) wird beim Bau des App-Abbilds unverändert geladen und per Prüfsumme geprüft; im Repository liegt es nicht. Der Zeilen-Leser (`paddle_shadow.py`) bereitet die Ziffernreihe nach demselben Vorbild auf und liest sie mit dem Modell [PP-OCRv6_tiny_rec](https://huggingface.co/PaddlePaddle/PP-OCRv6_tiny_rec_onnx) von PaddleOCR (Apache-2.0), das ebenfalls beim Bau unverändert geladen und per Prüfsumme geprüft wird. Das Begradigen (`straighten.py`) übernimmt die Idee der Perspektiv-Entzerrung eines Vierecks, ist aber eigener Code. Zur Laufzeit kommt dafür [ONNX Runtime](https://github.com/microsoft/onnxruntime) (MIT) mit [NumPy](https://numpy.org/) (BSD) dazu. · *The roller reader (standard for unclear digits since 0.6.8) takes its method and model from VisionState (Apache License 2.0). The functions that cut the roller pictures and decode the roller positions together follow `readers.py` of VisionState and were changed for this app. The model `wheels-v1.onnx` is downloaded unchanged while the app image is built and verified by checksum; it is not part of this repository. ONNX Runtime (MIT) and NumPy (BSD) are added at runtime for it.*

## Lizenz des Projektcodes / Project source license

Soweit die Rechte beim Projekt liegen, wird AI Meter Reader unter **GNU GPL-3.0-or-later** bereitgestellt. Der vollständige Lizenztext steht in [LICENSE](LICENSE). Bei Weitergabe veränderter Versionen müssen die GNU-GPL-Bedingungen und die Bereitstellung des vollständigen zugehörigen Quellcodes beachtet werden. / Project-owned source code is made available under GNU GPL-3.0-or-later; see [LICENSE](LICENSE). Distributed modified versions must follow the GPL source-availability requirements.

**Drittsoftware bleibt unter ihren eigenen Lizenzen.** Insbesondere Tesseract, Pillow, Debian-Pakete und andere Laufzeitkomponenten werden nicht durch diese Projektlizenz umgewidmet. Extern verlinkte Meterfotos sind nicht Bestandteil der Code-Lizenz. / Third-party software retains its own license terms, and externally linked meter photos are not relicensed by this repository.
