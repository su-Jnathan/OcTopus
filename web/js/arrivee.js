// Écran d'arrivée : pseudo, photo, puis création du profil.

import { MO, creerAvatar, trouver } from "./outils.js";

const TYPES_PHOTO = ["image/jpeg", "image/png", "image/webp"];

const champPseudo = trouver("champ-pseudo");
const champPhoto = trouver("champ-photo");
const erreur = trouver("erreur-arrivee");

let photo = null;
let adresseApercu = null;

function afficherApercu() {
  trouver("apercu-photo").replaceChildren(creerAvatar(champPseudo.value, adresseApercu));
  trouver("retirer-photo").hidden = !photo;
}

function choisirPhoto(fichier) {
  if (adresseApercu) URL.revokeObjectURL(adresseApercu);
  photo = fichier;
  adresseApercu = fichier && URL.createObjectURL(fichier);
  afficherApercu();
}

champPhoto.addEventListener("change", () => {
  const fichier = champPhoto.files[0];
  champPhoto.value = ""; // permet de choisir à nouveau le même fichier
  if (!fichier) return;
  erreur.textContent = "";
  if (!TYPES_PHOTO.includes(fichier.type)) {
    erreur.textContent = "La photo doit être une image JPEG, PNG ou WebP.";
  } else if (fichier.size > 5 * MO) {
    erreur.textContent = "La photo dépasse 5 Mo. Choisissez-en une plus légère.";
  } else {
    choisirPhoto(fichier);
  }
});
trouver("retirer-photo").addEventListener("click", () => choisirPhoto(null));
champPseudo.addEventListener("input", afficherApercu);

// Affiche l'écran ; appelle surArrivee(jeton) quand le serveur a accepté.
export function afficherArrivee(messageInitial, surArrivee) {
  trouver("ecran-arrivee").hidden = false;
  erreur.textContent = messageInitial;
  afficherApercu();
  champPseudo.focus();

  trouver("formulaire-arrivee").addEventListener("submit", async (evenement) => {
    evenement.preventDefault();
    const bouton = trouver("bouton-entrer");
    const longueur = Array.from(champPseudo.value.trim()).length;
    if (longueur < 2 || longueur > 20) {
      erreur.textContent = "Le pseudo doit contenir de 2 à 20 caractères.";
      champPseudo.focus();
      return;
    }

    erreur.textContent = "";
    bouton.disabled = true;
    try {
      const reponse = await fetch("/api/arrivee", {
        method: "POST",
        headers: { "X-Pseudo": encodeURIComponent(champPseudo.value.toWellFormed()) },
        body: photo,
      });
      const resultat = await reponse.json();
      if (reponse.ok) {
        trouver("ecran-arrivee").hidden = true;
        surArrivee(resultat.jeton);
      } else {
        erreur.textContent = resultat.erreur;
        champPseudo.focus();
      }
    } catch {
      erreur.textContent = "Le PC principal ne répond pas. Vérifiez votre Wi-Fi puis réessayez.";
    } finally {
      bouton.disabled = false;
    }
  });
}
