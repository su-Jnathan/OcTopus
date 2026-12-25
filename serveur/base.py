"""Accès à la base SQLite. Toutes les requêtes SQL sont ici, et paramétrées."""

import secrets
import sqlite3
from datetime import datetime, timezone

from . import config
from .regles import ErreurRegle, cle_pseudo

TABLES = """
CREATE TABLE IF NOT EXISTS utilisateurs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pseudo TEXT NOT NULL,
    photo TEXT,
    date_arrivee TEXT NOT NULL,
    jeton TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    utilisateur_id INTEGER NOT NULL REFERENCES utilisateurs(id),
    contenu TEXT NOT NULL,
    date_envoi TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS fichiers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id INTEGER NOT NULL UNIQUE REFERENCES messages(id),
    nom_original TEXT NOT NULL,
    nom_stockage TEXT NOT NULL UNIQUE,
    taille INTEGER NOT NULL,
    type TEXT NOT NULL
);
"""

# Un message avec son auteur et, s'il y en a un, son fichier.
SELECTION_MESSAGES = """
SELECT m.id, m.contenu, m.date_envoi,
       u.id AS utilisateur_id, u.pseudo, u.photo,
       f.nom_original, f.nom_stockage, f.taille, f.type
FROM messages m
JOIN utilisateurs u ON u.id = m.utilisateur_id
LEFT JOIN fichiers f ON f.message_id = m.id
"""


def maintenant():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def utilisateur_public(ligne):
    """Ce que les autres ont le droit de voir : jamais le jeton."""
    return {"id": ligne["id"], "pseudo": ligne["pseudo"], "photo": ligne["photo"]}


def message_public(ligne):
    message = {
        "id": ligne["id"],
        "contenu": ligne["contenu"],
        "date_envoi": ligne["date_envoi"],
        "auteur": {
            "id": ligne["utilisateur_id"],
            "pseudo": ligne["pseudo"],
            "photo": ligne["photo"],
        },
        "fichier": None,
    }
    if ligne["nom_stockage"]:
        message["fichier"] = {
            "nom": ligne["nom_original"],
            "adresse": f"/api/fichiers/{ligne['nom_stockage']}",
            "taille": ligne["taille"],
            "image": ligne["type"].startswith("image/"),
        }
    return message


class Base:
    """Une seule connexion suffit : le serveur n'a qu'un processus.

    Les méthodes sont courtes et s'exécutent l'une après l'autre, donc deux
    personnes ne peuvent pas prendre le même pseudo au même instant.
    """

    def __init__(self, chemin):
        self.connexion = sqlite3.connect(chemin, check_same_thread=False)
        self.connexion.row_factory = sqlite3.Row
        self.connexion.execute("PRAGMA foreign_keys = ON")
        self.connexion.executescript(TABLES)

    def fermer(self):
        self.connexion.close()

    # --- Utilisateurs ---

    def verifier_pseudo_libre(self, pseudo):
        # La comparaison se fait en Python : SQLite ignore les majuscules
        # accentuées (« Élodie » et « élodie »).
        cle = cle_pseudo(pseudo)
        for ligne in self.connexion.execute("SELECT pseudo FROM utilisateurs"):
            if cle_pseudo(ligne["pseudo"]) == cle:
                raise ErreurRegle(
                    f"Le pseudo « {pseudo} » est déjà pris. Choisissez-en un autre.", 409
                )

    def creer_utilisateur(self, pseudo, photo):
        """Enregistre l'utilisateur et renvoie son jeton secret."""
        self.verifier_pseudo_libre(pseudo)
        jeton = secrets.token_urlsafe(32)
        with self.connexion:
            self.connexion.execute(
                "INSERT INTO utilisateurs (pseudo, photo, date_arrivee, jeton)"
                " VALUES (?, ?, ?, ?)",
                (pseudo, photo, maintenant(), jeton),
            )
        return jeton

    def utilisateur_par_jeton(self, jeton):
        ligne = self.connexion.execute(
            "SELECT * FROM utilisateurs WHERE jeton = ?", (jeton,)
        ).fetchone()
        return utilisateur_public(ligne) if ligne else None

    # --- Messages et fichiers ---

    def ajouter_message(self, utilisateur_id, contenu, fichier=None):
        """Enregistre le message et son fichier ensemble : tout ou rien."""
        with self.connexion:
            message_id = self.connexion.execute(
                "INSERT INTO messages (utilisateur_id, contenu, date_envoi) VALUES (?, ?, ?)",
                (utilisateur_id, contenu, maintenant()),
            ).lastrowid
            if fichier:
                self.connexion.execute(
                    "INSERT INTO fichiers (message_id, nom_original, nom_stockage, taille, type)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (
                        message_id,
                        fichier["nom_original"],
                        fichier["nom_stockage"],
                        fichier["taille"],
                        fichier["type"],
                    ),
                )
        ligne = self.connexion.execute(
            SELECTION_MESSAGES + " WHERE m.id = ?", (message_id,)
        ).fetchone()
        return message_public(ligne)

    def derniers_messages(self):
        lignes = self.connexion.execute(
            SELECTION_MESSAGES + " ORDER BY m.id DESC LIMIT ?", (config.TAILLE_HISTORIQUE,)
        ).fetchall()
        return [message_public(ligne) for ligne in reversed(lignes)]

    def messages_apres(self, dernier_id):
        """Les messages manqués pendant une coupure du Wi-Fi."""
        lignes = self.connexion.execute(
            SELECTION_MESSAGES + " WHERE m.id > ? ORDER BY m.id", (dernier_id,)
        )
        return [message_public(ligne) for ligne in lignes]

    def messages_avec_fichier(self):
        """Tous les fichiers partagés, le plus récent en premier."""
        lignes = self.connexion.execute(
            SELECTION_MESSAGES + " WHERE f.id IS NOT NULL ORDER BY m.id DESC"
        )
        return [message_public(ligne) for ligne in lignes]

    def fichier(self, nom_stockage):
        return self.connexion.execute(
            "SELECT * FROM fichiers WHERE nom_stockage = ?", (nom_stockage,)
        ).fetchone()
