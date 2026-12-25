// Point de départ : choisit l'écran à afficher et relie les autres modules.

import { afficherArrivee } from "./arrivee.js";
import { ouvrirConnexion } from "./connexion.js";
import { afficherErreur, preparerRedaction } from "./envoi.js";
import { preparerPageFichiers } from "./fichiers.js";
import { afficherConnectes, ajouterMessages } from "./messages.js";
import { trouver } from "./outils.js";

const CLE_JETON = "octopus-jeton";
const CLE_AVIS = "octopus-avis";

function entrerDansLeChat(jeton) {
  let monId = null;
  let connecte = false;
  let dernierId = null;  // dernier message reçu, pour rattraper ceux manqués
  let nonConfirmes = []; // textes envoyés que le serveur n'a pas encore renvoyés

  trouver("ecran-chat").hidden = false;
  const pageFichiers = preparerPageFichiers(jeton);

  function afficherEtat() {
    const etat = trouver("etat");
    etat.classList.toggle("coupee", !connecte);
    if (connecte) {
      etat.textContent = "Connecté au PC principal";
    } else {
      const attente = nonConfirmes.length
        ? " Vos messages partiront au retour de la connexion." : "";
      etat.textContent = `Connexion perdue. Nouvel essai en cours…${attente}`;
    }
  }

  function recevoirMessages(messages) {
    for (const message of messages) {
      dernierId = message.id;
      if (message.auteur.id === monId && !message.fichier) {
        const position = nonConfirmes.indexOf(message.contenu);
        if (position >= 0) nonConfirmes.splice(position, 1);
      }
    }
    ajouterMessages(messages, monId);
  }

  const connexion = ouvrirConnexion({
    bonjour: () => ({ jeton, dernier_id: dernierId }),

    surEvenement(evenement) {
      switch (evenement.type) {
        case "bienvenue":
          monId = evenement.moi.id;
          connecte = true;
          dernierId ??= 0;
          recevoirMessages(evenement.messages);
          pageFichiers.actualiser();
          // Ce qui n'est pas arrivé avant la coupure est renvoyé.
          for (const contenu of nonConfirmes) connexion.envoyer({ type: "message", contenu });
          afficherEtat();
          break;
        case "message":
          recevoirMessages([evenement.message]);
          pageFichiers.signaler(evenement.message);
          break;
        case "connectes":
          afficherConnectes(evenement.connectes, monId);
          break;
        case "erreur":
          nonConfirmes = [];
          afficherErreur(evenement.message);
          break;
        case "refus":
          // L'hôte a effacé les données : ce profil n'existe plus.
          connexion.arreter();
          localStorage.removeItem(CLE_JETON);
          sessionStorage.setItem(CLE_AVIS, "Votre ancien profil a été effacé du PC principal. Choisissez un pseudo.");
          location.reload();
          break;
      }
    },

    surCoupure() {
      connecte = false;
      afficherEtat();
    },
  });

  preparerRedaction(jeton, (contenu) => {
    nonConfirmes.push(contenu);
    if (connecte) connexion.envoyer({ type: "message", contenu });
    else afficherEtat();
  });
}

// Un fichier lâché à côté de la zone prévue ne doit pas remplacer la page.
for (const type of ["dragover", "drop"]) {
  document.addEventListener(type, (evenement) => evenement.preventDefault());
}

const jetonConnu = localStorage.getItem(CLE_JETON);
if (jetonConnu) {
  entrerDansLeChat(jetonConnu);
} else {
  const avis = sessionStorage.getItem(CLE_AVIS) ?? "";
  sessionStorage.removeItem(CLE_AVIS);
  afficherArrivee(avis, (jeton) => {
    localStorage.setItem(CLE_JETON, jeton);
    entrerDansLeChat(jeton);
  });
}
