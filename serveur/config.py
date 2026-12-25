"""Réglages d'OcTopus, réunis au même endroit."""

import os
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DOSSIER_WEB = RACINE / "web"

# Les deux variables d'environnement servent surtout aux essais.
DOSSIER_DONNEES = Path(os.environ.get("OCTOPUS_DONNEES", RACINE / "donnees"))
PORT = int(os.environ.get("OCTOPUS_PORT", "8000"))

MO = 1024 * 1024
PSEUDO_MIN = 2
PSEUDO_MAX = 20
MESSAGE_MAX = 2000
PHOTO_MAX = 5 * MO
FICHIER_MAX = 100 * MO
TAILLE_HISTORIQUE = 200
