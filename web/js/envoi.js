// Zone de rédaction : texte, pièce jointe et envoi des fichiers.

import { MO, tailleLisible, trouver } from "./outils.js";

const TAILLE_MAX = 100 * MO;

const champMessage = trouver("champ-message");
const champFichier = trouver("champ-fichier");
const formulaire = trouver("formulaire-message");
const zoneDepot = trouver("zone-depot");

let fichierJoint = null;
let envoiEnCours = null; // la requête en cours, une seule à la fois

export function afficherErreur(texte) {
  trouver("erreur-chat").textContent = texte;
}

function ajusterHauteur() {
  champMessage.style.height = "auto";
  champMessage.style.height = `${champMessage.scrollHeight + 4}px`; // + les bordures
}

function joindre(fichier) {
  fichierJoint = fichier;
  trouver("piece-jointe").hidden = !fichier;
  if (fichier) {
    trouver("piece-jointe-nom").textContent = `${fichier.name} (${tailleLisible(fichier.size)})`;
    champMessage.focus();
  }
}

function proposerFichier(fichier) {
  afficherErreur("");
  if (envoiEnCours) {
    afficherErreur("Un fichier est déjà en cours d'envoi. Attendez la fin pour en joindre un autre.");
  } else if (fichier.size > TAILLE_MAX) {
    afficherErreur(`« ${fichier.name} » est trop gros : la taille maximale est de 100 Mo.`);
  } else {
    joindre(fichier);
  }
}

// XMLHttpRequest et non fetch : lui seul donne la progression de l'envoi.
function envoyerFichier(fichier, texte, jeton) {
  const requete = new XMLHttpRequest();
  const barre = trouver("envoi-barre");
  const afficherEnvoi = (enCours) => {
    envoiEnCours = enCours ? requete : null;
    trouver("envoi-en-cours").hidden = !enCours;
    champFichier.disabled = enCours;
    trouver("bouton-fichier").classList.toggle("inactif", enCours);
  };
  // En cas d'échec, on remet le fichier et le texte pour réessayer facilement.
  const echec = (raison) => {
    afficherEnvoi(false);
    joindre(fichier);
    if (!champMessage.value) champMessage.value = texte;
    ajusterHauteur();
    afficherErreur(raison);
  };

  requete.upload.onprogress = (avancee) => {
    const pourcent = Math.floor((avancee.loaded / avancee.total) * 100) || 0;
    barre.value = pourcent;
    trouver("envoi-texte").textContent = `${fichier.name} : ${pourcent} %`;
  };
  requete.onload = () => {
    if (requete.status === 200) {
      afficherEnvoi(false); // le message arrive à tous par le WebSocket
      return;
    }
    let raison = "Le PC principal a refusé le fichier.";
    try {
      raison = JSON.parse(requete.responseText).erreur || raison;
    } catch { /* réponse illisible : on garde le message général */ }
    echec(raison);
  };
  requete.onerror = () => echec("Le fichier n'est pas parti. Vérifiez la connexion puis réessayez.");
  requete.onabort = () => echec("");

  barre.value = 0;
  trouver("envoi-texte").textContent = `${fichier.name} : 0 %`;
  afficherEnvoi(true);
  requete.open("POST", "/api/fichiers");
  requete.setRequestHeader("X-Jeton", jeton);
  requete.setRequestHeader("X-Nom", encodeURIComponent(fichier.name.toWellFormed()));
  requete.setRequestHeader("X-Texte", encodeURIComponent(texte.toWellFormed()));
  requete.send(fichier);
}

export function preparerRedaction(jeton, envoyerTexte) {
  formulaire.addEventListener("submit", (evenement) => {
    evenement.preventDefault();
    const texte = champMessage.value.trim();
    if (!texte && !fichierJoint) return;
    afficherErreur("");
    if (fichierJoint) {
      envoyerFichier(fichierJoint, texte, jeton);
      joindre(null);
    } else {
      envoyerTexte(texte);
    }
    champMessage.value = "";
    ajusterHauteur();
    champMessage.focus();
  });

  // Entrée envoie, Maj+Entrée va à la ligne.
  champMessage.addEventListener("keydown", (evenement) => {
    if (evenement.key === "Enter" && !evenement.shiftKey && !evenement.isComposing) {
      evenement.preventDefault();
      formulaire.requestSubmit();
    }
  });
  champMessage.addEventListener("input", ajusterHauteur);

  champFichier.addEventListener("change", () => {
    const fichier = champFichier.files[0];
    champFichier.value = "";
    if (fichier) proposerFichier(fichier);
  });
  trouver("retirer-fichier").addEventListener("click", () => joindre(null));
  trouver("annuler-envoi").addEventListener("click", () => envoiEnCours?.abort());

  // --- Glisser-déposer ---
  const contientFichier = (evenement) => evenement.dataTransfer?.types.includes("Files");
  document.addEventListener("dragover", (evenement) => {
    if (contientFichier(evenement)) zoneDepot.hidden = false;
  });
  document.addEventListener("dragleave", (evenement) => {
    if (!evenement.relatedTarget) zoneDepot.hidden = true; // sortie de la fenêtre
  });
  document.addEventListener("drop", (evenement) => {
    zoneDepot.hidden = true;
    if (!contientFichier(evenement)) return;
    const elements = evenement.dataTransfer.items;
    if (evenement.dataTransfer.files.length !== 1) {
      afficherErreur("Déposez un seul fichier à la fois.");
    } else if (elements[0].webkitGetAsEntry?.()?.isDirectory) {
      afficherErreur("Un dossier ne peut pas être envoyé. Compressez-le en .zip d'abord.");
    } else {
      proposerFichier(evenement.dataTransfer.files[0]);
    }
  });

  champMessage.focus();
}
