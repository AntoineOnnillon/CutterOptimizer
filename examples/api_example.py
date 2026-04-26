#!/usr/bin/env python3
"""
Exemple d'utilisation de l'API Cutter Optimizer

Exécution :
1. Démarrer l'app : docker-compose up
2. Lancer le script : python examples/api_example.py
"""

import requests
import json
from datetime import datetime

# Configuration
API_URL = "http://localhost:8000"
HEADERS = {"Content-Type": "application/json"}

print("=" * 60)
print("CUTTER OPTIMIZER - API EXAMPLE")
print("=" * 60)

# ============= 1. Vérifier API =============
print("\n1️⃣  Vérification API...")
try:
    response = requests.get(f"{API_URL}/health")
    print(f"✅ API santé: {response.json()}")
except Exception as e:
    print(f"❌ Erreur: {e}")
    exit(1)

# ============= 2. Créer requête optimisation =============
print("\n2️⃣  Création requête optimisation...")

optimization_request = {
    "project_name": "Cuisine 2026",
    "panels": [
        {
            "name": "MDF 18mm",
            "width_mm": 2800,
            "height_mm": 2070,
            "thickness_mm": 18,
            "quantity": 2,
            "grain_direction": "any",
            "price_per_panel": 45.00,
            "notes": "Qualité standard"
        }
    ],
    "cuts": [
        {
            "name": "Porte armoire",
            "width_mm": 600,
            "height_mm": 800,
            "quantity": 2,
            "grain_direction": "vertical",
            "edge_type": "single",
            "allow_rotation": True,
            "tolerance_mm": 0.5,
            "notes": "Chant ABS 1mm"
        },
        {
            "name": "Traverse",
            "width_mm": 600,
            "height_mm": 50,
            "quantity": 4,
            "grain_direction": "any",
            "edge_type": "none",
            "allow_rotation": True,
            "tolerance_mm": 0,
            "notes": "Aucun chant"
        },
        {
            "name": "Fond panneau",
            "width_mm": 600,
            "height_mm": 800,
            "quantity": 1,
            "grain_direction": "any",
            "edge_type": "none",
            "allow_rotation": False,
            "tolerance_mm": 1,
            "notes": "Peut être tourne"
        }
    ],
    "kerf": {
        "kerf_width_mm": 3.0,
        "first_cut_loss_mm": 5.0,
        "apply_compensation": True
    },
    "strategy": "balanced",
    "max_solutions": 3
}

print(f"Projet: {optimization_request['project_name']}")
print(f"Panneaux: {len(optimization_request['panels'])}")
print(f"Découpes: {len(optimization_request['cuts'])}")
print(f"Stratégie: {optimization_request['strategy']}")

# ============= 3. Lancer optimisation =============
print("\n3️⃣  Lancement optimisation...")

try:
    response = requests.post(
        f"{API_URL}/api/optimize",
        json=optimization_request,
        headers=HEADERS
    )
    response.raise_for_status()
    results = response.json()
    print(f"✅ Optimisation réussie! {len(results)} solution(s)")
except Exception as e:
    print(f"❌ Erreur optimisation: {e}")
    exit(1)

# ============= 4. Afficher résultats =============
print("\n4️⃣  Résultats d'optimisation...\n")

for i, result in enumerate(results, 1):
    print(f"--- Solution {i} ---")
    print(f"Stratégie: {result['strategy_used']}")
    print(f"Panneaux nécessaires: {result['panels_needed']}")
    print(f"Chutes: {result['total_waste_percent']:.1f}%")
    print(f"Coupes: {result['total_cuts_count']}")
    print(f"Temps estimé: {result['estimated_time_minutes']:.0f} min")
    print(f"Coût: {result['total_cost']:.2f} €")
    
    if 'score' in result and result['score'] > 0:
        print(f"Score: {result['score']:.1f}/100")
    
    print(f"Panneaux utilisés: {len(result['layouts'])}")
    print()

# ============= 5. Sauvegarder projet =============
print("5️⃣  Sauvegarde du projet...")

project_save = {
    "project_name": optimization_request['project_name'],
    "description": "Exemple d'optimisation avec API",
    "optimization_request": optimization_request,
    "optimization_result": results[0],  # Meilleure solution
    "created_at": datetime.now().isoformat(),
    "updated_at": datetime.now().isoformat(),
    "tags": ["exemple", "cuisine", "api"]
}

try:
    response = requests.post(
        f"{API_URL}/api/projects",
        json=project_save,
        headers=HEADERS
    )
    response.raise_for_status()
    save_result = response.json()
    project_id = save_result.get('id')
    print(f"✅ Projet sauvegardé: {project_id}")
except Exception as e:
    print(f"❌ Erreur sauvegarde: {e}")

# ============= 6. Lister projets =============
print("\n6️⃣  Liste des projets sauvegardés...\n")

try:
    response = requests.get(f"{API_URL}/api/projects")
    response.raise_for_status()
    projects = response.json()
    
    if projects:
        for project in projects[:3]:  # Afficher top 3
            print(f"• {project['project_name']}")
            print(f"  ID: {project['id']}")
            print(f"  Modifié: {project['updated_at'][:10]}")
            print()
    else:
        print("Aucun projet trouvé")
except Exception as e:
    print(f"❌ Erreur liste: {e}")

# ============= 7. Résumé =============
print("\n" + "=" * 60)
print("✅ EXEMPLE TERMINÉ")
print("=" * 60)
print("\nProchaines étapes:")
print("1. Ouvrir http://localhost:3000 pour UI web")
print("2. Consulter http://localhost:8000/docs pour API complet")
print("3. Lire README.md pour plus de détails")
print()
