# 🐳 Guide Docker - Cutter Optimizer

Ce guide explique comment démarrer et gérer l'application avec Docker Compose.

## Prérequis

- **Docker** : https://docs.docker.com/get-docker/
- **Docker Compose** : https://docs.docker.com/compose/install/

Vérifier installation :
```bash
docker --version
docker-compose --version
```

## Démarrage de l'application

### 1️⃣ Démarrage standard

```bash
# À partir de la racine du projet
docker-compose up

# En arrière-plan (mode détaché)
docker-compose up -d
```

**L'application démarre** :
- **Frontend** : http://localhost:3000
- **Backend API** : http://localhost:8000
- **API Docs (Swagger)** : http://localhost:8000/docs

### 2️⃣ Rebuild des images

Si vous modifiez le code ou les Dockerfile :

```bash
docker-compose up --build
```

### 3️⃣ Arrêt de l'application

```bash
# Arrêt simple
docker-compose down

# Arrêt + suppression volumes (données)
docker-compose down -v
```

## Gestion des conteneurs

### Voir les logs

```bash
# Tous les services
docker-compose logs

# Service spécifique
docker-compose logs backend
docker-compose logs frontend

# Suivi temps réel
docker-compose logs -f backend
```

### Accéder aux conteneurs

```bash
# Terminal backend
docker-compose exec backend bash

# Terminal frontend
docker-compose exec frontend sh

# Exemple : installer package manquant
docker-compose exec backend pip install nouvelle-dependency
```

### Restart

```bash
# Redémarrer tous les services
docker-compose restart

# Redémarrer service spécifique
docker-compose restart backend
```

## Dépannage

### Le port 3000 ou 8000 est déjà utilisé

```bash
# Trouver qui utilise le port
lsof -i :3000
lsof -i :8000

# Ou changer les ports dans docker-compose.yml
```

### Frontend ne peut pas accéder au backend

Vérifier que `REACT_APP_API_URL` pointe vers le bon endpoint. Par défaut :
```
http://backend:8000
```

(À l'intérieur du réseau Docker, utiliser le nom du service)

### Rebuild complet (depuis zéro)

```bash
docker-compose down -v
docker-compose up --build
```

## Mode développement

### Avec hot-reload

Le `docker-compose.yml` est configuré avec :
- Backend : uvicorn `--reload`
- Frontend : CRA avec hot-reload

Les changements de code sont détectés automatiquement.

### Éditer le code

1. Modifiez les fichiers localement
2. Les volumes font la synchro automatique
3. Le service se reload automatiquement

## Production (préparation)

Pour exécuter en production :

```bash
# Build images
docker build -t cutter-optimizer-backend backend/
docker build -t cutter-optimizer-frontend frontend/

# Déployer sur serveur...
docker-compose -f docker-compose.prod.yml up -d
```

## Fichiers importants

| Fichier | Usage |
|---------|-------|
| `docker-compose.yml` | Orchestration services |
| `backend/Dockerfile` | Image Python API |
| `frontend/Dockerfile` | Image Node React |
| `.env` | Variables d'environnement |
| `.dockerignore` | Fichiers ignorés lors build |

## Réseau Docker

Les services communiquent via le réseau `cutter-network` :
- Frontend → Backend : `http://backend:8000`
- Backend → (libre) |

## Volumes

```
backend/      → /app (synchro code)
frontend/     → /app (synchro code, sauf /app/node_modules)
```

---

💡 **Besoin d'aide ?** Consultez : `docker-compose --help`

