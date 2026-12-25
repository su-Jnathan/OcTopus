"""L'application web : la page, les routes HTTP et le WebSocket."""

import asyncio
import json
import mimetypes
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import unquote

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.requests import ClientDisconnect

from . import config, regles
from .base import Base
from .connexions import Connexions
from .regles import ErreurRegle

# Windows peut associer .js à un mauvais type dans son registre :
# le navigateur refuserait alors d'exécuter nos scripts. On fixe les types ici.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("font/woff2", ".woff2")

# Le navigateur ne doit jamais deviner le type d'un fichier envoyé.
SANS_DEVINER = {"X-Content-Type-Options": "nosniff"}


class PagesSansCache(StaticFiles):
    """Le navigateur vérifie toujours s'il existe une version plus récente."""

    def file_response(self, *args, **kwargs):
        reponse = super().file_response(*args, **kwargs)
        reponse.headers["Cache-Control"] = "no-cache"
        return reponse


def lire_entete(request, nom):
    """Lit un en-tête encodé par encodeURIComponent (accents, emojis...)."""
    return unquote(request.headers.get(nom, ""))


def ignorer_coupures(boucle, contexte):
    """Sous Windows, un PC qui perd le Wi-Fi affiche une longue erreur sans
    conséquence. On la masque, et on garde l'affichage de toutes les autres."""
    if not isinstance(contexte.get("exception"), ConnectionResetError):
        boucle.default_exception_handler(contexte)


async def lire_photo(request):
    """Lit la photo envoyée dans le corps de la requête, 5 Mo au maximum."""
    photo = bytearray()
    async for morceau in request.stream():
        photo += morceau
        if len(photo) > config.PHOTO_MAX:
            raise ErreurRegle("La photo dépasse 5 Mo. Choisissez-en une plus légère.", 413)
    if photo and regles.type_image(photo) not in ("image/jpeg", "image/png", "image/webp"):
        raise ErreurRegle("La photo doit être une image JPEG, PNG ou WebP.")
    return bytes(photo)


async def recevoir_fichier(request, chemin):
    """Écrit le corps de la requête sur le disque, morceau par morceau.

    Renvoie (taille, premiers octets). Si l'envoi échoue, est annulé ou
    dépasse 100 Mo, le fichier incomplet est supprimé.
    """
    trop_gros = ErreurRegle("Le fichier dépasse 100 Mo.", 413)
    taille_annoncee = request.headers.get("Content-Length", "")
    if taille_annoncee.isdigit() and int(taille_annoncee) > config.FICHIER_MAX:
        raise trop_gros

    taille = 0
    debut = b""
    termine = False
    try:
        with chemin.open("wb") as sortie:
            async for morceau in request.stream():
                taille += len(morceau)
                if taille > config.FICHIER_MAX:
                    raise trop_gros
                if len(debut) < 16:
                    debut += morceau[:16]
                # Dans un autre fil, pour ne pas bloquer le chat.
                await run_in_threadpool(sortie.write, morceau)
        termine = True
    except OSError:
        raise ErreurRegle("Le PC principal n'a pas pu enregistrer le fichier (disque plein ?).", 507)
    finally:
        if not termine:
            chemin.unlink(missing_ok=True)
    return taille, debut


