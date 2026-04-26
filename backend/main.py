from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import json
import os
from pathlib import Path
from models import OptimizationRequest, OptimizationResult, ProjectSave, Panel, Cut
from optimizer import CutterOptimizer
from datetime import datetime
import uuid

# ==================== INIT APP ====================

app = FastAPI(
    title="Cutter Optimizer API",
    description="Optimisation de découpes pour panneaux de bois",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dossier stockage
STORAGE_DIR = Path("/app/data/projects")
STORAGE_DIR.mkdir(parents=True, exist_ok=True)


def _model_to_dict(model):
    """Compat Pydantic v1/v2."""
    if hasattr(model, "model_dump"):
        return model.model_dump(mode="json")
    return model.dict()


def _project_to_json(project: ProjectSave, project_id: str, created_at: str | None = None):
    return {
        "id": project_id,
        "project_name": project.project_name,
        "description": project.description,
        "optimization_request": _model_to_dict(project.optimization_request),
        "optimization_result": (
            _model_to_dict(project.optimization_result)
            if project.optimization_result
            else None
        ),
        "created_at": created_at or project.created_at,
        "updated_at": datetime.now().isoformat(),
        "tags": project.tags,
    }


def _write_project(project_data: dict):
    file_path = STORAGE_DIR / f"{project_data['id']}.json"
    with open(file_path, "w") as f:
        json.dump(project_data, f, indent=2, ensure_ascii=False)
    return file_path

# ==================== ROUTES ====================

@app.get("/")
async def root():
    """Health check"""
    return {
        "status": "ok",
        "service": "Cutter Optimizer",
        "version": "1.0.0"
    }

@app.get("/health")
async def health():
    """Health endpoint"""
    return {"status": "healthy"}


# ==================== OPTIMISATION ====================

@app.post("/api/optimize", response_model=list[OptimizationResult])
async def optimize(request: OptimizationRequest):
    """
    Lancer optimisation de découpes
    
    Stratégies disponibles:
    - min_cuts: Minimiser nombre de coupes
    - min_waste: Minimiser les chutes
    - min_time: Minimiser temps opérateur
    - balanced: Approche équilibrée
    """
    try:
        optimizer = CutterOptimizer(request)
        results = optimizer.optimize()
        return results
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/optimize/quick")
async def optimize_quick(request: OptimizationRequest):
    """Optimisation rapide (solution unique)"""
    try:
        optimizer = CutterOptimizer(request)
        results = optimizer.optimize()
        return results[0] if results else None
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== PROJETS ====================

@app.get("/api/projects")
async def list_projects():
    """Lister tous les projets sauvegardés"""
    try:
        if not STORAGE_DIR.exists():
            return []
        
        projects = []
        for file in STORAGE_DIR.glob("*.json"):
            with open(file) as f:
                data = json.load(f)
                projects.append({
                    "id": data.get("id"),
                    "project_name": data.get("project_name"),
                    "description": data.get("description"),
                    "created_at": data.get("created_at"),
                    "updated_at": data.get("updated_at"),
                    "tags": data.get("tags", []),
                })
        
        return sorted(projects, key=lambda x: x["updated_at"], reverse=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/projects/{project_id}")
async def get_project(project_id: str):
    """Récupérer un projet complet"""
    try:
        file_path = STORAGE_DIR / f"{project_id}.json"
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="Projet non trouvé")
        
        with open(file_path) as f:
            return json.load(f)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Projet non trouvé")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/projects")
async def save_project(project: ProjectSave):
    """Sauvegarder un projet"""
    try:
        project_id = str(uuid.uuid4())[:8]
        project_data = _project_to_json(project, project_id)
        file_path = _write_project(project_data)
        
        return {
            "id": project_id,
            "message": "Projet sauvegardé",
            "path": str(file_path)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/projects/{project_id}")
async def update_project(project_id: str, project: ProjectSave):
    """Mettre à jour un projet existant"""
    try:
        file_path = STORAGE_DIR / f"{project_id}.json"
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="Projet non trouvé")

        with open(file_path) as f:
            existing = json.load(f)

        project_data = _project_to_json(
            project,
            project_id,
            created_at=existing.get("created_at") or project.created_at,
        )
        file_path = _write_project(project_data)

        return {
            "id": project_id,
            "message": "Projet mis à jour",
            "path": str(file_path)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/projects/{project_id}")
async def delete_project(project_id: str):
    """Supprimer un projet"""
    try:
        file_path = STORAGE_DIR / f"{project_id}.json"
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="Projet non trouvé")
        
        file_path.unlink()
        return {"message": "Projet supprimé"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== PRESETS ====================

@app.get("/api/presets/panels")
async def get_panel_presets():
    """Récupérer présets de panneaux courants"""
    return {
        "presets": [
            {
                "name": "MDF 18mm",
                "width_mm": 2800,
                "height_mm": 2070,
                "thickness_mm": 18,
                "price_per_panel": 45.00,
                "notes": "MDF standard"
            },
            {
                "name": "Mélaminé blanc 19mm",
                "width_mm": 2800,
                "height_mm": 2070,
                "thickness_mm": 19,
                "price_per_panel": 55.00,
                "notes": "Finition mélaminé"
            },
            {
                "name": "Contreplaqué bouleau 15mm",
                "width_mm": 2500,
                "height_mm": 1250,
                "thickness_mm": 15,
                "price_per_panel": 65.00,
                "notes": "CP bouleau qualité"
            },
        ]
    }


@app.get("/api/presets/cuts")
async def get_cut_presets():
    """Récupérer présets de découpes courants"""
    return {
        "presets": [
            {
                "name": "Plateau de table",
                "width_mm": 800,
                "height_mm": 400,
                "quantity": 1,
                "notes": "Surface lisse"
            },
            {
                "name": "Pied de meuble",
                "width_mm": 400,
                "height_mm": 50,
                "quantity": 4,
                "notes": "Petite section"
            },
            {
                "name": "Traverses",
                "width_mm": 600,
                "height_mm": 40,
                "quantity": 2,
                "notes": "Renforcement"
            },
        ]
    }


# ==================== EXPORT ====================

@app.get("/api/export/pdf/{project_id}")
async def export_pdf(project_id: str):
    """Exporter résultat en PDF"""
    # Placeholder pour export PDF
    return {
        "message": "Export PDF non implémenté",
        "project_id": project_id
    }


@app.get("/api/export/csv/{project_id}")
async def export_csv(project_id: str):
    """Exporter liste de débit en CSV"""
    # Placeholder pour export CSV
    return {
        "message": "Export CSV non implémenté",
        "project_id": project_id
    }


# ==================== ERROR HANDLERS ====================

@app.exception_handler(ValueError)
async def value_error_handler(request, exc):
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc)},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
