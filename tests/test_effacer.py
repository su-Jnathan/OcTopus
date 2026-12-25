"""Seul l'hôte efface les données, serveur arrêté et après confirmation (RG9)."""

import pytest

from serveur import config, effacer


@pytest.fixture
def dossier(tmp_path, monkeypatch):
    (tmp_path / "octopus.db").write_text("base")
    (tmp_path / "fichiers").mkdir()
    (tmp_path / "fichiers" / "abc").write_text("contenu")
    (tmp_path / "autre.txt").write_text("à garder")
    monkeypatch.setattr(config, "DOSSIER_DONNEES", tmp_path)
    monkeypatch.setattr(effacer, "port_occupe", lambda port: False)
    return tmp_path


def test_sans_confirmation(dossier, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda question: "non")
    effacer.main()
    assert (dossier / "octopus.db").exists()


def test_avec_confirmation(dossier, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda question: "EFFACER")
    effacer.main()
    assert [chemin.name for chemin in dossier.iterdir()] == ["autre.txt"]


def test_refuse_si_le_serveur_tourne(dossier, monkeypatch):
    monkeypatch.setattr(effacer, "port_occupe", lambda port: True)
    with pytest.raises(SystemExit):
        effacer.main()
    assert (dossier / "octopus.db").exists()
