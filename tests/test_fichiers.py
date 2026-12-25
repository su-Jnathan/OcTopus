"""Envoi et téléchargement (RG7, RG8, T6, T7)."""

import asyncio

import pytest
from starlette.requests import ClientDisconnect

from conftest import PNG, attendre
from serveur import config
from serveur.app import recevoir_fichier
from serveur.regles import ErreurRegle, nettoyer_nom_fichier


def test_fichier_recu_par_tous_et_telecharge(client):
    jeton = client.jeton("Awa")
    with client.chat(client.jeton("Malo")) as (malo, _):
        contenu = bytes(range(256)) * 1000
        reponse = client.envoyer_fichier(jeton, "Résumé final 🐙.pdf", contenu, "Le voici")
        assert reponse.status_code == 200
        message = attendre(malo, "message")["message"]
    assert message["contenu"] == "Le voici"
    assert message["fichier"]["nom"] == "Résumé final 🐙.pdf"
    assert message["fichier"]["taille"] == len(contenu)

    recu = client.get(message["fichier"]["adresse"])
    assert recu.content == contenu
    assert recu.headers["content-disposition"].startswith("attachment")
    assert "R%C3%A9sum%C3%A9%20final" in recu.headers["content-disposition"]
    assert recu.headers["x-content-type-options"] == "nosniff"


def test_envoi_sans_jeton_valide(client, donnees):
    assert client.envoyer_fichier("faux", "a.txt", b"abc").status_code == 401
    assert list((donnees / "fichiers").iterdir()) == []


def test_limite_de_100_mo():
    assert config.FICHIER_MAX == 100 * 1024 * 1024


@pytest.mark.parametrize("taille_annoncee", [True, False])
def test_fichier_trop_gros(client, donnees, monkeypatch, taille_annoncee):
    monkeypatch.setattr(config, "FICHIER_MAX", 1000)
    jeton = client.jeton("Awa")
    # Avec un générateur, la taille n'est pas annoncée : le serveur doit compter.
    contenu = b"x" * 1001 if taille_annoncee else (b"x" * 100 for _ in range(11))
    reponse = client.envoyer_fichier(jeton, "gros.bin", contenu)
    assert reponse.status_code == 413
    assert "100 Mo" in reponse.json()["erreur"]
    assert list((donnees / "fichiers").iterdir()) == []
    assert client.envoyer_fichier(jeton, "juste.bin", b"x" * 1000).status_code == 200


@pytest.mark.parametrize("panne, attendue", [
    (ClientDisconnect(), ClientDisconnect),
    (OSError("disque plein"), ErreurRegle),
])
def test_fichier_partiel_supprime(tmp_path, panne, attendue):
    class RequeteInterrompue:
        headers = {}

        async def stream(self):
            yield b"debut"
            raise panne

    chemin = tmp_path / "essai.partiel"
    with pytest.raises(attendue):
        asyncio.run(recevoir_fichier(RequeteInterrompue(), chemin))
    assert not chemin.exists()


def test_apercu_reserve_aux_images(client):
    jeton = client.jeton("Awa")
    client.envoyer_fichier(jeton, "photo.png", PNG)
    client.envoyer_fichier(jeton, "piege.png", b"<script>alert(1)</script>")
    client.envoyer_fichier(jeton, "dessin.svg", b"<svg onload='alert(1)'></svg>")
    with client.chat(jeton) as (_, bienvenue):
        image, piege, svg = [m["fichier"] for m in bienvenue["messages"]]
    assert [image["image"], piege["image"], svg["image"]] == [True, False, False]
    assert client.get(image["adresse"] + "/apercu").headers["content-type"] == "image/png"
    for refuse in (piege, svg):
        assert client.get(refuse["adresse"] + "/apercu").status_code == 404


@pytest.mark.parametrize("nom, attendu", [
    ("../../secret.txt", "secret.txt"),
    ("C:\\Windows\\a.txt", "a.txt"),
    ("a\r\nb\u202e.txt", "ab.txt"),
    ("", "fichier"),
])
def test_nom_de_fichier_nettoye(nom, attendu):
    assert nettoyer_nom_fichier(nom) == attendu


def test_page_fichiers(client, monkeypatch):
    monkeypatch.setattr(config, "TAILLE_HISTORIQUE", 1)
    jeton = client.jeton("Awa")
    client.envoyer_fichier(jeton, "ancien.txt", b"abc")
    client.envoyer_fichier(jeton, "recent.txt", b"abc")
    with client.chat(jeton) as (ws, _):
        ws.send_json({"type": "message", "contenu": "sans fichier"})
        attendre(ws, "message")
    # Tous les fichiers, même sortis de l'historique, et seulement les fichiers.
    liste = client.get("/api/fichiers", headers={"X-Jeton": jeton}).json()
    assert [m["fichier"]["nom"] for m in liste] == ["recent.txt", "ancien.txt"]
    assert liste[0]["auteur"]["pseudo"] == "Awa"


def test_page_fichiers_sans_jeton(client):
    assert client.get("/api/fichiers").status_code == 401


def test_aucune_route_pour_effacer(client):
    client.envoyer_fichier(client.jeton("Awa"), "a.txt", b"abc")
    for adresse in ("/api/fichiers", "/api/messages", "/api/historique", "/"):
        assert client.delete(adresse).status_code in (404, 405)


def test_pages_inutiles_desactivees(client):
    for adresse in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(adresse).status_code == 404
