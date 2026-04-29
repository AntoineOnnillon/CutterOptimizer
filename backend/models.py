from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum


class OptimizationStrategy(str, Enum):
    """Stratégies d'optimisation disponibles"""
    MIN_CUTS = "min_cuts"  # Minimiser nombre de coupes
    MIN_WASTE = "min_waste"  # Minimiser les chutes
    MIN_TIME = "min_time"  # Minimiser temps opérateur
    BALANCED = "balanced"  # Équilibré (multi-critères)


class WoodGrainDirection(str, Enum):
    """Direction du fil du bois"""
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    ANY = "any"


# ======================== MODELS ========================

class EdgeBandSet(BaseModel):
    """Chants par côté: haut, droite, bas, gauche"""
    top: Optional[str] = Field(None, description="Chant côté haut")
    right: Optional[str] = Field(None, description="Chant côté droit")
    bottom: Optional[str] = Field(None, description="Chant côté bas")
    left: Optional[str] = Field(None, description="Chant côté gauche")


class Panel(BaseModel):
    """Panneau de bois à découper"""
    id: Optional[str] = Field(None, description="ID unique")
    name: str = Field(..., description="Nom du panneau")
    width_mm: float = Field(..., gt=0, description="Largeur en mm")
    height_mm: float = Field(..., gt=0, description="Hauteur en mm")
    thickness_mm: float = Field(..., gt=0, description="Épaisseur en mm")
    quantity: int = Field(1, ge=1, description="Quantité en stock")
    grain_direction: WoodGrainDirection = Field(WoodGrainDirection.ANY, description="Direction du fil")
    edge_bands: EdgeBandSet = Field(default_factory=EdgeBandSet, description="Chants existants sur le panneau")
    price_per_panel: float = Field(0, ge=0, description="Prix par panneau")
    notes: Optional[str] = None


class Cut(BaseModel):
    """Découpe à réaliser"""
    id: Optional[str] = Field(None, description="ID unique")
    name: str = Field(..., description="Nom de la pièce")
    width_mm: float = Field(..., gt=0, description="Largeur finale en mm")
    height_mm: float = Field(..., gt=0, description="Hauteur finale en mm")
    quantity: int = Field(1, ge=1, description="Quantité à découper")
    grain_direction: WoodGrainDirection = Field(WoodGrainDirection.ANY, description="Direction du fil obligatoire")
    required_edge_bands: EdgeBandSet = Field(default_factory=EdgeBandSet, description="Chants obligatoires par tranche")
    tolerance_mm: float = Field(0, ge=0, description="Tolérance en mm")
    notes: Optional[str] = None


class KerfSettings(BaseModel):
    """Configuration du trait de scie"""
    kerf_width_mm: float = Field(3.0, gt=0, description="Épaisseur du trait (mm)")
    first_cut_loss_mm: float = Field(5.0, ge=0, description="Perte première coupe (mm)")
    minimum_cut_mm: float = Field(0.0, ge=0, description="Taille minimum acceptable pour une recoupe ou une chute")
    max_cut_length_enabled: bool = Field(False, description="Activer une limite de longueur de coupe")
    max_cut_length_mm: Optional[float] = Field(None, gt=0, description="Longueur maximale d'une coupe")
    apply_compensation: bool = Field(True, description="Compenser automatiquement")


class OptimizationRequest(BaseModel):
    """Requête d'optimisation"""
    project_name: str = Field(..., description="Nom du projet")
    panels: List[Panel] = Field(..., description="Panneaux disponibles", min_items=1)
    cuts: List[Cut] = Field(..., description="Découpes à réaliser", min_items=1)
    kerf: KerfSettings = Field(default_factory=KerfSettings, description="Paramètres trait de scie")
    strategy: OptimizationStrategy = Field(OptimizationStrategy.BALANCED, description="Stratégie optimisation")
    max_solutions: int = Field(3, ge=1, le=50, description="Nombre max solutions")


class CutPosition(BaseModel):
    """Position d'une découpe sur un panneau"""
    cut_id: str
    cut_name: str
    x_mm: float
    y_mm: float
    width_mm: float
    height_mm: float
    rotated: bool = False
    required_edge_bands: EdgeBandSet = Field(default_factory=EdgeBandSet)


class PanelLayout(BaseModel):
    """Layout d'un panneau (plans de coupe)"""
    panel_index: int
    panel_name: str
    panel_width_mm: float
    panel_height_mm: float
    strip_direction: Optional[str] = Field(None, description="Orientation des bandes guillotine")
    edge_bands: EdgeBandSet = Field(default_factory=EdgeBandSet, description="Chants existants du panneau")
    cuts: List[CutPosition] = Field(default_factory=list)
    offcuts: List[Dict[str, float]] = Field(default_factory=list)
    waste_mm2: float = 0
    usage_percent: float = 0


class CutStep(BaseModel):
    """Étape de coupe séquencée"""
    step_number: int
    panel_index: int
    is_longitudinal: bool
    cut_position_mm: float
    pieces_count: int
    description: str
    parent_step_number: Optional[int] = Field(
        None,
        description="Étape préalable qui crée le morceau utilisé par cette coupe",
    )
    level: int = Field(
        0,
        ge=0,
        description="Niveau d'indentation dans l'arbre des dépendances",
    )


class OptimizationResult(BaseModel):
    """Résultat complet d'optimisation"""
    project_name: str
    strategy_used: OptimizationStrategy
    panels_needed: int
    total_waste_mm2: float
    total_waste_percent: float
    total_cuts_count: int
    estimated_time_minutes: float
    total_cost: float
    
    layouts: List[PanelLayout] = Field(default_factory=list)
    cut_plan: List[CutStep] = Field(default_factory=list)
    cut_sequence: List[CutStep] = Field(default_factory=list)
    
    score: float = 0  # Score global d'optimisation
    timestamp: str = Field(default_factory=lambda: "")


class ProjectSave(BaseModel):
    """Sauvegarde d'un projet"""
    project_name: str
    description: Optional[str] = None
    optimization_request: OptimizationRequest
    optimization_result: Optional[OptimizationResult] = None
    created_at: str
    updated_at: str
    tags: List[str] = Field(default_factory=list)
