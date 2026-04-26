# Architecture Cutter Optimizer

Documentation de l'architecture technique du projet.

## Vue d'ensemble

```
┌─────────────────────────────────────────────────────────┐
│                    Cutter Optimizer                      │
├─────────────────────────────────────────────────────────┤
│                                                           │
│  Frontend (React 18)          Backend (FastAPI)          │
│  ┌──────────────────┐        ┌──────────────────┐       │
│  │ Dashboard        │        │ API REST         │       │
│  │ ProjectEditor    │───────▶│ Routes API       │       │
│  │ ResultsViewer    │        │ Models Pydantic  │       │
│  │ ProjectsList     │◀───────│ Optimizer        │       │
│  │                  │        │ File Storage     │       │
│  │ http://3000      │        │ http://8000      │       │
│  └──────────────────┘        └──────────────────┘       │
│                                                           │
│  ┌─────────────────────────────────────────────────┐   │
│  │  Docker Network: cutter-network                │   │
│  └─────────────────────────────────────────────────┘   │
│                                                           │
└─────────────────────────────────────────────────────────┘
```

## Stack technique

### Frontend
- **Framework** : React 18 + JSX
- **Styling** : Tailwind CSS 3
- **HTTP** : Axios
- **State** : Props + hooks (ready pour Zustand)
- **Icons** : Lucide React
- **Notifications** : React Hot Toast
- **Build** : Create React App

### Backend
- **Framework** : FastAPI 0.109
- **Server** : Uvicorn ASGI
- **Validation** : Pydantic 2.5
- **Algo** : NumPy + SciPy
- **CORS** : Middleware FastAPI
- **Storage** : JSON files (data/projects/)

### Infrastructure
- **Conteneurisation** : Docker
- **Orchestration** : Docker Compose
- **Réseau** : bridge custom (cutter-network)
- **Volumes** : Montages locaux code + data

## Flux de données

### 1. Création projet

```
User input (UI)
  ↓
PanelForm / CutForm (Components)
  ↓
ProjectEditor.state (panels[], cuts[])
  ↓
Optimization request object
  ↓
POST /api/optimize
```

### 2. Optimisation

```
POST /api/optimize
  ↓
FastAPI main.py
  ↓
CutterOptimizer(request)
  ↓
optimizer.optimize()
  ├─ _optimize_min_cuts()     [FFDH]
  ├─ _optimize_min_waste()    [Bin pack 2D]
  ├─ _optimize_min_time()     [Groupement]
  └─ _optimize_balanced()     [Scoring multi-critères]
  ↓
Placements + Scoring
  ↓
OptimizationResult[]
  ↓
Return JSON
```

### 3. Affichage résultats

```
OptimizationResult[] JSON
  ↓
ResultsViewer component
  ├─ PanelVisualizer (SVG)
  ├─ CutsList (Table)
  └─ Metrics (Stats)
  ↓
User views plans de coupe
```

### 4. Sauvegarde projet

```
ProjectSave object
  ↓
POST /api/projects
  ↓
Backend saves JSON
  ↓
data/projects/{id}.json
  ↓
GET /api/projects/{id}
  ↓
Recharge UI
```

## Structure des dossiers détaillée

### Backend

```
backend/
├── main.py                 # FastAPI app, routes principales
├── models.py              # Tous les modèles Pydantic
├── optimizer.py           # Moteur optimisation (CutterOptimizer class)
├── requirements.txt       # Dépendances pip
├── Dockerfile            # Image Docker
├── data/
│   └── projects/         # Stockage JSON projets
└── tests/
    └── test_optimizer.py # Tests unitaires (TODO)
```

**main.py** - Routes API:
- `GET /` : Health check
- `POST /api/optimize` : Optimisation
- `GET/POST/DELETE /api/projects` : Gestion projets
- `GET /api/presets/*` : Présets matériaux

**models.py** - Structures de données:
- Panel, Cut (Input)
- OptimizationRequest, OptimizationResult (Processing)
- ProjectSave (Storage)
- CutPosition, PanelLayout (Results)

**optimizer.py** - Logique métier:
- Classe `CutterOptimizer` :
  - `__init__(request)` : Initialisation
  - `optimize()` : Entrée principale
  - `_optimize_*()` : 4 stratégies
  - Helpers de placement 2D
  - Scoring et construction résultats

### Frontend

```
frontend/
├── src/
│   ├── App.jsx                  # Composant root, routing
│   ├── App.css
│   ├── index.js                 # Entrée React
│   ├── index.css                # Styles Tailwind globaux
│   ├── pages/
│   │   ├── Dashboard.jsx        # Accueil
│   │   ├── ProjectEditor.jsx    # Édition panneaux + cuts
│   │   ├── ResultsViewer.jsx    # Affichage optimisation
│   │   └── ProjectsList.jsx     # Liste projets
│   └── components/
│       ├── Navbar.jsx           # Header
│       ├── Sidebar.jsx          # Navigation latérale
│       ├── PanelForm.jsx        # Form édition panneau
│       ├── CutForm.jsx          # Form édition découpe
│       ├── PanelVisualizer.jsx  # SVG visualisation
│       └── CutsList.jsx         # Tableau découpes
├── public/
│   └── index.html               # Template HTML
├── package.json                 # Dépendances npm
├── tailwind.config.js          # Config Tailwind
├── postcss.config.js           # PostCSS config
└── Dockerfile                  # Image Docker
```

**Flux composants** :

