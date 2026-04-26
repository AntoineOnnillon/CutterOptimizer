# Changelog

Toutes les modifications du projet Cutter Optimizer.

## [1.0.0] - 2026-04-26

### ✨ Features

#### Backend (API FastAPI)
- ✅ Modèles Pydantic complets (Panel, Cut, OptimizationRequest, OptimizationResult)
- ✅ 4 stratégies d'optimisation implémentées :
  - `min_cuts` : Minimiser nombre de coupes
  - `min_waste` : Minimiser chutes (bin packing 2D)
  - `min_time` : Minimiser temps opérateur
  - `balanced` : Approche multi-critères avec scoring
- ✅ Algorithmes de placement 2D (FFDH, glouton)
- ✅ Gestion trait de scie (kerf) configurable
- ✅ Endpoints REST complets :
  - `POST /api/optimize` : Optimisation principale
  - `POST /api/projects` : Sauvegarde projet
  - `GET /api/projects` : Liste projets
  - `GET /api/projects/{id}` : Détail projet
  - `DELETE /api/projects/{id}` : Suppression
  - `GET /api/presets/*` : Présets matériaux

#### Frontend (React)
- ✅ Dashboard accueil avec stats
- ✅ Éditeur visuel complet :
  - Ajout/suppression panneaux
  - Ajout/suppression découpes
  - Configuration avancée (grain, chants, etc.)
- ✅ Visualiseur SVG des panneaux :
  - Affichage graphique découpes
  - Légende couleur
  - Axes avec dimensions
- ✅ Liste détaillée découpes avec positions
- ✅ Gestionnaire projets (CRUD complet)
- ✅ UI responsive (mobile-friendly)
- ✅ Notifications toast (react-hot-toast)

#### Infra & DevOps
- ✅ `docker-compose.yml` orchestration complète
- ✅ Dockerfile backend (Python 3.11 slim)
- ✅ Dockerfile frontend (Node 18 alpine)
- ✅ Hot-reload en développement
- ✅ `.gitignore` complet
- ✅ `.env.example` pour configuration

#### Documentation
- ✅ `README.md` complet avec guide démarrage
- ✅ `DOCKER-RUN.md` guide Docker Compose
- ✅ Commentaires code
- ✅ Swagger/OpenAPI sur API

### 🛠️ Technical Stack

**Backend**
- FastAPI 0.109.0
- Uvicorn ASGI
- Pydantic 2.5.2
- NumPy 1.24.3
- SciPy 1.10.1

**Frontend**
- React 18.2.0
- Tailwind CSS 3.3.0
- Zustand (state management)
- Recharts (charts - optionnel)
- Lucide React (icons)
- Axios (HTTP)

**Infra**
- Docker 20.10+
- Docker Compose 2.0+

### 📋 Modèles de données

```
Panel
├── id, name
├── width_mm, height_mm, thickness_mm
├── quantity, grain_direction
├── price_per_panel, notes

Cut
├── id, name
├── width_mm, height_mm, quantity
├── grain_direction, edge_type
├── allow_rotation, tolerance_mm
├── notes

OptimizationRequest
├── project_name
├── panels[], cuts[]
├── kerf (configuration trait)
├── strategy, max_solutions

OptimizationResult
├── panels_needed, total_waste_*
├── total_cuts_count, estimated_time_minutes
├── layouts[] (PanelLayout avec CutPosition)
├── cut_sequence[]
└── score

ProjectSave
└── Enveloppe complète pour stockage
```

### 🗂️ Structure des dossiers

```
CutterOptimizer/
├── backend/
│   ├── main.py (FastAPI app)
│   ├── models.py (Pydantic models)
│   ├── optimizer.py (Moteur optimisation)
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── data/ (stockage projets JSON)
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── pages/ (Dashboard, ProjectEditor, ResultsViewer, ProjectsList)
│   │   ├── components/ (Navbar, Sidebar, PanelForm, CutForm, PanelVisualizer, CutsList)
│   │   ├── index.js
│   │   └── index.css
│   ├── public/index.html
│   ├── package.json
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   └── Dockerfile
│
├── docker-compose.yml
├── README.md
├── DOCKER-RUN.md
├── .gitignore
└── .env.example
```

### 🎯 Utilisation

```bash
# Démarrer
docker-compose up -d

# Accès
- Frontend: http://localhost:3000
- API: http://localhost:8000
- Docs: http://localhost:8000/docs

# Workflow
1. Tableau de bord
2. Créer nouveau projet
3. Configurer panneaux + découpes
4. Choisir stratégie optimisation
5. Optimiser
6. Visualiser résultats
7. Sauvegarder projet
```

### ⚠️ Limitations actuelles

- [ ] Export PDF non implémenté (placeholder)
- [ ] Export DXF pour CNC non implémenté
- [ ] Pas de calcul coûts détaillé
- [ ] Pas de gestion défauts panneaux
- [ ] Pas d'authentification multi-utilisateur
- [ ] Pas de jobs asynchrones longs
- [ ] Pas de webhook/API externe

### 🔮 Roadmap v1.1+

- [ ] Export PDF couleur plan de coupe
- [ ] Calcul coûts/amortissements
- [ ] Mode atelier "pas à pas"
- [ ] Intégration ERP simple
- [ ] Historique versions
- [ ] Compression/optimisation algo
- [ ] Tests unitaires complète
- [ ] E2E tests (Cypress)
- [ ] Monitoring/logging avancé
- [ ] API webhooks

### 🐛 Known Issues

Aucune issue critique actuellement.

### 📝 Notes développeur

- Algorithme optimisation est modulaire (facile ajouter stratégie)
- Frontend state management ready pour Zustand si scaling
- API REST REST-compliant, prêt intégration ERP
- Docker dev setup fonctionne hors-boîte
- Pas de base de données (JSON files pour v1)

---

Voir [README.md](README.md) pour plus de détails.
