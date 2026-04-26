# Cutter Optimizer 🪚

Optimiseur de découpes pour panneaux de bois - Interface web complète avec visualisation graphique et multiples stratégies d'optimisation.

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-active-brightgreen)

## 📋 Fonctionnalités

### ✨ Optimisation intelligente
- **4 stratégies** : Minimiser coupes, minimiser chutes, minimiser temps, équilibrée
- **Algorithmes avancés** : FFDH, bin packing 2D, scoring multi-critères
- **Trait de scie configurable** : Compensation automatique de l'épaisseur

### 🎨 Interface web complète
- Dashboard intuitif avec synthèse des projets
- Éditeur visuel de panneaux et découpes
- **Visualisation graphique SVG** du plan de coupe
- Liste détaillée des découpes avec positions
- Gestion des projets (sauvegarde, chargement, suppression)

### 🔧 Configuration avancée
- **Panneaux** : Dimensions, épaisseur, fil du bois, prix
- **Découpes** : Dimensions, quantités, rotation, chants, tolérance
- **Kerf** : Épaisseur trait, perte première coupe, compensation

### 💾 Stockage et export
- Sauvegarde complète des projets en JSON
- Export PDF (en développement)
- Export CSV liste de débit
- Historique et versioning

---

## 🚀 Démarrage rapide

### Prérequis
- **Docker** 20.10+
- **Docker Compose** 2.0+

### Installation et lancement

```bash
# Clone le repo
git clone <repo-url>
cd CutterOptimizer

# Démarrer avec Docker Compose
docker-compose up -d

# L'application est accessible à :
# Frontend : http://localhost:3000
# API : http://localhost:8000
# API Docs : http://localhost:8000/docs
```

### Arrêt
```bash
docker-compose down
```

---

## 📁 Structure du projet

```
CutterOptimizer/
├── backend/                 # API FastAPI (Python)
│   ├── main.py             # Point d'entrée app
│   ├── models.py           # Modèles Pydantic
│   ├── optimizer.py        # Moteur d'optimisation
│   ├── requirements.txt     # Dépendances Python
│   └── Dockerfile          # Image Docker
├── frontend/               # Interface React
│   ├── src/
│   │   ├── App.jsx         # Composant principal
│   │   ├── pages/          # Pages (Dashboard, Editor, Results)
│   │   ├── components/     # Composants réutilisables
│   │   └── index.css       # Styles Tailwind
│   ├── package.json        # Dépendances Node
│   └── Dockerfile          # Image Docker
├── docker-compose.yml      # Orchestration
└── docs/                   # Documentation
```

---

## 🔌 API REST

### Endpoints principaux

#### POST `/api/optimize`
Lance optimisation avec stratégie choisie.

**Request:**
```json
{
  "project_name": "Projet 1",
  "panels": [
    {
      "name": "MDF 18mm",
      "width_mm": 2800,
      "height_mm": 2070,
      "thickness_mm": 18,
      "quantity": 2
    }
  ],
  "cuts": [
    {
      "name": "Plateau",
      "width_mm": 800,
      "height_mm": 400,
      "quantity": 4
    }
  ],
  "strategy": "balanced",
  "kerf": {"kerf_width_mm": 3}
}
```

**Response:**
```json
[
  {
    "project_name": "Projet 1",
    "panels_needed": 2,
    "total_waste_percent": 23.5,
    "total_cuts_count": 8,
    "layouts": [...],
    "strategy_used": "balanced"
  }
]
```

#### GET `/api/projects`
Liste tous les projets sauvegardés.

#### POST `/api/projects`
Sauvegarde un projet complet.

#### GET `/api/projects/{project_id}`
Récupère un projet existant.

#### DELETE `/api/projects/{project_id}`
Supprime un projet.

Voir **Swagger UI** : http://localhost:8000/docs

---

## 🛠️ Développement

### Backend (FastAPI)

```bash
cd backend

# Installer dépendances
pip install -r requirements.txt

# Démarrer serveur
uvicorn main:app --reload

# Tests
pytest tests/
```

### Frontend (React)

```bash
cd frontend

# Installer dépendances
npm install

# Développement
npm start

# Build production
npm run build

# Tests
npm test
```

---

## 📊 Algorithmes d'optimisation

### Stratégie 1: Minimiser coupes (MIN_CUTS)
- FFDH (First Fit Decreasing Height)
- Trie découpes par aire décroissante
- Réduit nombre de coupes requises

### Stratégie 2: Minimiser chutes (MIN_WASTE)
- Bin packing 2D glouton
- Maximise densité d'utilisation panneau
- Position optimale pour chaque découpe

### Stratégie 3: Minimiser temps (MIN_TIME)
- Regroupement par dimension
- Réduit changements outils
- Estimation temps basée coupes

### Stratégie 4: Équilibrée (BALANCED)
- Scoring multi-critères
- Pondération : 50% déchets, 30% coupes, 20% temps
- Génère 3 solutions, trie par score

---

## 🎯 Cas d'usage

### 1. Menuiserie/Ébénisterie
- Optimiser débit de portes, tiroirs
- Gérer fil du bois et chants
- Réduire chutes en contreplaqué coûteux

### 2. Production MDF/Panneau
- Minimiser coupes pour cadence
- Gérer stocks hétérogènes
- Export plans pour CNC/scie à ruban

### 3. Agencement sur mesure
- Configurer tolérance précision
- Gérer panneaux avec défauts
- Estimer coûts matière/chutes

---

## 🔮 Roadmap

- [ ] Export PDF avec plan de coupe couleur
- [ ] Export DXF pour CNC
- [ ] Calcul coûts et amortissements
- [ ] Gestion des défauts panneaux
- [ ] Mode atelier "pas à pas" tablette
- [ ] Intégration ERP/devis
- [ ] Multi-utilisateurs + authentification
- [ ] API webhooks pour jobs asynchrones
- [ ] Historique versions projets

---

## 🤝 Contribution

Les contributions sont bienvenues ! Pour contribuer :

1. Fork le repository
2. Créez une branche (`git checkout -b feature/AmazingFeature`)
3. Commit vos changes (`git commit -m 'Add AmazingFeature'`)
4. Push la branche (`git push origin feature/AmazingFeature`)
5. Ouvrez une Pull Request

---

## 📝 Licence

Ce projet est licensié sous MIT - voir [LICENSE](LICENSE) pour détails.

---

## 💬 Support

- 📧 Issues : https://github.com/username/CutterOptimizer/issues
- 🐛 Bugs : report via GitHub Issues
- 💡 Idées : Discussions

---

## 🏆 Crédits

Développé avec ❤️ pour l'industrie du bois.

**Tech stack** :
- **Backend** : FastAPI, Python, NumPy
- **Frontend** : React 18, Tailwind CSS, Recharts
- **Infra** : Docker, Docker Compose

---

**Version**: 1.0.0  
**Dernière mise à jour**: 26 avril 2026  
**Status**: ✅ Production Ready
