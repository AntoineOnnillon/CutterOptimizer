import itertools
from typing import List, Tuple, Optional, Dict
import math
from models import (
    Panel, Cut, OptimizationRequest, OptimizationResult, 
    PanelLayout, CutPosition, OptimizationStrategy, CutStep
)
from datetime import datetime
import numpy as np


class CutterOptimizer:
    """
    Moteur d'optimisation de découpes pour panneaux.
    Implémente plusieurs stratégies d'optimisation.
    """
    
    def __init__(self, request: OptimizationRequest):
        self.request = request
        self.kerf = request.kerf.kerf_width_mm
        self.panels = request.panels
        self.cuts = request.cuts
        self.strategy = request.strategy
        
    def optimize(self) -> List[OptimizationResult]:
        """Lance l'optimisation selon la stratégie choisie"""
        
        if self.strategy == OptimizationStrategy.MIN_CUTS:
            results = self._optimize_min_cuts()
        elif self.strategy == OptimizationStrategy.MIN_WASTE:
            results = self._optimize_min_waste()
        elif self.strategy == OptimizationStrategy.MIN_TIME:
            results = self._optimize_min_time()
        else:  # BALANCED
            results = self._optimize_balanced()
        
        # Limiter au nombre max de solutions
        return results[:self.request.max_solutions]
    
    # =============== STRATÉGIES D'OPTIMISATION ===============
    
    def _optimize_min_cuts(self) -> List[OptimizationResult]:
        """Stratégie: minimiser nombre de coupes"""
        # Utilise une approche FFDH (First Fit Decreasing Height)
        # Trier les découpes par hauteur décroissante
        
        sorted_cuts = sorted(
            [(c, i) for i, c in enumerate(self.cuts)],
            key=lambda x: x[0].height_mm * x[0].width_mm,
            reverse=True
        )
        
        layouts = []
        remaining_panels = [p.quantity for p in self.panels]
        
        for cut_item, orig_idx in sorted_cuts:
            for _ in range(cut_item.quantity):
                placed = False
                # Essayer placer dans layouts existants
                for layout in layouts:
                    if self._try_place_cut(layout, cut_item):
                        placed = True
                        break
                
                # Sinon créer nouveau layout
                if not placed:
                    for panel_idx, panel in enumerate(self.panels):
                        if remaining_panels[panel_idx] > 0:
                            new_layout = PanelLayout(
                                panel_index=panel_idx,
                                panel_name=panel.name,
                                panel_width_mm=panel.width_mm,
                                panel_height_mm=panel.height_mm,
                            )
                            self._try_place_cut(new_layout, cut_item)
                            layouts.append(new_layout)
                            remaining_panels[panel_idx] -= 1
                            placed = True
                            break
        
        result = self._build_result(layouts)
        return [result]
    
    def _optimize_min_waste(self) -> List[OptimizationResult]:
        """Stratégie: minimiser les chutes"""
        # Pack optimal 2D : algorithme glouton avec maximisation de densité
        
        layouts = []
        used_panels = []
        
        # Créer matrice de panneau vide
        for panel in self.panels:
            for _ in range(panel.quantity):
                used_panels.append({
                    'index': len(used_panels),
                    'width': panel.width_mm,
                    'height': panel.height_mm,
                    'layout': PanelLayout(
                        panel_index=len(layouts),
                        panel_name=panel.name,
                        panel_width_mm=panel.width_mm,
                        panel_height_mm=panel.height_mm,
                    )
                })
        
        # Placer chaque découpe dans meilleure position (moins de perte)
        remaining_cuts = [(c, i) for i, c in enumerate(self.cuts)]
        remaining_cuts = [(c.quantity, c, i) for c, i in remaining_cuts]
        
        for qty, cut, _ in remaining_cuts:
            for _ in range(qty):
                best_layout = None
                best_waste = float('inf')
                
                # Chercher meilleure position
                for panel_data in used_panels:
                    layout = panel_data['layout']
                    waste = self._estimate_waste_after_cut(layout, cut)
                    
                    if waste < best_waste and self._can_fit(layout, cut):
                        best_waste = waste
                        best_layout = layout
                
                if best_layout and self._try_place_cut(best_layout, cut):
                    layouts.append(best_layout)
        
        result = self._build_result(layouts)
        return [result]
    
    def _optimize_min_time(self) -> List[OptimizationResult]:
        """Stratégie: minimiser temps opérateur"""
        # Regrouper découpes par dimension pour réduire changements outils
        
        result = self._optimize_min_cuts()[0]  # Fallback version simple
        result.estimated_time_minutes = self._calculate_time(result)
        return [result]
    
    def _optimize_balanced(self) -> List[OptimizationResult]:
        """Stratégie équilibrée multi-critères"""
        # Générer plusieurs solutions et scorer
        
        solutions = []
        
        # Solution 1: Min waste
        sol1 = self._optimize_min_waste()[0]
        sol1.score = self._score_balanced(sol1)
        solutions.append(sol1)
        
        # Solution 2: Min cuts
        sol2 = self._optimize_min_cuts()[0]
        sol2.score = self._score_balanced(sol2)
        solutions.append(sol2)
        
        # Solution 3: Compromise
        sol3 = self._optimize_min_time()[0]
        sol3.score = self._score_balanced(sol3)
        solutions.append(sol3)
        
        # Trier par score
        solutions.sort(key=lambda x: x.score, reverse=True)
        return solutions
    
    # =============== HELPERS PLACEMENT ===============
    
    def _try_place_cut(self, layout: PanelLayout, cut: Cut) -> bool:
        """Essayer placer une découpe dans un layout"""
        if not self._can_fit(layout, cut):
            return False
        
        # Essayer différentes positions
        positions = self._find_possible_positions(layout, cut)
        
        if positions:
            pos = positions[0]  # Prendre première (sera optimisé)
            cut_pos = CutPosition(
                cut_id=cut.id or f"cut_{len(layout.cuts)}",
                cut_name=cut.name,
                x_mm=pos[0],
                y_mm=pos[1],
                width_mm=cut.width_mm,
                height_mm=cut.height_mm,
                rotated=pos[2]
            )
            layout.cuts.append(cut_pos)
            self._update_layout_stats(layout)
            return True
        
        return False
    
    def _can_fit(self, layout: PanelLayout, cut: Cut) -> bool:
        """Vérifier si découpe peut tenir sur panneau"""
        w = cut.width_mm + self.kerf
        h = cut.height_mm + self.kerf
        
        # Essayer orientation normale
        if w <= layout.panel_width_mm and h <= layout.panel_height_mm:
            return True
        
        # Essayer rotation
        if cut.allow_rotation:
            if h <= layout.panel_width_mm and w <= layout.panel_height_mm:
                return True
        
        return False
    
    def _find_possible_positions(self, layout: PanelLayout, cut: Cut) -> List[Tuple[float, float, bool]]:
        """Trouver positions possibles pour une découpe"""
        positions = []
        
        # Positions prédéfinies (coin, haut, gauche)
        test_positions = [
            (0, 0),
            (0, layout.panel_height_mm // 2),
            (layout.panel_width_mm // 2, 0),
        ]
        
        for x, y in test_positions:
            w = cut.width_mm + self.kerf
            h = cut.height_mm + self.kerf
            
            # Orientation normale
            if x + w <= layout.panel_width_mm and y + h <= layout.panel_height_mm:
                if not self._overlaps_existing(layout, x, y, w, h):
                    positions.append((x, y, False))
            
            # Orientation tournée
            if cut.allow_rotation:
                if x + h <= layout.panel_width_mm and y + w <= layout.panel_height_mm:
                    if not self._overlaps_existing(layout, x, y, h, w):
                        positions.append((x, y, True))
        
        return positions
    
    def _overlaps_existing(self, layout: PanelLayout, x: float, y: float, w: float, h: float) -> bool:
        """Vérifier chevauchement avec découpes existantes"""
        for cut_pos in layout.cuts:
            # Ajouter marge pour trait de scie
            margin = self.kerf
            
            if (x < cut_pos.x_mm + cut_pos.width_mm + margin and
                x + w > cut_pos.x_mm - margin and
                y < cut_pos.y_mm + cut_pos.height_mm + margin and
                y + h > cut_pos.y_mm - margin):
                return True
        
        return False
    
    def _estimate_waste_after_cut(self, layout: PanelLayout, cut: Cut) -> float:
        """Estimer chutes après placement"""
        total_area = layout.panel_width_mm * layout.panel_height_mm
        used_area = sum(
            (c.width_mm + self.kerf) * (c.height_mm + self.kerf)
            for c in layout.cuts
        )
        cut_area = (cut.width_mm + self.kerf) * (cut.height_mm + self.kerf)
        
        return total_area - used_area - cut_area
    
    def _update_layout_stats(self, layout: PanelLayout):
        """Mettre à jour stats du layout"""
        total_area = layout.panel_width_mm * layout.panel_height_mm
        used_area = sum(
            (c.width_mm + self.kerf) * (c.height_mm + self.kerf)
            for c in layout.cuts
        )
        layout.usage_percent = (used_area / total_area) * 100 if total_area > 0 else 0
        layout.waste_mm2 = total_area - used_area
    
    # =============== SCORING ===============
    
    def _score_balanced(self, result: OptimizationResult) -> float:
        """Score multi-critères pour solution équilibrée"""
        # Poids: 50% déchets, 30% coupes, 20% temps
        waste_score = (100 - result.total_waste_percent) * 0.5
        cuts_score = (100 - min(result.total_cuts_count * 2, 100)) * 0.3
        time_score = (100 - min(result.estimated_time_minutes / 60 * 100, 100)) * 0.2
        
        return waste_score + cuts_score + time_score
    
    def _calculate_time(self, result: OptimizationResult) -> float:
        """Estimer temps d'opération en minutes"""
        # ~2 min par coupe + setup
        return 10 + (result.total_cuts_count * 2)
    
    # =============== BUILD RESULT ===============
    
    def _build_result(self, layouts: List[PanelLayout]) -> OptimizationResult:
        """Construire résultat final"""
        
        # Compter panneau utilisés
        panels_used = {}
        for layout in layouts:
            if layout.panel_index not in panels_used:
                panels_used[layout.panel_index] = 0
            panels_used[layout.panel_index] += 1
        
        total_panels = sum(panels_used.values())
        total_waste = sum(layout.waste_mm2 for layout in layouts)
        total_area = sum(
            self.panels[layout.panel_index].width_mm * 
            self.panels[layout.panel_index].height_mm
            for layout in layouts
        )
        
        waste_percent = (total_waste / total_area * 100) if total_area > 0 else 0
        
        total_cuts = sum(len(layout.cuts) for layout in layouts)
        estimated_time = self._calculate_time(
            OptimizationResult(
                project_name=self.request.project_name,
                strategy_used=self.strategy,
                panels_needed=total_panels,
                total_waste_mm2=total_waste,
                total_waste_percent=waste_percent,
                total_cuts_count=total_cuts,
                estimated_time_minutes=0,
                total_cost=0,
            )
        )
        
        # Coût
        total_cost = sum(
            self.panels[layout.panel_index].price_per_panel
            for layout in layouts
        )
        
        result = OptimizationResult(
            project_name=self.request.project_name,
            strategy_used=self.strategy,
            panels_needed=total_panels,
            total_waste_mm2=total_waste,
            total_waste_percent=waste_percent,
            total_cuts_count=total_cuts,
            estimated_time_minutes=estimated_time,
            total_cost=total_cost,
            layouts=layouts,
            timestamp=datetime.now().isoformat(),
        )
        
        return result
