"""Les navigateurs connectés en ce moment, et l'envoi des messages à tous."""

import asyncio


class Connexions:
    """Chaque navigateur a sa file d'attente : un PC lent ne ralentit pas les
    autres, et tout le monde reçoit les messages dans le même ordre."""

    def __init__(self):
        self.files = {}  # file d'attente -> utilisateur

    def ajouter(self, utilisateur):
        file = asyncio.Queue()
        self.files[file] = utilisateur
        return file

    def retirer(self, file):
        del self.files[file]

    def liste(self):
        """Les personnes présentes. Deux onglets comptent pour une personne."""
        uniques = {u["id"]: u for u in self.files.values()}
        return sorted(uniques.values(), key=lambda u: u["pseudo"].casefold())

    def diffuser(self, evenement):
        for file in self.files:
            file.put_nowait(evenement)

    def diffuser_liste(self):
        self.diffuser({"type": "connectes", "connectes": self.liste()})
