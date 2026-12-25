// Connexion WebSocket, avec reconnexion automatique.

const DELAI_RECONNEXION = 2000;
const DELAI_PING = 4000;
const PINGS_SANS_REPONSE = 3;

// options :
//   bonjour()            renvoie le premier objet à envoyer (jeton, dernier message reçu)
//   surEvenement(objet)  appelé pour chaque événement du serveur
//   surCoupure()         appelé quand la connexion est perdue
export function ouvrirConnexion({ bonjour, surEvenement, surCoupure }) {
  let socket;
  let minuterie;
  let sansReponse = 0;
  let arretee = false;

  function connecter() {
    socket = new WebSocket(`ws://${location.host}/ws`);
    sansReponse = 0;
    socket.onopen = () => envoyer(bonjour());
    socket.onmessage = (message) => {
      sansReponse = 0;
      const evenement = JSON.parse(message.data);
      if (evenement.type !== "pong") surEvenement(evenement);
    };
    socket.onclose = perdue;
    // Si le Wi-Fi tombe, le navigateur peut ne rien signaler : on vérifie
    // régulièrement que le serveur répond encore.
    minuterie = setInterval(() => {
      if (sansReponse >= PINGS_SANS_REPONSE) {
        perdue();
        return;
      }
      sansReponse += 1;
      envoyer({ type: "ping" });
    }, DELAI_PING);
  }

  function fermer() {
    clearInterval(minuterie);
    socket.onopen = socket.onmessage = socket.onclose = null;
    socket.close();
  }

  function perdue() {
    fermer();
    if (arretee) return;
    surCoupure();
    setTimeout(connecter, DELAI_RECONNEXION);
  }

  function envoyer(objet) {
    if (socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify(objet));
  }

  function arreter() {
    arretee = true;
    fermer();
  }

  connecter();
  return { envoyer, arreter };
}
