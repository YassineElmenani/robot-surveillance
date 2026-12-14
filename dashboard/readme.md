# VISIONGUARD — GUIDE D'INSTALLATION DU BACKEND

## Projet Robot Surveillance — VisionGuard

### Objectif

Ce guide explique comment installer le backend et le dashboard VisionGuard sur un PC Windows, puis connecter le Raspberry Pi à ce PC pour envoyer les événements de détection et les images.

Le fonctionnement est simple :

- **PC Windows :** héberge le serveur Flask, le dashboard et la base de données SQLite.
- **Raspberry Pi :** capture les images, effectue la détection et envoie les événements au PC.

---

## 1. Récupérer le projet

Ouvrir PowerShell et exécuter :

```powershell
git clone -b feature/vision-dashboard https://github.com/YassineElmenani/robot-surveillance.git
cd robot-surveillance
```

Cette commande récupère directement la branche contenant le backend et le frontend du dashboard.

## 2. Préparer l'environnement Python

Vérifier que Python est installé :

```powershell
python --version
```

Créer et activer l'environnement virtuel :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Installer les dépendances :

```powershell
pip install -r dashboard/requirements.txt
```

## 3. Initialiser la base de données

Depuis le dossier principal du projet, exécuter :

```powershell
python dashboard/database.py
```

Cette commande crée automatiquement la base de données :

`dashboard/instance/robot_surveillance.db`

Cette étape est à effectuer une seule fois sur le PC.

## 4. Configurer la clé API (API KEY)

La clé API permet de sécuriser les communications entre le Raspberry Pi et le serveur Flask.

**Important : il faut utiliser exactement la même clé API que celle déjà configurée sur le Raspberry Pi. Il ne faut pas en générer une nouvelle.**

### A. Récupérer la clé depuis le Raspberry Pi

Se connecter au Raspberry Pi et ouvrir son fichier de configuration :

```bash
nano ~/.config/robot-surveillance.env
```

Repérer la ligne suivante :

```text
DASHBOARD_API_KEY=...
```

Copier uniquement la valeur située après le signe `=`.

Quitter le fichier avec `Ctrl + X`, sans modifier sa configuration.

### B. Configurer la clé sur le PC Windows

Sur le PC Windows, ouvrir PowerShell et exécuter :

```powershell
[Environment]::SetEnvironmentVariable("DASHBOARD_API_KEY", "COLLER_LA_CLE_ICI", "User")
```

Remplacer `COLLER_LA_CLE_ICI` par la clé récupérée sur le Raspberry Pi.

Cette commande enregistre la variable dans l'environnement utilisateur Windows. Elle restera disponible après le redémarrage du PC.

Fermer PowerShell, puis ouvrir une nouvelle fenêtre pour que la variable soit chargée.

Vérifier sa présence sans afficher la clé :

```powershell
if ($env:DASHBOARD_API_KEY) { "API key configured" } else { "API key missing" }
```

### C. Règles de confidentialité

**La clé API doit rester strictement privée.**

- Ne jamais publier la clé sur GitHub.
- Ne jamais l'ajouter directement dans le code source.
- Ne jamais la partager dans un message, une capture d'écran ou un document public.
- Ne pas envoyer le fichier `robot-surveillance.env` à d'autres personnes.

Chaque PC qui héberge le serveur doit configurer la même clé localement, sans l'intégrer au dépôt Git.

## 5. Lancer le serveur Flask

Depuis PowerShell :

```powershell
cd robot-surveillance
.\.venv\Scripts\Activate.ps1
cd dashboard
python app.py
```

Le serveur Flask doit écouter sur :

`0.0.0.0:5000`

Le dashboard est accessible depuis le navigateur du PC à l'adresse :

`http://127.0.0.1:5000`

**Important :** garder cette fenêtre PowerShell ouverte pendant l'utilisation du dashboard. Le serveur doit rester actif pour recevoir les événements du Raspberry Pi.

## 6. Connecter le Raspberry Pi au PC

Les deux appareils doivent être connectés au même réseau local.

### A. Trouver l'adresse IP du PC

Sur Windows, exécuter :

```powershell
ipconfig
```

Repérer l'adresse IPv4 de la connexion réseau utilisée.

### B. Autoriser la connexion sur le port 5000

Ouvrir PowerShell en tant qu'administrateur et exécuter :

```powershell
New-NetFirewallRule -DisplayName "VisionGuard Flask Server" -Direction Inbound -Protocol TCP -LocalPort 5000 -Action Allow
```

### C. Modifier l'adresse du serveur sur le Raspberry Pi

Sur le Raspberry Pi, ouvrir :

```bash
nano ~/.config/robot-surveillance.env
```

Modifier uniquement l'adresse du serveur :

```text
DASHBOARD_URL=http://ADRESSE_IP_DU_PC:5000/api/events
```

Remplacer `ADRESSE_IP_DU_PC` par l'adresse IPv4 trouvée précédemment.

**Ne pas modifier la clé `DASHBOARD_API_KEY`** si elle est déjà configurée correctement.

Enregistrer avec `Ctrl + O`, valider avec `Entrée`, puis quitter avec `Ctrl + X`.

## 7. Tester la connexion

Depuis le terminal du Raspberry Pi, tester l'accès au serveur :

```bash
curl http://ADRESSE_IP_DU_PC:5000/api/health
```

Si le serveur répond, la connexion réseau fonctionne.

Ensuite, démarrer le service du Raspberry Pi :

```bash
sudo systemctl start robot-video.service
```

Le Raspberry Pi pourra alors envoyer les événements et les images au backend.

---

## 8. Démarrage lors des prochaines utilisations

Il n'est pas nécessaire de refaire toute l'installation.

**Sur le PC Windows :**

```powershell
cd robot-surveillance
.\.venv\Scripts\Activate.ps1
cd dashboard
python app.py
```

**Sur le Raspberry Pi :**

```bash
sudo systemctl start robot-video.service
```

Le dashboard sera accessible à l'adresse :

`http://127.0.0.1:5000`

---

## Résumé du fonctionnement

| Élément | Rôle |
|---|---|
| PC Windows | Héberge le serveur Flask et le dashboard |
| SQLite | Stocke les événements et les informations |
| Raspberry Pi | Capture les images et effectue les détections |
| API REST | Assure la communication entre les deux appareils |
| API KEY | Protège les communications entre le Raspberry Pi et le serveur |

**À retenir :**
- Le PC et le Raspberry Pi doivent être sur le même réseau.
- Le serveur Flask doit rester lancé sur le PC.
- Si l'adresse IP du PC change, il faut mettre à jour `DASHBOARD_URL` sur le Raspberry Pi.
- La même clé API doit être configurée sur les deux appareils.
- La clé API doit toujours rester privée.
