"""Stable Home Assistant app identity and backward-compatible entity namespace."""
import os

APP_NAME = "AI Meter Reader"
# 0.7.0: several meters in one app. Every meter after the first runs as its own process with
# its own data folder, sensors and internal port; the first meter keeps everything as before.
MAX_SLOTS = 4
try:
    SLOT = int(os.environ.get("AMR_ZAEHLER", "1"))
except ValueError:
    SLOT = 1
if not 1 <= SLOT <= MAX_SLOTS:
    SLOT = 1
NAMESPACE = "rf1" if SLOT == 1 else f"rf1_z{SLOT}"
LABEL_SUFFIX = "" if SLOT == 1 else f" (Zähler {SLOT})"
CHECK_ENTITY = f"sensor.{NAMESPACE}_pruefstatus"
SHARED_ROOT = "/data"
DATA_ROOT = SHARED_ROOT if SLOT == 1 else f"{SHARED_ROOT}/zaehler-{SLOT}"
PANEL_PORT = 8099
PANEL_ADDRESS = ("0.0.0.0", PANEL_PORT) if SLOT == 1 else ("127.0.0.1", PANEL_PORT + SLOT)
