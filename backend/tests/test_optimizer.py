"""
Tests unitaires pour Cutter Optimizer Backend

À lancer avec : pytest tests/

Tests implémentés en v1.0 : basiques
À améliorer en v1.1 : couverture complète
"""

import pytest
from models import (
    Panel, Cut, OptimizationRequest,
    OptimizationStrategy, WoodGrainDirection, KerfSettings,
    PanelLayout, CutPosition, EdgeBandSet
)
from optimizer import CutterOptimizer, CutInstance, GuillotineRect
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

    def test_grain_direction_forces_rotation_when_needed(self):
        """Le fil obligatoire d'une piece doit suivre le fil du panneau."""
        request = OptimizationRequest(
            project_name="Fil du bois",
            panels=[
                Panel(
                    name="Panneau fil horizontal",
                    width_mm=1000,
                    height_mm=700,
                    thickness_mm=18,
                    quantity=1,
                    grain_direction=WoodGrainDirection.HORIZONTAL,
                )
            ],
            cuts=[
                Cut(
                    name="Piece fil vertical",
                    width_mm=700,
                    height_mm=300,
                    quantity=1,
                    grain_direction=WoodGrainDirection.VERTICAL,
                )
            ],
            strategy=OptimizationStrategy.MIN_CUTS,
            max_solutions=1,
        )

        result = CutterOptimizer(request).optimize()[0]
        placed = result.layouts[0].cuts[0]

        assert placed.rotated is True
        assert placed.width_mm == 300
        assert placed.height_mm == 700

    def test_edge_band_requires_matching_panel_edge(self):
        """Un chant requis doit tomber sur un bord panneau portant le même chant."""
        request = OptimizationRequest(
            project_name="Chants",
            panels=[
                Panel(
                    name="Panneau",
                    width_mm=1000,
                    height_mm=700,
                    thickness_mm=18,
                    quantity=1,
                    edge_bands=EdgeBandSet(top="ABS blanc"),
                )
            ],
            cuts=[
                Cut(
                    name="Piece",
                    width_mm=300,
                    height_mm=300,
                    quantity=1,
                    required_edge_bands=EdgeBandSet(top="ABS blanc"),
                )
            ],
            strategy=OptimizationStrategy.MIN_CUTS,
            max_solutions=1,
        )

        result = CutterOptimizer(request).optimize()[0]
        placed = result.layouts[0].cuts[0]

        assert placed.y_mm == 0
        assert placed.required_edge_bands.top == "ABS blanc"

    def test_edge_band_can_use_bottom_panel_edge(self):
        """Un chant requis en bas doit pouvoir s'ancrer sur le bas du panneau."""
        request = OptimizationRequest(
            project_name="Chant bas",
            panels=[
                Panel(
                    name="Panneau",
                    width_mm=1000,
                    height_mm=700,
                    thickness_mm=18,
                    quantity=1,
                    edge_bands=EdgeBandSet(bottom="ABS blanc"),
                )
            ],
            cuts=[
                Cut(
                    name="Piece",
                    width_mm=300,
                    height_mm=200,
                    quantity=1,
                    required_edge_bands=EdgeBandSet(bottom="ABS blanc"),
                )
            ],
            strategy=OptimizationStrategy.MIN_CUTS,
            max_solutions=1,
        )

        result = CutterOptimizer(request).optimize()[0]
        placed = result.layouts[0].cuts[0]

        assert placed.y_mm + placed.height_mm == request.panels[0].height_mm

    def test_edge_band_can_use_opposite_edge_with_180_turn(self):
        """Une piece peut utiliser le bord oppose si une rotation 180 degres suffit."""
        request = OptimizationRequest(
            project_name="Chants haut bas",
            panels=[
                Panel(
                    name="Panneau",
                    width_mm=1000,
                    height_mm=600,
                    thickness_mm=18,
                    quantity=1,
                    edge_bands=EdgeBandSet(top="ABS blanc", bottom="ABS blanc"),
                )
            ],
            cuts=[
                Cut(
                    name="Piece",
                    width_mm=600,
                    height_mm=250,
                    quantity=2,
                    required_edge_bands=EdgeBandSet(top="ABS blanc"),
                )
            ],
            strategy=OptimizationStrategy.MIN_CUTS,
            max_solutions=1,
        )

        result = CutterOptimizer(request).optimize()[0]
        cuts = result.layouts[0].cuts

        assert any(cut.y_mm == 0 for cut in cuts)
        assert any(cut.y_mm + cut.height_mm == request.panels[0].height_mm for cut in cuts)

    def test_edge_band_rejects_missing_matching_panel_edge(self):
        """Une solution est invalide si le chant requis n'existe pas au bon bord."""
        request = OptimizationRequest(
            project_name="Chants invalides",
            panels=[
                Panel(
                    name="Panneau",
                    width_mm=1000,
                    height_mm=700,
                    thickness_mm=18,
                    quantity=1,
                    edge_bands=EdgeBandSet(top="ABS blanc"),
                )
            ],
            cuts=[
                Cut(
                    name="Piece",
                    width_mm=300,
                    height_mm=300,
                    quantity=1,
                    required_edge_bands=EdgeBandSet(top="ABS noir"),
                )
            ],
            strategy=OptimizationStrategy.MIN_CUTS,
            max_solutions=1,
        )

        with pytest.raises(ValueError):
            CutterOptimizer(request).optimize()

    def test_guillotine_keeps_largest_offcut_variant(self):
        """Regression: mêmes pièces visibles, mais meilleure séquence de chutes."""
        request = OptimizationRequest(
            project_name="Bibliotheque",
            panels=[
                Panel(
                    name="Panneau",
                    width_mm=2500,
                    height_mm=1220,
                    thickness_mm=18,
                    quantity=1,
                )
            ],
            cuts=[
                Cut(name="Avant", width_mm=810, height_mm=550, quantity=1),
                Cut(name="Arriere", width_mm=810, height_mm=540, quantity=1),
                Cut(name="Bas/Haut", width_mm=550, height_mm=550, quantity=2),
                Cut(name="D/G", width_mm=545, height_mm=810, quantity=2),
            ],
            kerf=KerfSettings(kerf_width_mm=3, minimum_cut_mm=20),
            strategy=OptimizationStrategy.MIN_CUTS,
            max_solutions=1,
        )

        result = CutterOptimizer(request).optimize()[0]
        layout = result.layouts[0]
        largest_offcut = max(layout.offcuts, key=lambda item: item["area_mm2"])
        side_panels = [
            cut for cut in layout.cuts
            if cut.cut_name == "D/G" and not cut.rotated
        ]

        assert result.panels_needed == 1
        assert result.total_cuts_count == 9
        assert layout.strip_direction == "guillotine"
        assert round(largest_offcut["width_mm"]) == 1134
        assert round(largest_offcut["height_mm"]) == 407
        assert len(side_panels) == 2

    def test_equivalent_solutions_are_filtered(self):
        """Les variantes avec les mêmes métriques utiles ne polluent pas la liste."""
        request = OptimizationRequest(
            project_name="Bibliotheque",
            panels=[
                Panel(
                    name="Panneau",
                    width_mm=2500,
                    height_mm=1220,
                    thickness_mm=18,
                    quantity=1,
                )
            ],
            cuts=[
                Cut(name="Avant", width_mm=810, height_mm=550, quantity=1),
                Cut(name="Arriere", width_mm=810, height_mm=540, quantity=1),
                Cut(name="Bas/Haut", width_mm=550, height_mm=550, quantity=2),
                Cut(name="D/G", width_mm=545, height_mm=810, quantity=2),
            ],
            kerf=KerfSettings(kerf_width_mm=3, minimum_cut_mm=20),
            strategy=OptimizationStrategy.MIN_CUTS,
            max_solutions=20,
        )

        optimizer = CutterOptimizer(request)
        results = optimizer.optimize()
        keys = [
            optimizer._solution_equivalence_signature(result)
            for result in results
        ]

        assert len(results) < request.max_solutions
        assert len(keys) == len(set(keys))
        assert sum(1 for result in results if result.total_cuts_count == 9) >= 2

    def test_cut_sequence_counts_trim_cuts(self, simple_request):
        """Une piece plus petite que sa bande doit avoir une recoupe."""
        optimizer = CutterOptimizer(simple_request)
        layout = PanelLayout(
            panel_index=0,
            panel_name="Panneau",
            panel_width_mm=1000,
            panel_height_mm=600,
            strip_direction="horizontal",
            cuts=[
                CutPosition(
                    cut_id="a",
                    cut_name="A",
                    x_mm=0,
                    y_mm=0,
                    width_mm=400,
                    height_mm=490,
                ),
                CutPosition(
                    cut_id="b",
                    cut_name="B",
                    x_mm=403,
                    y_mm=0,
                    width_mm=400,
                    height_mm=500,
                ),
            ],
        )

        result = optimizer._build_result([layout])
        descriptions = [step.description for step in result.cut_sequence]

        assert result.total_cuts_count == 4
        assert any("Recoupe de A" in description for description in descriptions)
        assert result.layouts[0].offcuts
        assert any(
            round(offcut["width_mm"]) == 1000 and round(offcut["height_mm"]) == 97
            for offcut in result.layouts[0].offcuts
        )

    def test_strip_sequence_tracks_cut_dependencies(self, simple_request):
        """Les coupes en bandes exposent leur parent pour l'affichage en arbre."""
        optimizer = CutterOptimizer(simple_request)
        layout = PanelLayout(
            panel_index=0,
            panel_name="Panneau",
            panel_width_mm=1000,
            panel_height_mm=600,
            strip_direction="horizontal",
            cuts=[
                CutPosition(
                    cut_id="a",
                    cut_name="A",
                    x_mm=0,
                    y_mm=0,
                    width_mm=400,
                    height_mm=490,
                ),
                CutPosition(
                    cut_id="b",
                    cut_name="B",
                    x_mm=403,
                    y_mm=0,
                    width_mm=400,
                    height_mm=500,
                ),
            ],
        )

        result = optimizer._build_result([layout])
        sequence = result.cut_sequence

        assert sequence[0].parent_step_number is None
        assert sequence[0].level == 0
        assert sequence[1].parent_step_number == sequence[0].step_number
        assert sequence[1].level == sequence[0].level + 1
        assert sequence[2].parent_step_number == sequence[1].step_number
        assert sequence[2].level == sequence[1].level + 1

    def test_guillotine_sequence_tracks_cut_dependencies(self, simple_request):
        """Les etapes guillotine conservent la dependance du morceau courant."""
        optimizer = CutterOptimizer(simple_request)
        instance = CutInstance(
            cut=simple_request.cuts[0],
            index=0,
            cut_id="cut_1",
        )
        choice = (
            "new_panel",
            None,
            0,
            None,
            0,
            0,
            instance.cut.width_mm,
            instance.cut.height_mm,
            False,
            "vertical_first",
            (0, 0, 0, 0),
        )

        _, free_rects, _, sequence, plan = optimizer._apply_guillotine_choice(
            [],
            [],
            optimizer._expand_panel_stock(),
            [],
            [],
            instance,
            choice,
        )

        assert sequence[0].parent_step_number is None
        assert sequence[0].level == 0
        assert sequence[1].parent_step_number == sequence[0].step_number
        assert sequence[1].level == sequence[0].level + 1
        assert plan[1].parent_step_number == plan[0].step_number
        assert {rect.parent_step_number for rect in free_rects} == {
            sequence[0].step_number,
            sequence[1].step_number,
        }

    def test_guillotine_sequence_uses_piece_relative_positions(self, simple_request):
        """La sequence operateur doit mesurer depuis le morceau courant."""
        optimizer = CutterOptimizer(simple_request)
        rect = GuillotineRect(
            layout_index=0,
            x=748,
            y=0,
            width=1752,
            height=1250,
        )

        sequence = optimizer._guillotine_cut_steps_for_choice(
            rect,
            width=745,
            height=1250,
            split_mode="vertical_first",
            panel_number=1,
            relative_to_piece=True,
        )
        plan = optimizer._guillotine_cut_steps_for_choice(
            rect,
            width=745,
            height=1250,
            split_mode="vertical_first",
            panel_number=1,
            relative_to_piece=False,
        )

        assert sequence[0].cut_position_mm == 745
        assert "a 745 mm" in sequence[0].description
        assert "1493" not in sequence[0].description
        assert plan[0].cut_position_mm == 1493

    def test_max_cut_length_can_be_enabled_or_disabled(self):
        """La limite de longueur ne s'applique que quand elle est active."""
        request_data = {
            "project_name": "Longueur max",
            "panels": [
                Panel(
                    name="Panneau",
                    width_mm=1000,
                    height_mm=500,
                    thickness_mm=18,
                    quantity=1,
                )
            ],
            "cuts": [
                Cut(
                    name="Piece",
                    width_mm=400,
                    height_mm=500,
                    quantity=1,
                )
            ],
            "max_solutions": 1,
        }

        disabled_request = OptimizationRequest(
            **request_data,
            kerf=KerfSettings(
                kerf_width_mm=3,
                max_cut_length_enabled=False,
                max_cut_length_mm=450,
            ),
        )
        enabled_request = OptimizationRequest(
            **request_data,
            kerf=KerfSettings(
                kerf_width_mm=3,
                max_cut_length_enabled=True,
                max_cut_length_mm=450,
            ),
        )

        assert CutterOptimizer(disabled_request).optimize()
        with pytest.raises(ValueError):
            CutterOptimizer(enabled_request).optimize()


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
