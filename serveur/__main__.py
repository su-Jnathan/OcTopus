"""Lance le serveur : python -m serveur"""

import socket
import sys

import uvicorn

from . import config
from .app import creer_app


def port_occupe(port):
    """Vrai si un programme répond déjà sur ce port."""
    with socket.socket() as essai:
        essai.settimeout(1)
        return essai.connect_ex(("127.0.0.1", port)) == 0


def adresses_locales():
    """Adresses IPv4 de ce PC, la plus probable en premier.

    Le point d'accès Windows est toujours 192.168.137.1. Les autres adresses
    en .1 sont le plus souvent des cartes virtuelles (WSL, VMware...) : à la fin.
    """
    infos = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
    adresses = {info[4][0] for info in infos}
    utiles = [a for a in adresses if not a.startswith(("127.", "169.254."))]
    return sorted(utiles, key=lambda a: (a != "192.168.137.1", a.endswith(".1"), a))


def afficher_adresses():
    print("\n  OcTopus est lancé.\n")
    adresses = adresses_locales()
    if adresses:
        print("  Adresse à communiquer aux autres PC :")
        for adresse in adresses:
            note = "   (point d'accès de ce PC)" if adresse == "192.168.137.1" else ""
            print(f"    http://{adresse}:{config.PORT}{note}")
        if len(adresses) > 1:
            print("  S'il y en a plusieurs, essayez-les dans l'ordre.")
    else:
        print("  Aucun réseau trouvé : activez le point d'accès Wi-Fi puis relancez.")
    print(f"\n  Sur ce PC : http://localhost:{config.PORT}")
    print("  Pour arrêter : Ctrl+C. Gardez cette fenêtre ouverte.\n", flush=True)


def main():
    # Évite une erreur d'accents si la sortie est redirigée vers un fichier.
    sys.stdout.reconfigure(encoding="utf-8")

    if port_occupe(config.PORT):
        print(f"Le port {config.PORT} est déjà utilisé. OcTopus est peut-être déjà lancé.")
        sys.exit(1)

    app = creer_app()
    afficher_adresses()
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=config.PORT,
        workers=1,               # les connexions sont gardées en mémoire
        access_log=False,
        log_level="warning",
        ws_max_size=64 * 1024,   # largement assez pour 2 000 caractères
        ws_ping_interval=10,     # repère les PC qui ont perdu le Wi-Fi
        ws_ping_timeout=20,
        timeout_graceful_shutdown=3,
    )


if __name__ == "__main__":
    main()
