"""Efface tout l'historique : python -m serveur.effacer

À lancer sur le PC principal, serveur arrêté. Aucune route web ne le permet.
"""

import shutil
import sys

from . import config
from .__main__ import port_occupe


def effacer(dossier):
    """Supprime les données d'OcTopus, et seulement elles."""
    for nom in ("octopus.db", "octopus.db-journal"):
        (dossier / nom).unlink(missing_ok=True)
    for nom in ("fichiers", "photos"):
        if (dossier / nom).exists():
            shutil.rmtree(dossier / nom)


def main():
    if port_occupe(config.PORT):
        print("OcTopus est en marche. Arrêtez d'abord le serveur (Ctrl+C dans sa fenêtre).")
        sys.exit(1)
    if not (config.DOSSIER_DONNEES / "octopus.db").exists():
        print("Il n'y a rien à effacer.")
        return

    print("Tous les messages, fichiers, photos et profils vont être effacés :")
    print(f"  {config.DOSSIER_DONNEES}")
    print("Cette action est définitive.")
    if input("Tapez EFFACER pour confirmer : ").strip() != "EFFACER":
        print("Annulé. Rien n'a été effacé.")
        return
    try:
        effacer(config.DOSSIER_DONNEES)
    except OSError as erreur:
        print(f"Effacement incomplet, un fichier est peut-être ouvert : {erreur}")
        sys.exit(1)
    print("Historique effacé.")


if __name__ == "__main__":
    main()
