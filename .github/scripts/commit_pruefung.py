"""Prüft neue Commits: keine Sitzungszeile, kein Sitzungslink, richtiger Verfasser.

Aufruf: python commit_pruefung.py BASIS SPITZE
Geprüft werden nur die Commits in BASIS..SPITZE; ältere Commits bleiben unberührt.
"""

import re
import subprocess
import sys

ERLAUBTE_AUTOREN = {"14140113+Eifellayer@users.noreply.github.com", "Eifellayer@users.noreply.github.com"}
# Squash-Merges über GitHub tragen GitHub selbst als Committer.
ERLAUBTE_COMMITTER = ERLAUBTE_AUTOREN | {"noreply@github.com"}
SITZUNGSZEILE = re.compile(r"^\s*Claude-Session\s*:", re.IGNORECASE | re.MULTILINE)
SITZUNGSLINK = re.compile(r"claude\.ai/code/session|session_[0-9A-Za-z]{20,}", re.IGNORECASE)
TRENNER = "\x1e"


def commits(basis, spitze):
    # Ohne Basis (etwa beim ersten Push eines Zweigs ohne gemeinsamen Stand) nur die Spitze selbst.
    bereich = f"{spitze}^!" if not basis or set(basis) == {"0"} else f"{basis}..{spitze}"
    ausgabe = subprocess.run(
        ["git", "log", "--no-merges", f"--format=%H%x1f%ae%x1f%ce%x1f%B{TRENNER}", bereich],
        check=True, capture_output=True, text=True).stdout
    for block in ausgabe.split(TRENNER):
        block = block.strip("\n")
        if block:
            kennung, autor, committer, nachricht = block.split("\x1f", 3)
            yield kennung, autor, committer, nachricht


def fehler_von(autor, committer, nachricht):
    fehler = []
    if SITZUNGSZEILE.search(nachricht):
        fehler.append("Nachricht enthält eine Zeile „Claude-Session:“")
    if SITZUNGSLINK.search(nachricht):
        fehler.append("Nachricht enthält einen Sitzungslink")
    if autor not in ERLAUBTE_AUTOREN:
        fehler.append(f"Autor ist nicht die Noreply-Adresse des Repository-Inhabers ({autor})")
    if committer not in ERLAUBTE_COMMITTER:
        fehler.append(f"Committer ist nicht erlaubt ({committer})")
    return fehler


def main(argumente):
    basis = argumente[0] if argumente else ""
    spitze = argumente[1] if len(argumente) > 1 else "HEAD"
    gefunden = 0
    for kennung, autor, committer, nachricht in commits(basis, spitze):
        for text in fehler_von(autor, committer, nachricht):
            print(f"::error::Commit {kennung[:8]}: {text}")
            gefunden += 1
    if gefunden:
        print(f"{gefunden} Problem(e) in neuen Commits gefunden.")
        return 1
    print("Neue Commits in Ordnung.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
