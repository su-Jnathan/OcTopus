// Affichage des messages et de la liste des connectés.

import { avatarDe, creer, tailleLisible, trouver } from "./outils.js";

const zone = trouver("messages");
const boutonNouveaux = trouver("nouveaux-messages");

let dernierMessage = null;
let idsConnectes = null;
let suitLeBas = true; // faux quand la personne remonte lire l'historique

const estEnBas = () => zone.scrollHeight - zone.scrollTop - zone.clientHeight < 80;

function allerEnBas() {
  zone.scrollTop = zone.scrollHeight;
  suitLeBas = true;
  boutonNouveaux.hidden = true;
}
boutonNouveaux.addEventListener("click", allerEnBas);
zone.addEventListener("scroll", () => {
  suitLeBas = estEnBas();
  if (suitLeBas) boutonNouveaux.hidden = true;
});
// Quand la zone de rédaction grandit, le dernier message reste visible.
new ResizeObserver(() => {
  if (suitLeBas) allerEnBas();
}).observe(zone);

function creerFichier(fichier) {
  const bloc = creer("div", "fichier");
  const lien = creer("a", "", "Télécharger");
  lien.href = fichier.adresse;
  lien.download = fichier.nom;
  lien.setAttribute("aria-label", `Télécharger ${fichier.nom}`);
  bloc.append(
    creer("span", "fichier-nom", fichier.nom),
    creer("span", "fichier-taille", tailleLisible(fichier.taille)),
    lien,
  );
  return bloc;
}

function creerApercu(fichier) {
  const lien = creer("a", "image");
  lien.href = `${fichier.adresse}/apercu`;
  lien.target = "_blank";
  const image = creer("img");
  image.loading = "lazy";
  image.src = lien.href;
  image.alt = `Aperçu de ${fichier.nom}`;
  // Image abîmée : on garde seulement le lien de téléchargement.
  image.onerror = () => lien.remove();
  lien.append(image);
  return lien;
}

function creerMessage(message, estAMoi, estSuite) {
  const element = creer("article", "message");
  element.id = `message-${message.id}`; // pour y revenir depuis la page « Fichiers »
  element.classList.toggle("a-moi", estAMoi);
  element.classList.toggle("suite", estSuite);

  const bulle = creer("div", "bulle");
  if (message.fichier?.image) bulle.append(creerApercu(message.fichier));
  if (message.fichier) bulle.append(creerFichier(message.fichier));
  if (message.contenu) bulle.append(creer("p", "texte", message.contenu));

  const heure = creer("time", "heure", new Date(message.date_envoi)
    .toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }));
  heure.dateTime = message.date_envoi;

  const corps = creer("div", "corps");
  corps.append(creer("span", "auteur", estAMoi ? "Vous" : message.auteur.pseudo), bulle, heure);
  element.append(avatarDe(message.auteur), corps);
  return element;
}

export function ajouterMessages(messages, monId) {
  let aDefiler = suitLeBas;

  for (const message of messages) {
    const jour = new Date(message.date_envoi).toLocaleDateString("fr-FR",
      { weekday: "long", day: "numeric", month: "long" });
    const nouveauJour = jour !== dernierMessage?.jour;
    if (nouveauJour) zone.append(creer("p", "jour", jour));

    const estAMoi = message.auteur.id === monId;
    const estSuite = !nouveauJour && message.auteur.id === dernierMessage.auteurId;
    zone.append(creerMessage(message, estAMoi, estSuite));
    dernierMessage = { jour, auteurId: message.auteur.id };
    if (estAMoi) aDefiler = true;
  }

  trouver("aucun-message").hidden = dernierMessage !== null;
  if (aDefiler) allerEnBas();
  else if (messages.length) boutonNouveaux.hidden = false;
}

export function afficherConnectes(connectes, monId) {
  const nombre = connectes.length;
  trouver("titre-connectes").textContent = nombre > 1 ? `${nombre} connectés` : "1 connecté";

  trouver("liste-connectes").replaceChildren(...connectes.map((utilisateur) => {
    const ligne = creer("li");
    const nom = creer("span", "nom",
      utilisateur.id === monId ? `${utilisateur.pseudo} (vous)` : utilisateur.pseudo);
    nom.title = utilisateur.pseudo;
    ligne.append(avatarDe(utilisateur), nom);
    // L'anneau de la personne qui arrive clignote, comme sur la vraie pieuvre.
    ligne.classList.toggle("nouveau", idsConnectes !== null && !idsConnectes.has(utilisateur.id));
    return ligne;
  }));
  idsConnectes = new Set(connectes.map((utilisateur) => utilisateur.id));
}
