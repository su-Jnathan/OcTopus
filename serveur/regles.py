"""Règles de gestion : vérification des pseudos, des messages et des fichiers.

Ces fonctions ne dépendent ni du web ni de la base : elles sont faciles à tester.
"""

import unicodedata

from . import config


class ErreurRegle(Exception):
    """Une règle n'est pas respectée. Le message est affiché à l'utilisateur."""

    def __init__(self, message, code=400):
        super().__init__(message)
        self.message = message
        self.code = code  # code HTTP de la réponse


def nettoyer_pseudo(pseudo):
    """Retire les espaces en trop et vérifie la longueur du pseudo."""
    pseudo = " ".join(unicodedata.normalize("NFKC", pseudo).split())
    if not config.PSEUDO_MIN <= len(pseudo) <= config.PSEUDO_MAX:
        raise ErreurRegle(
            f"Le pseudo doit contenir de {config.PSEUDO_MIN} à {config.PSEUDO_MAX} caractères."
        )
    # Un caractère invisible permettrait d'imiter le pseudo de quelqu'un.
    if not pseudo.isprintable():
        raise ErreurRegle("Le pseudo contient un caractère non autorisé.")
    return pseudo


def cle_pseudo(pseudo):
    """Forme utilisée pour comparer deux pseudos : « Awa » et « AWA » sont égaux."""
    return unicodedata.normalize("NFKC", pseudo).casefold()


def nettoyer_message(contenu, fichier_joint=False):
    """Retire les espaces autour du texte. Seul un fichier peut aller sans texte."""
    # Un demi-emoji (texte coupé) ne pourrait pas être enregistré : remplacé par « ? ».
    contenu = contenu.encode("utf-8", "replace").decode("utf-8").strip()
    if not contenu and not fichier_joint:
        raise ErreurRegle("Le message est vide.")
    if len(contenu) > config.MESSAGE_MAX:
        raise ErreurRegle(f"Le message dépasse {config.MESSAGE_MAX} caractères.")
    return contenu


def nettoyer_nom_fichier(nom):
    """Garde le nom affiché, sans chemin ni caractère invisible."""
    nom = nom.replace("\\", "/").split("/")[-1]
    nom = "".join(c for c in nom if c.isprintable()).strip()
    if len(nom) > 200:  # on raccourcit le début pour garder l'extension
        nom = nom[:150] + nom[-50:]
    return nom or "fichier"


def type_image(debut):
    """Reconnaît une image à ses premiers octets, sans se fier à son nom.

    Renvoie None pour tout le reste, y compris SVG et HTML.
    """
    if debut.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if debut.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if debut.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if debut[:4] == b"RIFF" and debut[8:12] == b"WEBP":
        return "image/webp"
    return None