```
App (root state)
├── Navbar
├── Sidebar (navigation)
└── Main content (selon page)
    ├── Dashboard
    │   └── Boutons vers ProjectEditor / ProjectsList
    ├── ProjectEditor
    │   ├── PanelForm (multi)
    │   ├── CutForm (multi)
    │   └── Boutons optimize/save
    ├── ResultsViewer
    │   ├── PanelVisualizer (SVG)
    │   ├── CutsList (Table)
    │   └── Stats
    └── ProjectsList
        └── ProjectItem (multi)
```

**State management** :

Actuellement : Props + useState  
Future : Zustand pour scaling

```javascript
// État dans App.jsx
const [currentPage, setCurrentPage] = useState('dashboard');
const [currentProject, setCurrentProject] = useState(null);
const [optimizationResults, setOptimizationResults] = useState(null);
```

## Flux API

### Request/Response exemple

**Request** :
```json
{
  "project_name": "Cuisine",
  "panels": [{"width_mm": 2800, "height_mm": 2070, ...}],
  "cuts": [{"width_mm": 600, "height_mm": 400, ...}],
  "strategy": "balanced",
  "kerf": {"kerf_width_mm": 3},
  "max_solutions": 3
}
```

**Response** :
```json
[
  {
    "project_name": "Cuisine",
    "panels_needed": 2,
    "total_waste_percent": 23.5,
    "total_cuts_count": 8,
    "layouts": [
      {
        "panel_index": 0,
        "cuts": [
          {
            "cut_id": "c1",
            "x_mm": 0,
            "y_mm": 0,
            "width_mm": 600,
            "height_mm": 400
          }
        ],
        "usage_percent": 87.3
      }
    ],
    "strategy_used": "balanced",
    "score": 75.2
  }
]
```

## Algorithmes d'optimisation détail

### MIN_CUTS (FFDH)
1. Trier découpes par aire décroissante
2. Pour chaque découpe :
   - Chercher layout existant où elle rentre
   - Sinon créer nouveau layout
3. Placer en coin haut-gauche disponible
4. Compter coupes totales

**Complexité** : O(n log n) + O(n²m) où n=découpes, m=layouts

### MIN_WASTE (Bin pack 2D)
1. Pour chaque découpe restante :
   - Évaluer "waste" dans chaque position possible
   - Choisir position minimisant déchets
   - Placer optimalement
2. Maximiser taux d'utilisation panneau

**Complexité** : O(n × m × k) où n=découpes, m=layouts, k=positions testées

### MIN_TIME
- Variante MIN_CUTS avec changements outils en moins
- Regrouper découpes par dimension similaire
- Estimation temps basée coupes (2 min/coupe + setup 10 min)

### BALANCED (Multi-critères)
1. Générer 3 solutions (min_cuts + min_waste + min_time)
2. Scorer chacune :
   - `score = 50% * (100-waste%) + 30% * (100-cuts/max) + 20% * (100-time/max)`
3. Trier par score décroissant
4. Retourner top 3

## Stockage données

### Format JSON projet

```json
{
  "id": "abc123",
  "project_name": "Cuisine",
  "description": "Portes armoires",
  "optimization_request": {
    "project_name": "...",
    "panels": [...],
    "cuts": [...],
    "kerf": {...},
    "strategy": "balanced"
  },
  "optimization_result": {
    "panels_needed": 2,
    "layouts": [...],
    ...
  },
  "created_at": "2026-04-26T10:30:00",
  "updated_at": "2026-04-26T10:35:00",
  "tags": ["urgent", "client-xyz"]
}
```

**Stockage** : `/app/data/projects/{id}.json` dans Docker

## Extensibilité

### Ajouter nouvelle stratégie

1. Ajouter enum dans `models.py` :
   ```python
   class OptimizationStrategy(str, Enum):
       NEW_STRATEGY = "new_strategy"
   ```

2. Implémenter dans `optimizer.py` :
   ```python
   def _optimize_new_strategy(self) -> List[OptimizationResult]:
       # Logique...
       return [result]
   ```

3. Ajouter dans `optimize()` switch :
   ```python
   elif self.strategy == OptimizationStrategy.NEW_STRATEGY:
       results = self._optimize_new_strategy()
   ```

### Ajouter endpoint API

1. Dans `main.py` :
   ```python
   @app.post("/api/new-endpoint")
   async def new_endpoint(data: InputModel):
       return {"result": ...}
   ```

2. Frontend appelle via `axios.post(url, data)`

### Ajouter composant UI

1. Créer dans `/components/` ou `/pages/`
2. Importer dans `App.jsx`
3. Intégrer au routing/state

## Performance

### Optimisations actuelles
- Algorithmes O(n²) manageable (n < 1000 découpes)
- NumPy vectorisé pour calculs
- JSON storage pour persistance simple

### Bottlenecks possibles
- Placement 2D pour très gros problèmes (n > 10k)
- SVG render si 1000+ découpes par panneau
- API sans caching

### Solutions v1.1+
- Async jobs pour optimisation longue
- Cache Redis
- Pagination résultats
- Workers background

## Déploiement

### Local Docker
```bash
docker-compose up
```

### Production (simple)
```bash
# Build images
docker build -t cutter-opt-backend backend/
docker build -t cutter-opt-frontend frontend/

# Push registry
docker push registry/cutter-opt-backend:latest

# Deploy avec orchestrator (k8s, docker swarm, etc.)
```

### Scaling
- Ajouter reverse proxy (nginx)
- Load balancer
- Database au lieu JSON
- Cache distribué

---

**Voir aussi** : [README.md](README.md), [DOCKER-RUN.md](DOCKER-RUN.md)
