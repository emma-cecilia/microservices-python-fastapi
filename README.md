# Architecture microservices en Python / FastAPI

Projet académique illustrant une architecture back-end composée de plusieurs microservices Python exposés avec **FastAPI** et centralisés derrière une **API Gateway**.

## Objectifs

- Séparer les responsabilités en plusieurs services indépendants.
- Centraliser les appels via une API Gateway.
- Mettre en place une gestion de clés API et de crédits.
- Manipuler des données utilisateurs et messages avec MySQL.
- Illustrer une architecture extensible pouvant évoluer vers Docker et une chaîne CI/CD.

## Architecture du projet

![Diagramme de l’architecture microservices](docs/architecture-microservices.png)

```text
Projet_microservices_python_GitHub/
├── services/
│   ├── api_gateway/      # Point d'entrée unique - port 8000
│   ├── users/            # Gestion des utilisateurs - port 8003
│   ├── notifications/    # Notifications - port 8004
│   ├── stats/            # Statistiques - port 8005
│   ├── messages/         # Gestion des messages - port 8006
│   └── authorizer/       # Clés API / crédits - port 8007
├── docs/                 # Diagrammes et captures du projet
├── .env.example          # Exemple de configuration locale
├── .gitignore
├── requirements.txt
└── README.md
```

## Technologies

- Python
- FastAPI
- Uvicorn
- API REST
- MySQL / PyMySQL
- Requests
- Architecture microservices

## Prérequis

- Python 3.11+
- MySQL en local

## Installation

### 1. Créer l'environnement virtuel

```bash
python -m venv .venv
```

Windows :

```powershell
.venv\Scripts\activate
```

Linux / macOS :

```bash
source .venv/bin/activate
```

### 2. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 3. Configurer les variables d'environnement

Copier `.env.example` en `.env` et adapter les valeurs à votre environnement. Le fichier `.env` ne doit jamais être envoyé sur GitHub.

> Remarque : cette version lit directement les variables d'environnement du système. Vous pouvez les définir dans votre terminal ou utiliser votre méthode habituelle de chargement d'un fichier `.env`.

## Démarrage des services

Lancer chaque commande dans un terminal distinct, depuis la racine du projet :

```bash
uvicorn services.authorizer.main:app --host 127.0.0.1 --port 8007
uvicorn services.users.main:app --host 127.0.0.1 --port 8003
uvicorn services.notifications.main:app --host 127.0.0.1 --port 8004
uvicorn services.stats.main:app --host 127.0.0.1 --port 8005
uvicorn services.messages.main:app --host 127.0.0.1 --port 8006
uvicorn services.api_gateway.main:app --host 127.0.0.1 --port 8000
```

La documentation Swagger est disponible sur `/docs` pour chaque service, par exemple :

```text
http://127.0.0.1:8000/docs
```

## Exemple de test

### Créer une clé API

```bash
curl -X POST "http://127.0.0.1:8007/apiKey/create?scopes=users,messages"
```

Récupérer la valeur `key`, puis l'utiliser dans l'en-tête `Authorization` pour les appels protégés.

### Accéder aux statistiques via la Gateway

```bash
curl "http://127.0.0.1:8000/stats"
```

## Sécurité

- Aucun mot de passe ni token réel n'est versionné dans le dépôt.
- Les paramètres sensibles passent par des variables d'environnement.
- `.env` et `__pycache__` sont exclus par `.gitignore`.
- Pour un déploiement réel, HTTPS, gestion avancée des secrets, authentification robuste, logs centralisés et contrôles CORS doivent être configurés au niveau de l'infrastructure.

## Améliorations possibles

- Conteneuriser chaque service avec Docker.
- Ajouter `docker-compose.yml` pour démarrer l'ensemble de l'architecture.
- Ajouter des tests automatisés avec `pytest`.
- Mettre en place une CI/CD GitHub Actions ou GitLab CI.
- Ajouter une file de messages (RabbitMQ ou Kafka) pour les événements asynchrones.
- Centraliser les logs et la supervision.

## Auteur

Projet réalisé dans le cadre d'un parcours en Réseaux & Télécommunications et présenté dans un portfolio orienté vers le Data Management.
