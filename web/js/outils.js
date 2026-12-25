// Petites fonctions utilisées partout.

export const MO = 1024 * 1024;

export const trouver = (id) => document.getElementById(id);

// Crée un élément. Le texte passe toujours par textContent, jamais innerHTML :
// du code HTML écrit dans un message s'affiche sans être exécuté.
export function creer(balise, classe = "", texte = "") {
  const element = document.createElement(balise);
  element.className = classe;
  element.textContent = texte;
  return element;
}

// « Awa Traoré » donne AT, « Malo » donne MA.
export function initiales(pseudo) {
  const mots = pseudo.trim().split(/\s+/);
  // Array.from ne coupe pas les emojis en deux.
  const lettres = mots.length > 1
    ? Array.from(mots[0])[0] + Array.from(mots[1])[0]
    : Array.from(mots[0]).slice(0, 2).join("");
  return lettres.toUpperCase();
}

export function creerAvatar(pseudo, adressePhoto) {
  if (!adressePhoto) {
    const avatar = creer("div", "avatar", initiales(pseudo));
    avatar.setAttribute("aria-hidden", "true");
    return avatar;
  }
  const avatar = creer("div", "avatar");
  const image = creer("img");
  image.src = adressePhoto;
  image.alt = "";
  avatar.append(image);
  return avatar;
}

export function avatarDe(utilisateur) {
  return creerAvatar(utilisateur.pseudo, utilisateur.photo && `/api/photos/${utilisateur.photo}`);
}

export function tailleLisible(octets) {
  if (octets < 1024) return `${octets} o`;
  if (octets < MO) return `${Math.round(octets / 1024)} Ko`;
  return `${(octets / MO).toLocaleString("fr-FR", { maximumFractionDigits: 1 })} Mo`;
}