def creer_app(dossier_donnees=config.DOSSIER_DONNEES):
    dossier_donnees = Path(dossier_donnees)
    dossier_photos = dossier_donnees / "photos"
    dossier_fichiers = dossier_donnees / "fichiers"
    dossier_photos.mkdir(parents=True, exist_ok=True)
    dossier_fichiers.mkdir(exist_ok=True)
    # Restes d'envois interrompus par un arrêt brutal du serveur.
    for reste in dossier_fichiers.glob("*.partiel"):
        reste.unlink()

    base = Base(dossier_donnees / "octopus.db")
    connexions = Connexions()

    @asynccontextmanager
    async def duree_de_vie(app):
        asyncio.get_running_loop().set_exception_handler(ignorer_coupures)
        yield
        base.fermer()

    # /docs et /redoc chargent des ressources depuis Internet : désactivés.
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=duree_de_vie)

    @app.exception_handler(ClientDisconnect)
    async def envoi_interrompu(request, erreur):
        # Envoi annulé ou Wi-Fi coupé : rien d'anormal pour le serveur.
        return JSONResponse({"erreur": "L'envoi a été interrompu."}, status_code=400)

    @app.exception_handler(ErreurRegle)
    async def regle_non_respectee(request, erreur):
        return JSONResponse({"erreur": erreur.message}, status_code=erreur.code)

    # --- Arrivée et photos ---

    @app.post("/api/arrivee")
    async def arrivee(request: Request):
        """Crée le profil. Pseudo dans l'en-tête, photo (ou rien) dans le corps."""
        pseudo = regles.nettoyer_pseudo(lire_entete(request, "X-Pseudo"))
        base.verifier_pseudo_libre(pseudo)
        photo = await lire_photo(request)

        nom_photo = secrets.token_hex(16) if photo else None
        jeton = base.creer_utilisateur(pseudo, nom_photo)
        if photo:
            (dossier_photos / nom_photo).write_bytes(photo)
        return {"jeton": jeton}

    @app.get("/api/photos/{nom}")
    async def photo(nom: str):
        # On cherche le nom parmi les fichiers existants : aucun chemin n'est
        # construit à partir de ce que le navigateur envoie.
        for chemin in dossier_photos.iterdir():
            if chemin.name == nom:
                with chemin.open("rb") as fichier:
                    type_photo = regles.type_image(fichier.read(16))
                entetes = {**SANS_DEVINER, "Cache-Control": "max-age=86400"}
                return FileResponse(chemin, media_type=type_photo, headers=entetes)
        raise HTTPException(404)

    # --- Fichiers ---

    @app.post("/api/fichiers")
    async def envoyer_fichier(request: Request):
        """Reçoit un fichier dans le corps ; nom, texte et jeton en en-têtes."""
        utilisateur = base.utilisateur_par_jeton(request.headers.get("X-Jeton", ""))
        if utilisateur is None:
            raise ErreurRegle("Profil inconnu. Rechargez la page.", 401)
        texte = regles.nettoyer_message(lire_entete(request, "X-Texte"), fichier_joint=True)

        # Nom aléatoire : le nom d'origine ne sert jamais de chemin.
        nom_stockage = secrets.token_hex(16)
        chemin_partiel = dossier_fichiers / f"{nom_stockage}.partiel"
        taille, debut = await recevoir_fichier(request, chemin_partiel)
        chemin_partiel.rename(dossier_fichiers / nom_stockage)

        message = base.ajouter_message(utilisateur["id"], texte, {
            "nom_original": regles.nettoyer_nom_fichier(lire_entete(request, "X-Nom")),
            "nom_stockage": nom_stockage,
            "taille": taille,
            "type": regles.type_image(debut) or "application/octet-stream",
        })
        connexions.diffuser({"type": "message", "message": message})
        return {"id": message["id"]}

    @app.get("/api/fichiers")
    async def lister_fichiers(request: Request):
        """La liste affichée dans la page « Fichiers »."""
        if base.utilisateur_par_jeton(request.headers.get("X-Jeton", "")) is None:
            raise ErreurRegle("Profil inconnu. Rechargez la page.", 401)
        return base.messages_avec_fichier()

    def trouver_fichier(nom_stockage):
        fichier = base.fichier(nom_stockage)
        if fichier is None:
            raise HTTPException(404)
        return fichier, dossier_fichiers / fichier["nom_stockage"]

    @app.get("/api/fichiers/{nom_stockage}")
    async def telecharger(nom_stockage: str):
        """Toujours en pièce jointe, sous le nom d'origine."""
        fichier, chemin = trouver_fichier(nom_stockage)
        return FileResponse(
            chemin,
            media_type="application/octet-stream",
            filename=fichier["nom_original"],
            headers=SANS_DEVINER,
        )

    @app.get("/api/fichiers/{nom_stockage}/apercu")
    async def apercu(nom_stockage: str):
        """Affichage dans la page, pour les images JPEG, PNG, GIF et WebP seulement."""
        fichier, chemin = trouver_fichier(nom_stockage)
        if not fichier["type"].startswith("image/"):
            raise HTTPException(404)
        entetes = {**SANS_DEVINER, "Cache-Control": "max-age=86400"}
        return FileResponse(chemin, media_type=fichier["type"], headers=entetes)

    # --- Chat en temps réel ---

    async def envoyer_file(websocket, file):
        """Envoie au navigateur, dans l'ordre, ce qui arrive dans sa file."""
        try:
            while True:
                await websocket.send_json(await file.get())
        except (WebSocketDisconnect, RuntimeError):
            pass  # le navigateur est parti entre-temps

    def traiter(evenement, utilisateur, file):
        """Traite ce que le navigateur envoie."""
        if evenement.get("type") == "ping":
            file.put_nowait({"type": "pong"})
        elif evenement.get("type") == "message":
            contenu = regles.nettoyer_message(str(evenement.get("contenu", "")))
            message = base.ajouter_message(utilisateur["id"], contenu)
            connexions.diffuser({"type": "message", "message": message})

    async def recevoir(websocket):
        """Lit un objet JSON. Tout autre contenu est ignoré."""
        try:
            evenement = json.loads(await websocket.receive_text())
        except (ValueError, KeyError):
            return {}
        return evenement if isinstance(evenement, dict) else {}

    @app.websocket("/ws")
    async def chat(websocket: WebSocket):
        await websocket.accept()
        try:
            # Le premier message du navigateur contient le jeton secret.
            bonjour = await asyncio.wait_for(recevoir(websocket), timeout=10)
        except (WebSocketDisconnect, asyncio.TimeoutError):
            return
        utilisateur = base.utilisateur_par_jeton(str(bonjour.get("jeton", "")))
        if utilisateur is None:
            await websocket.send_json({"type": "refus"})
            await websocket.close()
            return

        file = connexions.ajouter(utilisateur)
        # Après une coupure, le navigateur indique le dernier message reçu.
        dernier_id = bonjour.get("dernier_id")
        reprise = type(dernier_id) is int and 0 <= dernier_id < 2**63
        file.put_nowait({
            "type": "bienvenue",
            "moi": utilisateur,
            "messages": base.messages_apres(dernier_id) if reprise else base.derniers_messages(),
        })
        connexions.diffuser_liste()

        envoi = asyncio.create_task(envoyer_file(websocket, file))
        try:
            while True:
                evenement = await recevoir(websocket)
                try:
                    traiter(evenement, utilisateur, file)
                except ErreurRegle as erreur:
                    file.put_nowait({"type": "erreur", "message": erreur.message})
        except (WebSocketDisconnect, RuntimeError):
            pass  # départ normal, ou connexion perdue pendant un envoi
        finally:
            envoi.cancel()
            connexions.retirer(file)
            connexions.diffuser_liste()

    # La page web, en dernier pour ne pas masquer les routes ci-dessus.
    app.mount("/", PagesSansCache(directory=config.DOSSIER_WEB, html=True))
    return app
