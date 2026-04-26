"""
Tests unitaires pour Cutter Optimizer Backend

À lancer avec : pytest tests/

Tests implémentés en v1.0 : basiques
À améliorer en v1.1 : couverture complète
"""

import pytest
from models import (
    Panel, Cut, OptimizationRequest, 
    OptimizationStrategy, WoodGrainDirection
)
from optimizer import CutterOptimizer
from datetime import datetime


class TestModels:
    """Test modèles Pydantic"""
    
    def test_panel_creation(self):
        """Test création panneau"""
        panel = Panel(
            name="MDF 18mm",
            width_mm=2800,
            height_mm=2070,
            thickness_mm=18,
            quantity=1
        )
        assert panel.width_mm == 2800
        assert panel.thickness_mm == 18
    
    def test_panel_invalid_dimensions(self):
        """Test validation dimensions"""
        with pytest.raises(ValueError):
            Panel(
                name="Invalid",
                width_mm=0,  # Invalid: must be > 0
                height_mm=2070,
                thickness_mm=18
            )
    
    def test_cut_creation(self):
        """Test création découpe"""
        cut = Cut(
            name="Plateau",
            width_mm=600,
            height_mm=400,
            quantity=2
        )
        assert cut.width_mm == 600
        assert cut.quantity == 2


class TestOptimizer:
    """Test moteur d'optimisation"""
    
    @pytest.fixture
    def simple_request(self):
        """Setup simple test case"""
        panel = Panel(
            name="Panneau",
            width_mm=2800,
            height_mm=2070,
            thickness_mm=18,
            quantity=1
        )
        cut = Cut(
            name="Découpe",
            width_mm=1000,
            height_mm=800,
            quantity=1
        )
        return OptimizationRequest(
            project_name="Test",
            panels=[panel],
            cuts=[cut],
            strategy=OptimizationStrategy.BALANCED
        )
    
    def test_optimizer_init(self, simple_request):
        """Test initialisation optimiseur"""
        optimizer = CutterOptimizer(simple_request)
        assert optimizer.request.project_name == "Test"
        assert len(optimizer.panels) == 1
    
    def test_min_cuts_strategy(self, simple_request):
        """Test stratégie min_cuts"""
        optimizer = CutterOptimizer(simple_request)
        optimizer.strategy = OptimizationStrategy.MIN_CUTS
        results = optimizer.optimize()
        
        assert len(results) > 0
        result = results[0]
        assert result.panels_needed >= 1
        assert result.total_cuts_count >= 1
    
    def test_min_waste_strategy(self, simple_request):
        """Test stratégie min_waste"""
        optimizer = CutterOptimizer(simple_request)
        optimizer.strategy = OptimizationStrategy.MIN_WASTE
        results = optimizer.optimize()
        
        assert len(results) > 0
        result = results[0]
        assert 0 <= result.total_waste_percent <= 100
    
    def test_balanced_strategy(self, simple_request):
        """Test stratégie balanced (multi-solutions)"""
        simple_request.max_solutions = 3
        optimizer = CutterOptimizer(simple_request)
        optimizer.strategy = OptimizationStrategy.BALANCED
        results = optimizer.optimize()
        
        assert len(results) <= 3
        # Vérifier que solutions sont triées par score
        if len(results) > 1:
            for i in range(len(results) - 1):
                assert results[i].score >= results[i+1].score
    
    def test_placement_fits_panel(self, simple_request):
        """Test que découpe rentre sur panneau"""
        optimizer = CutterOptimizer(simple_request)
        results = optimizer.optimize()
        
        for result in results:
            for layout in result.layouts:
                # Vérifier que chaque découpe rentre
                for cut in layout.cuts:
                    assert cut.x_mm + cut.width_mm <= layout.panel_width_mm
                    assert cut.y_mm + cut.height_mm <= layout.panel_height_mm


class TestPlacementLogic:
    """Test logique de placement 2D"""
    
    @pytest.fixture
    def optimizer(self):
        """Setup optimiseur"""
        panel = Panel(
            name="Test",
            width_mm=1000,
            height_mm=1000,
            thickness_mm=18,
            quantity=1
        )
        cut = Cut(
            name="Carré",
            width_mm=400,
            height_mm=400,
            quantity=1
        )
        req = OptimizationRequest(
            project_name="Placement Test",
            panels=[panel],
            cuts=[cut]
        )
        return CutterOptimizer(req)
    
    def test_can_fit_simple(self, optimizer):
        """Test détection dimension panneau"""
        panel = optimizer.panels[0]
        cut = optimizer.cuts[0]
        
        assert optimizer._can_fit_simple_check(
            panel.width_mm, panel.height_mm,
            cut.width_mm, cut.height_mm
        )
    
    def test_no_overlaps(self, optimizer):
        """Test pas de chevauchement"""
        # TODO: Implémenter logique test
        pass


# ============= FIXTURES AVANCÉES =============

@pytest.fixture
def large_problem():
    """Problème d'optimisation complexe"""
    panels = [
        Panel(
            name=f"Panneau {i}",
            width_mm=2800,
            height_mm=2070,
            thickness_mm=18,
            quantity=3
        )
        for i in range(2)
    ]
    cuts = [
        Cut(
            name=f"Découpe {i}",
            width_mm=600 + (i % 5) * 100,
            height_mm=400 + (i % 3) * 50,
            quantity=2 + (i % 4)
        )
        for i in range(10)
    ]
    return OptimizationRequest(
        project_name="Large",
        panels=panels,
        cuts=cuts,
        max_solutions=3
    )


class TestPerformance:
    """Test perfs"""
    
    def test_large_problem_completes(self, large_problem):
        """Test que problème complexe se résout"""
        optimizer = CutterOptimizer(large_problem)
        results = optimizer.optimize()
        
        assert len(results) > 0
        assert all(r.panels_needed > 0 for r in results)
    
    def test_many_solutions(self, large_problem):
        """Test génération multiples solutions"""
        large_problem.max_solutions = 5
        optimizer = CutterOptimizer(large_problem)
        results = optimizer.optimize()
        
        assert len(results) <= 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
