"""Outils partagés par les tests. Chaque test a sa propre base, vide."""

from contextlib import contextmanager
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from serveur.app import creer_app

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 50


class Client(TestClient):
    def arriver(self, pseudo, photo=b""):
        return self.post("/api/arrivee", headers={"X-Pseudo": quote(pseudo)}, content=photo)

    def jeton(self, pseudo):
        return self.arriver(pseudo).json()["jeton"]

    @contextmanager
    def chat(self, jeton, **options):
        """Ouvre le chat et renvoie (websocket, message de bienvenue)."""
        with self.websocket_connect("/ws") as ws:
            ws.send_json({"jeton": jeton, **options})
            yield ws, ws.receive_json()

    def envoyer_fichier(self, jeton, nom, contenu, texte=""):
        entetes = {"X-Jeton": jeton, "X-Nom": quote(nom), "X-Texte": quote(texte)}
        return self.post("/api/fichiers", headers=entetes, content=contenu)


def attendre(ws, type_voulu):
    """Lit les événements jusqu'à celui du type voulu."""
    while True:
        evenement = ws.receive_json()
        if evenement["type"] == type_voulu:
            return evenement


@pytest.fixture
def donnees(tmp_path):
    return tmp_path / "donnees"


@pytest.fixture
def client(donnees):
    with Client(creer_app(donnees)) as client:
        yield client
