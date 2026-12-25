"""Pseudo, photo et jeton (RG1 à RG5, T2 à T4)."""

import pytest

from conftest import PNG


@pytest.mark.parametrize("pseudo", ["", " ", "A", " A ", "x" * 21, "A\u200bwa"])
def test_pseudo_refuse(client, pseudo):
    reponse = client.arriver(pseudo)
    assert reponse.status_code == 400
    assert "pseudo" in reponse.json()["erreur"]


@pytest.mark.parametrize("pseudo", ["Al", "x" * 20, "Élodie 🐙"])
def test_pseudo_accepte(client, pseudo):
    with client.chat(client.jeton(pseudo)) as (_, bienvenue):
        assert bienvenue["moi"]["pseudo"] == pseudo


@pytest.mark.parametrize("copie", ["Élodie", "élodie", "ÉLODIE", "  Élodie  "])
def test_pseudo_deja_pris(client, copie):
    client.arriver("Élodie")
    reponse = client.arriver(copie)
    assert reponse.status_code == 409
    assert "déjà pris" in reponse.json()["erreur"]


def test_photo_facultative(client):
    with client.chat(client.jeton("Awa")) as (_, bienvenue):
        assert bienvenue["moi"]["photo"] is None


def test_photo_enregistree(client):
    jeton = client.arriver("Awa", PNG).json()["jeton"]
    with client.chat(jeton) as (_, bienvenue):
        reponse = client.get("/api/photos/" + bienvenue["moi"]["photo"])
    assert reponse.content == PNG
    assert reponse.headers["content-type"] == "image/png"


@pytest.mark.parametrize("photo, code", [
    (b"<svg onload='alert(1)'></svg>", 400),
    (b"GIF89a" + b"\0" * 20, 400),
    (PNG + b"\0" * 5 * 1024 * 1024, 413),
])
def test_photo_refusee(client, photo, code):
    assert client.arriver("Awa", photo).status_code == code
    # Le pseudo n'a pas été réservé par cette tentative ratée.
    assert client.arriver("Awa").status_code == 200


def test_photo_inconnue(client):
    assert client.get("/api/photos/..%5Coctopus.db").status_code == 404
