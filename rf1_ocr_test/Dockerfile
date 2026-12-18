FROM debian:bookworm-slim
ARG BUILD_VERSION
ENV BUILD_VERSION=${BUILD_VERSION}
# One thread per OCR process: the app runs several of them side by side when the machine has room.
ENV OMP_THREAD_LIMIT=1
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-pil python3-websocket python3-paho-mqtt tesseract-ocr tesseract-ocr-eng tzdata fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
# Optional shadow reader for roller counters (model of VisionState, Apache-2.0, see SOURCES.md).
# If the runtime or the model cannot be fetched, the image is built without it and the reader
# reports itself as unavailable.
RUN (apt-get update \
    && apt-get install -y --no-install-recommends python3-pip curl ca-certificates \
    && pip3 install --no-cache-dir --break-system-packages "onnxruntime>=1.17" \
    && curl -fsSL -o /wheels-v1.onnx "https://huggingface.co/oleost/visionstate-wheel-reader/resolve/42f32402973b3bd3de0258766404232b11e8216f/wheels-v1.onnx" \
    && echo "37912f885b061a7b12298872fbdfa1b73ca0664363b293a55617b1d3680a98ac  /wheels-v1.onnx" | sha256sum -c -) \
    || (rm -f /wheels-v1.onnx; echo "Rollen-Leser nicht eingebaut")
RUN (curl -fsSL -o /ppocrv6-tiny-rec.onnx "https://huggingface.co/PaddlePaddle/PP-OCRv6_tiny_rec_onnx/resolve/2612ab37152ae0a677521bae4e1e3d4fb4cf7c30/inference.onnx" \
    && echo "9ef676d6ed3c88256a2d92c640c44f25b0c40947e111b14b8be8f594091563e6  /ppocrv6-tiny-rec.onnx" | sha256sum -c -) \
    || (rm -f /ppocrv6-tiny-rec.onnx; echo "Zeilen-Leser nicht eingebaut")
RUN apt-get purge -y python3-pip curl || true; rm -rf /var/lib/apt/lists/*
COPY run.py release.py check_cost.py app_channel.py consumption.py checks.py layout.py reminder.py settings.py auto_rules.py setup_store.py setup_flow.py status_view.py system_monitor.py background_view.py background_live.py stationary.py seven_segment.py read_plan.py idle_work.py panel.py i18n.py language.py transport.py notification_settings.py source_settings.py calibration.py meter_learning.py demo.py debug_log.py shadow_log.py support_log.py camera_diagnosis.py orientation_check.py bug_report.py experiments.py glyph_match.py optimizer.py digit_library.py kit_camera.py pulses.py lcd.py wheel_shadow.py paddle_shadow.py straighten.py meters.py pointer_dials.py leak_watch.py mqtt_sensors.py known_window.py register_scan.py digit_templates.png /
COPY demo_images /demo_images
CMD ["/usr/bin/python3", "-u", "/run.py"]
