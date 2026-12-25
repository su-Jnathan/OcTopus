# OcTopus

<!-- GitHub choisit le logo selon le thème clair ou sombre du visiteur. -->
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="octopus-logo-fond-sombre.png">
    <img src="octopus-logo-noir.png" alt="Logo OcTopus : une pieuvre à côté du nom" width="480">
  </picture>
</p>

Chat de groupe et partage de fichiers **sans Internet**, sur un réseau local.
Projet réalisé pour le hackathon Orange.

Un PC principal (l'hôte) crée un point d'accès Wi-Fi et lance le serveur. Les autres PC rejoignent
ce Wi-Fi et ouvrent une adresse dans leur navigateur. Rien n'est installé sur les autres PC.

![La discussion : la liste des connectés à gauche, les messages et une image partagée à droite](docs/images/discussion.png)

## Aperçu

| Arrivée : un pseudo, une photo facultative | Fichiers : tout retrouver et rechercher |
|---|---|
| ![Écran d'arrivée avec le choix du pseudo et de la photo](docs/images/arrivee.png) | ![Page Fichiers avec la recherche et trois fichiers partagés](docs/images/fichiers.png) |

Chacun peut aussi choisir le thème noir :

![La même discussion avec le thème noir](docs/images/theme-noir.png)

## 1. Installer (sur le PC principal seulement)

Il faut Windows 10 ou 11 et [Python](https://www.python.org/downloads/) 3.10 ou plus récent.
Pendant son installation, cochez **Add python.exe to PATH**.

**Avant le hackathon, avec Internet :**

1. Double-cliquez sur `preparer_paquets.bat`. Les paquets Python sont téléchargés dans `paquets`.
2. Double-cliquez sur `installer.bat`.

**Sur un PC de secours, sans Internet :** copiez le dossier OcTopus avec `paquets`, mais sans `.venv`,
puis lancez `installer.bat`. Ce PC doit avoir la même version de Python (par exemple 3.14) que celui
qui a téléchargé les paquets.

> Le dossier `paquets` n'est pas dans Git. Après un `git clone`, relancez `preparer_paquets.bat`.

## 2. Préparer Windows

### Pare-feu : autoriser le port 8000

À faire une fois, dans un terminal ouvert **en tant qu'administrateur** :

```
netsh advfirewall firewall add rule name="OcTopus" dir=in action=allow protocol=TCP localport=8000
```

Si Windows affiche une fenêtre au premier lancement, cochez les réseaux privés **et** publics, puis
autorisez : le point d'accès est souvent classé comme réseau public.

Pour retirer la règle après le hackathon :

```
netsh advfirewall firewall delete rule name="OcTopus"
```

### Mise en veille : la désactiver

Si le PC principal se met en veille, le chat s'arrête pour tout le monde.

- Branchez le PC sur le secteur.
- Paramètres > Système > Alimentation : mise en veille sur **Jamais**.
- Ne rabattez pas l'écran.

### Point d'accès Wi-Fi

1. Paramètres > Réseau et Internet > **Point d'accès sans fil mobile**.
2. Choisissez un nom et un mot de passe, puis activez-le.
3. Désactivez l'option **Économie d'énergie** : elle coupe le point d'accès quand personne n'est connecté.

Le point d'accès Windows accepte **8 appareils au maximum**, et Windows peut refuser de l'activer sans
Internet. Testez-le tôt. Dans ces deux cas, utilisez la solution de secours.

### Solution de secours : un routeur Wi-Fi

N'importe quelle box ou routeur convient, même sans abonnement ni câble Internet.

1. Allumez le routeur et connectez-y le PC principal, par câble si possible.
2. Connectez les autres PC au Wi-Fi du routeur.
3. Lancez `lancer.bat` et communiquez l'adresse affichée. Elle ne sera pas `192.168.137.1`.
4. Si les PC ne se voient pas, désactivez « isolation des clients » (ou « réseau invité ») sur le routeur.

## 3. Lancer

1. Activez le point d'accès, puis double-cliquez sur `lancer.bat`.
2. Communiquez le nom du Wi-Fi, son mot de passe et l'adresse affichée, en général
   `http://192.168.137.1:8000`.
3. Sur les autres PC : rejoignez le Wi-Fi et ouvrez l'adresse, en tapant bien `http://`.
   Si Windows signale « Pas d'Internet », restez connecté : c'est normal.
4. Pour arrêter : `Ctrl+C` dans la fenêtre du serveur.

L'hôte peut participer au chat avec `http://localhost:8000`.

## 4. Effacer l'historique

Arrêtez le serveur, lancez `effacer.bat` et tapez `EFFACER`. Les messages, fichiers, photos **et profils**
sont supprimés : tous les pseudos redeviennent libres.

## 5. Dépannage

| Problème | Solution |
|---|---|
| La page ne s'ouvre pas sur un autre PC | Vérifiez qu'il est sur le bon Wi-Fi, que l'adresse commence par `http://` et finit par `:8000`, puis la règle du pare-feu |
| Plusieurs adresses sont affichées | Essayez-les dans l'ordre. Certaines appartiennent à des cartes virtuelles (WSL, VMware) |
| « Aucun réseau trouvé » | Activez le point d'accès, puis relancez `lancer.bat` |
| « Le port 8000 est déjà utilisé » | OcTopus tourne déjà dans une autre fenêtre : fermez-la |
| `installer.bat` échoue sans Internet | La version de Python n'est pas celle qui a téléchargé `paquets` |
| « Python est introuvable » | Réinstallez Python en cochant **Add python.exe to PATH** |
| Le pseudo est « déjà pris » alors que la personne est partie | Il lui reste réservé, sur son navigateur. Prenez-en un autre, ou effacez l'historique |
| « Connexion perdue » | Attendez : la reconnexion est automatique. Sinon, vérifiez le Wi-Fi et le PC principal |

## 6. Sécurité

Le mot de passe du Wi-Fi est la seule protection. Les échanges ne sont pas chiffrés par OcTopus :
n'envoyez pas de documents confidentiels. OcTopus n'analyse pas les fichiers : n'ouvrez que ceux que vous attendez.

## 7. Pour les développeurs

```
serveur/          le serveur Python
  config.py       réglages (port, tailles maximales)
  regles.py       règles de gestion
  base.py         base SQLite
  connexions.py   navigateurs connectés et diffusion des messages
  app.py          routes HTTP et WebSocket
  __main__.py     lancement et affichage des adresses
  effacer.py      effacement par l'hôte
web/              les pages Discussion et Fichiers, les styles (thèmes blanc et noir), les scripts, les polices et les images
tests/            tests automatiques
docs/images/      captures d'écran de ce README
donnees/          base et fichiers envoyés, créé au premier lancement, hors Git
```

Lancer les tests (Internet est nécessaire pour la première commande) :

```
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

Polices : Bricolage Grotesque et Atkinson Hyperlegible Next, sous licence SIL Open Font
(textes complets dans `web/polices`).
