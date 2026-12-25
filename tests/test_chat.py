"""Messages, connectés, historique et reconnexion (RG6, RG8, T5, T8)."""

import pytest

from conftest import attendre


def test_jeton_invalide(client):
    for jeton in ("", "faux", None, 12):
        with client.chat(jeton) as (_, reponse):
            assert reponse == {"type": "refus"}


def test_message_recu_par_tous(client):
    with client.chat(client.jeton("Awa")) as (awa, _), client.chat(client.jeton("Malo")) as (malo, _):
        awa.send_json({"type": "message", "contenu": "  Bonjour <b>à tous</b>  "})
        for ws in (awa, malo):
            message = attendre(ws, "message")["message"]
            assert message["contenu"] == "Bonjour <b>à tous</b>"
            assert message["auteur"]["pseudo"] == "Awa"
            assert "jeton" not in message["auteur"]


@pytest.mark.parametrize("contenu, erreur", [("", "vide"), (" \n ", "vide"), ("x" * 2001, "2000")])
def test_message_refuse(client, contenu, erreur):
    with client.chat(client.jeton("Awa")) as (ws, _):
        ws.send_json({"type": "message", "contenu": contenu})
        assert erreur in attendre(ws, "erreur")["message"]
    with client.chat(client.jeton("Malo")) as (_, bienvenue):
        assert bienvenue["messages"] == []


def test_message_de_2000_caracteres(client):
    with client.chat(client.jeton("Awa")) as (ws, _):
        ws.send_json({"type": "message", "contenu": "é" * 2000})
        assert len(attendre(ws, "message")["message"]["contenu"]) == 2000


def test_contenu_illisible_ignore(client):
    with client.chat(client.jeton("Awa")) as (ws, _):
        ws.send_text("pas du JSON")
        ws.send_text("[1, 2]")
        ws.send_bytes(b"\0\1")
        ws.send_text('{"type": "message", "contenu": "\\ud83d"}')  # demi-emoji
        assert attendre(ws, "message")["message"]["contenu"] == "?"
        ws.send_json({"type": "ping"})
        attendre(ws, "pong")


def test_liste_des_connectes(client):
    def pseudos(ws):
        return [u["pseudo"] for u in attendre(ws, "connectes")["connectes"]]

    jeton_malo = client.jeton("Malo")
    with client.chat(client.jeton("Awa")) as (awa, _):
        assert pseudos(awa) == ["Awa"]
        with client.chat(jeton_malo):
            assert pseudos(awa) == ["Awa", "Malo"]
            with client.chat(jeton_malo):  # second onglet : Malo compte une fois
                assert pseudos(awa) == ["Awa", "Malo"]
            assert pseudos(awa) == ["Awa", "Malo"]
        assert pseudos(awa) == ["Awa"]


def test_historique_limite_a_200(client):
    jeton = client.jeton("Awa")
    with client.chat(jeton) as (ws, _):
        for numero in range(205):
            ws.send_json({"type": "message", "contenu": str(numero)})
            attendre(ws, "message")
    with client.chat(jeton) as (_, bienvenue):
        textes = [m["contenu"] for m in bienvenue["messages"]]
    assert textes == [str(n) for n in range(5, 205)]


def test_messages_manques(client):
    jeton_awa, jeton_malo = client.jeton("Awa"), client.jeton("Malo")
    with client.chat(jeton_awa) as (awa, _):
        with client.chat(jeton_malo) as (malo, _):
            awa.send_json({"type": "message", "contenu": "un"})
            dernier_id = attendre(malo, "message")["message"]["id"]
        for texte in ("deux", "trois"):
            awa.send_json({"type": "message", "contenu": texte})
            attendre(awa, "message")
        with client.chat(jeton_malo, dernier_id=dernier_id) as (_, bienvenue):
            assert [m["contenu"] for m in bienvenue["messages"]] == ["deux", "trois"]


def test_profil_et_historique_apres_redemarrage(client, donnees):
    from conftest import Client
    from serveur.app import creer_app

    jeton = client.jeton("Awa")
    with client.chat(jeton) as (ws, _):
        ws.send_json({"type": "message", "contenu": "Toujours là"})
        attendre(ws, "message")
    with Client(creer_app(donnees)) as nouveau, nouveau.chat(jeton) as (_, bienvenue):
        assert bienvenue["moi"]["pseudo"] == "Awa"
        assert bienvenue["messages"][0]["contenu"] == "Toujours là"
