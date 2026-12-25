// Page « Fichiers » : tous les fichiers partagés, avec une recherche.

import { creer, tailleLisible, trouver } from "./outils.js";

const pageDiscussion = trouver("page-discussion");
const pageFichiers = trouver("page-fichiers");
const ongletDiscussion = trouver("onglet-discussion");
const ongletFichiers = trouver("onglet-fichiers");
const recherche = trouver("recherche-fichier");
const avis = trouver("avis-fichiers");
const liste = trouver("liste-fichiers");

// Sans majuscules ni accents : « resume » trouve « Résumé ».
const simplifier = (texte) =>
  texte.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();

export function preparerPageFichiers(jeton) {
  let messages = []; // les messages qui contiennent un fichier, du plus récent au plus ancien
  let nonLus = 0;    // messages arrivés pendant qu'on regarde les fichiers

  function changerPage(versFichiers) {
    pageFichiers.hidden = !versFichiers;
    pageDiscussion.inert = versFichiers; // hors d'atteinte du clavier quand elle est cachée
    ongletFichiers.toggleAttribute("aria-current", versFichiers);
    ongletDiscussion.toggleAttribute("aria-current", !versFichiers);
    nonLus = 0;
    ongletDiscussion.textContent = "Discussion";
    if (versFichiers) actualiser();
  }

  function voirMessage(element) {
    changerPage(false);
    element.scrollIntoView({ block: "center" });
    element.classList.remove("repere");
    void element.offsetWidth; // relance l'animation si on revient au même message
    element.classList.add("repere");
  }

  function creerVignette(fichier) {
    const point = fichier.nom.lastIndexOf(".");
    const extension = point > 0 ? fichier.nom.slice(point + 1, point + 5).toUpperCase() : "";
    const vignette = creer("div", "vignette", extension || "?");
    vignette.setAttribute("aria-hidden", "true");
    if (fichier.image) {
      const image = creer("img");
      image.loading = "lazy";
      image.src = `${fichier.adresse}/apercu`;
      image.alt = "";
      image.onerror = () => vignette.replaceChildren(extension || "?");
      vignette.replaceChildren(image);
    }
    return vignette;
  }

  function creerLigne(message) {
    const { fichier, auteur } = message;
    const date = new Date(message.date_envoi).toLocaleString("fr-FR",
      { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });

    const infos = creer("div", "fichier-infos");
    infos.append(
      creer("p", "fichier-nom", fichier.nom),
      creer("p", "fichier-detail", `${tailleLisible(fichier.taille)}, envoyé par ${auteur.pseudo} le ${date}`),
    );

    const actions = creer("div", "fichier-actions");
    // Un message trop ancien n'est plus affiché dans la discussion.
    const dansLeChat = trouver(`message-${message.id}`);
    if (dansLeChat) {
      const bouton = creer("button", "lien", "Voir dans la discussion");
      bouton.type = "button";
      bouton.addEventListener("click", () => voirMessage(dansLeChat));
      actions.append(bouton);
    }
    const lien = creer("a", "", "Télécharger");
    lien.href = fichier.adresse;
    lien.download = fichier.nom;
    lien.setAttribute("aria-label", `Télécharger ${fichier.nom}`);
    actions.append(lien);

    const ligne = creer("li");
    ligne.append(creerVignette(fichier), infos, actions);
    return ligne;
  }

  function afficher() {
    const cherche = simplifier(recherche.value.trim());
    const trouves = messages.filter((message) =>
      simplifier(`${message.fichier.nom} ${message.auteur.pseudo}`).includes(cherche));
    if (!messages.length) {
      avis.textContent = "Aucun fichier pour l'instant. Joignez-en un depuis la discussion.";
    } else if (!trouves.length) {
      avis.textContent = "Aucun fichier ne correspond à cette recherche.";
    } else {
      avis.textContent = trouves.length > 1 ? `${trouves.length} fichiers` : "1 fichier";
    }
    liste.replaceChildren(...trouves.map(creerLigne));
  }

  // Redemande la liste complète au serveur, si la page est affichée.
  async function actualiser() {
    if (pageFichiers.hidden) return;
    try {
      const reponse = await fetch("/api/fichiers", { headers: { "X-Jeton": jeton } });
      if (!reponse.ok) throw new Error(`réponse ${reponse.status}`);
      messages = await reponse.json();
      afficher();
    } catch {
      avis.textContent = "La liste n'a pas pu être chargée. Elle s'affichera au retour de la connexion.";
    }
  }

  // Appelé à chaque nouveau message du chat.
  function signaler(message) {
    if (pageFichiers.hidden) return;
    nonLus += 1;
    ongletDiscussion.textContent = `Discussion (${nonLus})`;
    if (message.fichier) actualiser();
  }

  ongletDiscussion.addEventListener("click", () => changerPage(false));
  ongletFichiers.addEventListener("click", () => changerPage(true));
  recherche.addEventListener("input", afficher);
  // Un fichier déposé se joint à un message : on revient à la discussion.
  document.addEventListener("drop", () => changerPage(false));

  return { actualiser, signaler };
}
