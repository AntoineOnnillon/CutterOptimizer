from __future__ import annotations

import copy
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Tuple

from models import (
    Cut,
    CutPosition,
    CutStep,
    OptimizationRequest,
    OptimizationResult,
    OptimizationStrategy,
    Panel,
    PanelLayout,
    WoodGrainDirection,
)


@dataclass
class CutInstance:
    cut: Cut
    index: int
    cut_id: str


@dataclass
class Shelf:
    """Bande guillotine dans le sens choisi pour le panneau."""

    offset: float
    size: float
    used_primary: float = 0
    pieces_count: int = 0


@dataclass
class LayoutState:
    layout: PanelLayout
    direction: str
    shelves: List[Shelf]


@dataclass
class PlacementCandidate:
    state: LayoutState
    shelf: Shelf
    primary_pos: float
    cross_pos: float
    primary_size: float
    cross_size: float
    x: float
    y: float
    width: float
    height: float
    rotated: bool
    is_new_shelf: bool
    score: Tuple[float, ...]


@dataclass
class GuillotineRect:
    layout_index: int
    x: float
    y: float
    width: float
    height: float
    parent_step_number: Optional[int] = None
    level: int = 0


class CutterOptimizer:
    """
    Optimiseur de decoupes compatible scie circulaire / scie sur table.

    Le moteur teste plusieurs familles de plans guillotine:
    - bandes horizontales puis tronconnage dans chaque bande;
    - bandes verticales puis tronconnage dans chaque colonne;
    - plusieurs ordres de tri des pieces;
    - preference orientation normale ou tournee quand la rotation est autorisee.
    """

    EPSILON = 1e-6
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    EXHAUSTIVE_INSTANCE_LIMIT = 12
    MAX_SEARCH_STATES = 2000000
    MAX_EXHAUSTIVE_SOLUTIONS = 500

    def __init__(self, request: OptimizationRequest):
        self.request = request
        self.kerf = request.kerf.kerf_width_mm if request.kerf.apply_compensation else 0
        self.minimum_cut = request.kerf.minimum_cut_mm
        self.max_cut_length = (
            request.kerf.max_cut_length_mm
            if request.kerf.max_cut_length_enabled and request.kerf.max_cut_length_mm
            else None
        )
        self.panels = request.panels
        self.cuts = request.cuts
        self.strategy = request.strategy

    def optimize(self) -> List[OptimizationResult]:
        if self.strategy == OptimizationStrategy.MIN_CUTS:
            results = self._optimize_min_cuts()
        elif self.strategy == OptimizationStrategy.MIN_WASTE:
            results = self._optimize_min_waste()
        elif self.strategy == OptimizationStrategy.MIN_TIME:
            results = self._optimize_min_time()
        else:
            results = self._optimize_balanced()

        return results[: self.request.max_solutions]

    # =============== STRATEGIES D'OPTIMISATION ===============

    def _optimize_min_cuts(self) -> List[OptimizationResult]:
        return self._generate_solutions(preferred_score="cuts")

    def _optimize_min_waste(self) -> List[OptimizationResult]:
        return self._generate_solutions(preferred_score="waste")

    def _optimize_min_time(self) -> List[OptimizationResult]:
        return self._generate_solutions(preferred_score="cuts")

    def _optimize_balanced(self) -> List[OptimizationResult]:
        return self._generate_solutions(preferred_score="balanced")

    def _generate_solutions(self, preferred_score: str) -> List[OptimizationResult]:
        solutions: List[OptimizationResult] = []
        seen_signatures = set()
        base_instances = self._expand_cut_instances()

        if len(base_instances) <= self.EXHAUSTIVE_INSTANCE_LIMIT:
            guillotine_solutions = self._generate_guillotine_solutions(
                base_instances,
                preferred_score,
            )
            for result in guillotine_solutions:
                signature = self._layout_signature(result.layouts)
                if signature in seen_signatures:
                    continue
                seen_signatures.add(signature)
                solutions.append(result)

            exhaustive_solutions = self._generate_exhaustive_solutions(
                base_instances,
                preferred_score,
            )
            for result in exhaustive_solutions:
                signature = self._layout_signature(result.layouts)
                if signature in seen_signatures:
                    continue
                seen_signatures.add(signature)
                solutions.append(result)

        variants = []

        orderings = [
            self._order_by_area,
            self._order_by_width,
            self._order_by_height,
            self._order_by_long_side,
            self._order_by_same_dimension,
            self._order_original,
        ]
        directions = [self.HORIZONTAL, self.VERTICAL]
        score_modes = ["reusable", "waste", "compact"]
        orientation_modes = ["natural", "rotated"]

        for direction in directions:
            for order_func in orderings:
                ordered = order_func(base_instances)
                for score_mode in score_modes:
                    for orientation_mode in orientation_modes:
                        variants.append((ordered, direction, score_mode, orientation_mode))

        for instances, direction, score_mode, orientation_mode in variants:
            try:
                layouts = self._pack_instances(
                    instances,
                    direction=direction,
                    score_mode=score_mode,
                    orientation_mode=orientation_mode,
                )
            except ValueError:
                continue

            result = self._build_result(layouts)
            result.score = self._score_result(result, preferred_score)

            signature = self._layout_signature(result.layouts)
            if signature in seen_signatures:
                continue

            seen_signatures.add(signature)
            solutions.append(result)

        if not solutions:
            self._raise_unplaceable(self._expand_cut_instances())

        solutions.sort(key=lambda result: result.score, reverse=True)
        return self._filter_equivalent_solutions(solutions)

    def _generate_guillotine_solutions(
        self,
        instances: List[CutInstance],
        preferred_score: str,
    ) -> List[OptimizationResult]:
        unused_panels = self._expand_panel_stock()
        solutions: List[OptimizationResult] = []
        seen_complete_signatures = set()
        seen_search_states = set()
        states_explored = 0
        best_panels_found: Optional[int] = None

        def search(layouts, free_rects, stock, remaining, cut_sequence, cut_plan):
            nonlocal states_explored, best_panels_found

            if states_explored >= self.MAX_SEARCH_STATES:
                return
            states_explored += 1

            if best_panels_found is not None and len(layouts) > best_panels_found:
                return

            state_signature = self._guillotine_search_signature(layouts, free_rects, stock, remaining)
            if state_signature in seen_search_states:
                return
            seen_search_states.add(state_signature)

            if not remaining:
                if not layouts:
                    return

                complete_layouts = copy.deepcopy(layouts)
                self._attach_guillotine_offcuts(complete_layouts, free_rects)
                result = self._build_result(
                    complete_layouts,
                    cut_sequence_override=cut_sequence,
                    cut_plan_override=cut_plan,
                )
                result.score = self._score_result(result, preferred_score)
                signature = self._layout_signature(result.layouts)
                if signature in seen_complete_signatures:
                    return

                seen_complete_signatures.add(signature)
                solutions.append(result)
                solutions.sort(key=lambda item: item.score, reverse=True)
                del solutions[self.MAX_EXHAUSTIVE_SOLUTIONS :]

                if best_panels_found is None or result.panels_needed < best_panels_found:
                    best_panels_found = result.panels_needed
                return

            if not stock and not self._has_guillotine_existing_choice(layouts, free_rects, remaining):
                return

            for instance_index in self._distinct_remaining_indexes(remaining):
                instance = remaining[instance_index]
                next_remaining = remaining[:instance_index] + remaining[instance_index + 1 :]
                choices = self._all_guillotine_choices(layouts, free_rects, stock, instance)
                choices.sort(key=lambda choice: choice[-1])

                for choice in choices:
                    next_layouts, next_free_rects, next_stock, next_sequence, next_plan = self._apply_guillotine_choice(
                        layouts,
                        free_rects,
                        stock,
                        cut_sequence,
                        cut_plan,
                        instance,
                        choice,
                    )
                    search(
                        next_layouts,
                        next_free_rects,
                        next_stock,
                        next_remaining,
                        next_sequence,
                        next_plan,
                    )

        search([], [], unused_panels, list(instances), [], [])
        solutions.sort(key=lambda result: result.score, reverse=True)
        return solutions

    def _attach_guillotine_offcuts(self, layouts: List[PanelLayout], free_rects: List[GuillotineRect]) -> None:
        for layout in layouts:
            layout.offcuts = []

        for rect in free_rects:
            if rect.width <= self.EPSILON or rect.height <= self.EPSILON:
                continue
            layouts[rect.layout_index].offcuts.append(
                {
                    "x_mm": rect.x,
                    "y_mm": rect.y,
                    "width_mm": rect.width,
                    "height_mm": rect.height,
                    "area_mm2": rect.width * rect.height,
                }
            )

    def _has_guillotine_existing_choice(self, layouts, free_rects, remaining: List[CutInstance]) -> bool:
        return any(
            self._guillotine_existing_choices(layouts, free_rects, instance)
            for instance in remaining
        )

    def _all_guillotine_choices(self, layouts, free_rects, stock, instance):
        choices = self._guillotine_existing_choices(layouts, free_rects, instance)
        choices.extend(self._guillotine_new_panel_choices(stock, instance))
        return choices

    def _guillotine_existing_choices(self, layouts, free_rects, instance):
        choices = []

        for rect_index, rect in enumerate(free_rects):
            panel = self.panels[layouts[rect.layout_index].panel_index]
            for width, height, rotated in self._orientations(instance.cut, "natural", panel):
                if width > rect.width + self.EPSILON or height > rect.height + self.EPSILON:
                    continue
                for x, y in self._guillotine_placement_positions(
                    panel,
                    instance.cut,
                    rect,
                    width,
                    height,
                    rotated,
                ):
                    if not self._edge_bands_are_compatible(
                        panel,
                        instance.cut,
                        x,
                        y,
                        width,
                        height,
                        rotated,
                    ):
                        continue
                    for split_mode in ("vertical_first", "horizontal_first"):
                        if not self._guillotine_split_is_acceptable(
                            rect,
                            width,
                            height,
                            split_mode,
                            x,
                            y,
                        ):
                            continue
                        choices.append(
                            (
                                "existing",
                                rect_index,
                                None,
                                None,
                                x,
                                y,
                                width,
                                height,
                                rotated,
                                split_mode,
                                self._guillotine_choice_score(
                                    rect,
                                    width,
                                    height,
                                    rotated,
                                    split_mode,
                                    x,
                                    y,
                                ),
                            )
                        )

        return self._dedupe_guillotine_choices(choices)

    def _guillotine_new_panel_choices(self, stock, instance):
        choices = []

        for stock_index, (_panel_index, panel) in enumerate(stock):
            rect = GuillotineRect(
                layout_index=-1,
                x=0,
                y=0,
                width=panel.width_mm,
                height=panel.height_mm,
            )
            for width, height, rotated in self._orientations(instance.cut, "natural", panel):
                if width > rect.width + self.EPSILON or height > rect.height + self.EPSILON:
                    continue
                for x, y in self._guillotine_placement_positions(
                    panel,
                    instance.cut,
                    rect,
                    width,
                    height,
                    rotated,
                ):
                    if not self._edge_bands_are_compatible(
                        panel,
                        instance.cut,
                        x,
                        y,
                        width,
                        height,
                        rotated,
                    ):
                        continue
                    for split_mode in ("vertical_first", "horizontal_first"):
                        if not self._guillotine_split_is_acceptable(
                            rect,
                            width,
                            height,
                            split_mode,
                            x,
                            y,
                        ):
                            continue
                        choices.append(
                            (
                                "new_panel",
                                None,
                                stock_index,
                                None,
                                x,
                                y,
                                width,
                                height,
                                rotated,
                                split_mode,
                                self._guillotine_choice_score(
                                    rect,
                                    width,
                                    height,
                                    rotated,
                                    split_mode,
                                    x,
                                    y,
                                ),
                            )
                        )

        return self._dedupe_guillotine_choices(choices)

    def _dedupe_guillotine_choices(self, choices):
        deduped = {}
        for choice in choices:
            key = choice[:-1]
            if key not in deduped or choice[-1] < deduped[key][-1]:
                deduped[key] = choice
        return list(deduped.values())

    def _guillotine_choice_score(
        self,
        rect: GuillotineRect,
        width: float,
        height: float,
        rotated: bool,
        split_mode: str,
        x: Optional[float] = None,
        y: Optional[float] = None,
    ):
        x = rect.x if x is None else x
        y = rect.y if y is None else y
        remainders = self._split_guillotine_rect(rect, width, height, split_mode, x, y)
        offcut_areas = [item.width * item.height for item in remainders]
        largest_offcut = max(offcut_areas, default=0)
        leftover_area = sum(offcut_areas)

        return (
            float(rotated),
            -largest_offcut,
            leftover_area,
            min(abs(rect.width - width), abs(rect.height - height)),
        )

    def _guillotine_split_is_acceptable(
        self,
        rect: GuillotineRect,
        width: float,
        height: float,
        split_mode: str,
        x: Optional[float] = None,
        y: Optional[float] = None,
    ) -> bool:
        x = rect.x if x is None else x
        y = rect.y if y is None else y

        if not self._guillotine_position_is_corner_aligned(rect, x, y, width, height):
            return False

        left_gap, right_gap, top_gap, bottom_gap = self._guillotine_gaps(rect, x, y, width, height)
        side_gap = max(left_gap, right_gap)
        cross_gap = max(top_gap, bottom_gap)
        side_remainder = side_gap - self.kerf if side_gap > self.EPSILON else 0
        cross_remainder = cross_gap - self.kerf if cross_gap > self.EPSILON else 0

        if not self._is_acceptable_cut_size(side_remainder):
            return False
        if not self._is_acceptable_cut_size(cross_remainder):
            return False

        if split_mode == "vertical_first":
            return (
                self._is_allowed_cut_length(rect.height if side_remainder > self.EPSILON else 0)
                and self._is_allowed_cut_length(width if cross_remainder > self.EPSILON else 0)
            )

        return (
            self._is_allowed_cut_length(rect.width if cross_remainder > self.EPSILON else 0)
            and self._is_allowed_cut_length(height if side_remainder > self.EPSILON else 0)
        )

    def _apply_guillotine_choice(
        self,
        layouts,
        free_rects,
        stock,
        cut_sequence,
        cut_plan,
        instance,
        choice,
    ):
        (
            choice_type,
            rect_index,
            stock_index,
            _unused,
            x,
            y,
            width,
            height,
            rotated,
            split_mode,
            _score,
        ) = choice

        next_layouts = copy.deepcopy(layouts)
        next_free_rects = copy.deepcopy(free_rects)
        next_stock = list(stock)
        next_sequence = copy.deepcopy(cut_sequence)
        next_plan = copy.deepcopy(cut_plan)

        if choice_type == "new_panel":
            panel_index, panel = next_stock.pop(stock_index)
            layout_index = len(next_layouts)
            next_layouts.append(
                PanelLayout(
                    panel_index=panel_index,
                    panel_name=panel.name,
                    panel_width_mm=panel.width_mm,
                    panel_height_mm=panel.height_mm,
                    strip_direction="guillotine",
                    edge_bands=copy.deepcopy(panel.edge_bands),
                )
            )
            rect = GuillotineRect(
                layout_index=layout_index,
                x=0,
                y=0,
                width=panel.width_mm,
                height=panel.height_mm,
            )
        else:
            rect = next_free_rects.pop(rect_index)
            layout_index = rect.layout_index

        next_layouts[layout_index].cuts.append(
            CutPosition(
                cut_id=instance.cut_id,
                cut_name=instance.cut.name,
                x_mm=x,
                y_mm=y,
                width_mm=width,
                height_mm=height,
                rotated=rotated,
                required_edge_bands=copy.deepcopy(instance.cut.required_edge_bands),
            )
        )

        sequence_start_number = len(next_sequence) + 1
        plan_start_number = len(next_plan) + 1
        sequence_steps = self._guillotine_cut_steps_for_choice(
            rect,
            width,
            height,
            split_mode,
            layout_index + 1,
            relative_to_piece=True,
            x=x,
            y=y,
        )
        plan_steps = self._guillotine_cut_steps_for_choice(
            rect,
            width,
            height,
            split_mode,
            layout_index + 1,
            relative_to_piece=False,
            x=x,
            y=y,
        )
        self._assign_cut_step_dependencies(
            sequence_steps,
            rect.parent_step_number,
            rect.level,
            sequence_start_number,
        )
        self._assign_cut_step_dependencies(
            plan_steps,
            rect.parent_step_number,
            rect.level,
            plan_start_number,
        )

        axis_dependencies = self._guillotine_axis_dependencies(
            rect,
            width,
            height,
            split_mode,
            sequence_start_number,
            x,
            y,
        )
        vertical_parent, vertical_level = axis_dependencies["vertical"]
        horizontal_parent, horizontal_level = axis_dependencies["horizontal"]

        remainders = self._split_guillotine_rect(
            rect,
            width,
            height,
            split_mode,
            x,
            y,
            vertical_parent_step_number=vertical_parent,
            vertical_child_level=vertical_level,
            horizontal_parent_step_number=horizontal_parent,
            horizontal_child_level=horizontal_level,
        )
        next_free_rects.extend(remainders)
        self._update_layout_stats(next_layouts[layout_index])
        next_sequence.extend(sequence_steps)
        next_plan.extend(plan_steps)

        return next_layouts, next_free_rects, next_stock, next_sequence, next_plan

    def _assign_cut_step_dependencies(
        self,
        steps: List[CutStep],
        parent_step_number: Optional[int],
        level: int,
        start_number: int,
    ) -> None:
        previous_step_number = parent_step_number
        for offset, step in enumerate(steps):
            step.step_number = start_number + offset
            step.parent_step_number = previous_step_number
            step.level = level + offset
            previous_step_number = step.step_number

    def _guillotine_axis_dependencies(
        self,
        rect: GuillotineRect,
        width: float,
        height: float,
        split_mode: str,
        start_number: int,
        x: Optional[float] = None,
        y: Optional[float] = None,
    ):
        x = rect.x if x is None else x
        y = rect.y if y is None else y
        left_gap, right_gap, top_gap, bottom_gap = self._guillotine_gaps(rect, x, y, width, height)
        has_vertical = (
            left_gap - self.kerf > self.EPSILON
            or right_gap - self.kerf > self.EPSILON
        )
        has_horizontal = (
            top_gap - self.kerf > self.EPSILON
            or bottom_gap - self.kerf > self.EPSILON
        )
        dependencies = {
            "vertical": (None, 0),
            "horizontal": (None, 0),
        }
        current_number = start_number
        current_level = rect.level

        def register(axis: str) -> None:
            nonlocal current_number, current_level
            dependencies[axis] = (current_number, current_level + 1)
            current_number += 1
            current_level += 1

        if split_mode == "vertical_first":
            if has_vertical:
                register("vertical")
            if has_horizontal:
                register("horizontal")
        else:
            if has_horizontal:
                register("horizontal")
            if has_vertical:
                register("vertical")

        return dependencies

    def _split_guillotine_rect(
        self,
        rect: GuillotineRect,
        width: float,
        height: float,
        split_mode: str,
        x: Optional[float] = None,
        y: Optional[float] = None,
        vertical_parent_step_number: Optional[int] = None,
        vertical_child_level: int = 0,
        horizontal_parent_step_number: Optional[int] = None,
        horizontal_child_level: int = 0,
    ) -> List[GuillotineRect]:
        x = rect.x if x is None else x
        y = rect.y if y is None else y
        left_gap, right_gap, top_gap, bottom_gap = self._guillotine_gaps(rect, x, y, width, height)
        left_width = left_gap - self.kerf
        right_width = right_gap - self.kerf
        top_height = top_gap - self.kerf
        bottom_height = bottom_gap - self.kerf
        remainders: List[GuillotineRect] = []

        def add_remainder(
            rx: float,
            ry: float,
            rwidth: float,
            rheight: float,
            parent_step_number: Optional[int],
            level: int,
        ) -> None:
            if rwidth <= self.EPSILON or rheight <= self.EPSILON:
                return
            remainders.append(
                GuillotineRect(
                    layout_index=rect.layout_index,
                    x=rx,
                    y=ry,
                    width=rwidth,
                    height=rheight,
                    parent_step_number=parent_step_number,
                    level=level,
                )
            )

        if split_mode == "vertical_first":
            if left_gap > self.EPSILON:
                add_remainder(
                    rect.x,
                    rect.y,
                    left_width,
                    rect.height,
                    vertical_parent_step_number,
                    vertical_child_level,
                )
            elif right_gap > self.EPSILON:
                add_remainder(
                    x + width + self.kerf,
                    rect.y,
                    right_width,
                    rect.height,
                    vertical_parent_step_number,
                    vertical_child_level,
                )

            if top_gap > self.EPSILON:
                add_remainder(
                    x,
                    rect.y,
                    width,
                    top_height,
                    horizontal_parent_step_number,
                    horizontal_child_level,
                )
            elif bottom_gap > self.EPSILON:
                add_remainder(
                    x,
                    y + height + self.kerf,
                    width,
                    bottom_height,
                    horizontal_parent_step_number,
                    horizontal_child_level,
                )
        else:
            if top_gap > self.EPSILON:
                add_remainder(
                    rect.x,
                    rect.y,
                    rect.width,
                    top_height,
                    horizontal_parent_step_number,
                    horizontal_child_level,
                )
            elif bottom_gap > self.EPSILON:
                add_remainder(
                    rect.x,
                    y + height + self.kerf,
                    rect.width,
                    bottom_height,
                    horizontal_parent_step_number,
                    horizontal_child_level,
                )

            if left_gap > self.EPSILON:
                add_remainder(
                    rect.x,
                    y,
                    left_width,
                    height,
                    vertical_parent_step_number,
                    vertical_child_level,
                )
            elif right_gap > self.EPSILON:
                add_remainder(
                    x + width + self.kerf,
                    y,
                    right_width,
                    height,
                    vertical_parent_step_number,
                    vertical_child_level,
                )

        return remainders

    def _guillotine_placement_positions(
        self,
        panel: Panel,
        cut: Cut,
        rect: GuillotineRect,
        width: float,
        height: float,
        rotated: bool,
    ) -> List[Tuple[float, float]]:
        requirements = self._edge_band_requirements(cut.required_edge_bands)
        if not requirements:
            return [(rect.x, rect.y)]

        positions = set()
        for variant in self._placed_edge_requirement_variants(cut.required_edge_bands, rotated):
            x = rect.x
            y = rect.y

            if "left" in variant and "right" in variant:
                if abs(width - panel.width_mm) > self.EPSILON:
                    continue
                x = 0
            elif "left" in variant:
                x = 0
            elif "right" in variant:
                x = panel.width_mm - width

            if "top" in variant and "bottom" in variant:
                if abs(height - panel.height_mm) > self.EPSILON:
                    continue
                y = 0
            elif "top" in variant:
                y = 0
            elif "bottom" in variant:
                y = panel.height_mm - height

            if self._position_is_inside_rect(rect, x, y, width, height):
                positions.add((round(x, 6), round(y, 6)))

        return sorted(positions, key=lambda item: (item[1], item[0]))

    def _position_is_inside_rect(
        self,
        rect: GuillotineRect,
        x: float,
        y: float,
        width: float,
        height: float,
    ) -> bool:
        return (
            x + self.EPSILON >= rect.x
            and y + self.EPSILON >= rect.y
            and x + width <= rect.x + rect.width + self.EPSILON
            and y + height <= rect.y + rect.height + self.EPSILON
        )

    def _guillotine_position_is_corner_aligned(
        self,
        rect: GuillotineRect,
        x: float,
        y: float,
        width: float,
        height: float,
    ) -> bool:
        if not self._position_is_inside_rect(rect, x, y, width, height):
            return False

        left_gap, right_gap, top_gap, bottom_gap = self._guillotine_gaps(rect, x, y, width, height)
        return (
            (left_gap <= self.EPSILON or right_gap <= self.EPSILON)
            and (top_gap <= self.EPSILON or bottom_gap <= self.EPSILON)
        )

    def _guillotine_gaps(
        self,
        rect: GuillotineRect,
        x: float,
        y: float,
        width: float,
        height: float,
    ) -> Tuple[float, float, float, float]:
        return (
            max(x - rect.x, 0),
            max((rect.x + rect.width) - (x + width), 0),
            max(y - rect.y, 0),
            max((rect.y + rect.height) - (y + height), 0),
        )

    def _guillotine_cut_steps_for_choice(
        self,
        rect: GuillotineRect,
        width: float,
        height: float,
        split_mode: str,
        panel_number: int,
        relative_to_piece: bool,
        x: Optional[float] = None,
        y: Optional[float] = None,
    ) -> List[CutStep]:
        steps: List[CutStep] = []
        x = rect.x if x is None else x
        y = rect.y if y is None else y
        left_gap, right_gap, top_gap, bottom_gap = self._guillotine_gaps(rect, x, y, width, height)
        has_left = left_gap - self.kerf > self.EPSILON
        has_right = right_gap - self.kerf > self.EPSILON
        has_top = top_gap - self.kerf > self.EPSILON
        has_bottom = bottom_gap - self.kerf > self.EPSILON

        def step(description, is_longitudinal, position):
            steps.append(
                CutStep(
                    step_number=0,
                    panel_index=panel_number,
                    is_longitudinal=is_longitudinal,
                    cut_position_mm=position,
                    pieces_count=1,
                    description=description,
                )
            )

        def vertical_description(
            position: float,
            piece_width: float,
            piece_height: float,
            from_side: str,
        ) -> str:
            if relative_to_piece:
                if from_side == "right":
                    return (
                        f"Coupe verticale a {position:g} mm depuis la droite sur le morceau "
                        f"{piece_width:g}x{piece_height:g}"
                    )
                return (
                    f"Coupe verticale a {position:g} mm sur le morceau "
                    f"{piece_width:g}x{piece_height:g}"
                )
            return (
                f"Coupe verticale x={position:g} mm depuis le panneau, "
                f"dans le morceau {piece_width:g}x{piece_height:g}"
            )

        def horizontal_description(
            position: float,
            piece_width: float,
            piece_height: float,
            from_side: str,
        ) -> str:
            if relative_to_piece:
                if from_side == "bottom":
                    return (
                        f"Coupe horizontale a {position:g} mm depuis le bas sur le morceau "
                        f"{piece_width:g}x{piece_height:g}"
                    )
                return (
                    f"Coupe horizontale a {position:g} mm sur le morceau "
                    f"{piece_width:g}x{piece_height:g}"
                )
            return (
                f"Coupe horizontale y={position:g} mm depuis le panneau, "
                f"dans le morceau {piece_width:g}x{piece_height:g}"
            )

        def add_vertical_cut(piece_width: float, piece_height: float) -> None:
            if has_left:
                position = width if relative_to_piece else x
                description = vertical_description(position, piece_width, piece_height, "right")
            elif has_right:
                position = width if relative_to_piece else x + width
                description = vertical_description(position, piece_width, piece_height, "left")
            else:
                return
            step(description, False, position)

        def add_horizontal_cut(piece_width: float, piece_height: float) -> None:
            if has_top:
                position = height if relative_to_piece else y
                description = horizontal_description(position, piece_width, piece_height, "bottom")
            elif has_bottom:
                position = height if relative_to_piece else y + height
                description = horizontal_description(position, piece_width, piece_height, "top")
            else:
                return
            step(description, True, position)

        if split_mode == "vertical_first":
            add_vertical_cut(rect.width, rect.height)
            add_horizontal_cut(width, rect.height)
        else:
            add_horizontal_cut(rect.width, rect.height)
            add_vertical_cut(rect.width, height)

        return steps

    def _guillotine_search_signature(self, layouts, free_rects, stock, remaining):
        remaining_counts = {}
        for instance in remaining:
            cut = instance.cut
            key = (
                cut.name,
                round(cut.width_mm, 4),
                round(cut.height_mm, 4),
                cut.grain_direction,
                self._edge_band_signature(cut.required_edge_bands),
            )
            remaining_counts[key] = remaining_counts.get(key, 0) + 1

        layout_signature = self._layout_signature(layouts)
        layout_grain_signature = tuple(
            (
                layout_index,
                layout.panel_index,
                self.panels[layout.panel_index].grain_direction,
            )
            for layout_index, layout in enumerate(layouts)
        )
        free_signature = tuple(
            sorted(
                (
                    rect.layout_index,
                    round(rect.x, 4),
                    round(rect.y, 4),
                    round(rect.width, 4),
                    round(rect.height, 4),
                )
                for rect in free_rects
            )
        )
        stock_signature = tuple(
            sorted(
                (
                    panel_index,
                    round(panel.width_mm, 4),
                    round(panel.height_mm, 4),
                    panel.grain_direction,
                )
                for panel_index, panel in stock
            )
        )

        return (
            tuple(sorted(remaining_counts.items())),
            layout_signature,
            layout_grain_signature,
            free_signature,
            stock_signature,
        )

    def _generate_exhaustive_solutions(
        self,
        instances: List[CutInstance],
        preferred_score: str,
    ) -> List[OptimizationResult]:
        unused_panels = self._expand_panel_stock()
        solutions: List[OptimizationResult] = []
        seen_complete_signatures = set()
        seen_search_states = set()
        states_explored = 0
        best_panels_found: Optional[int] = None

        def search(active_states: List[LayoutState], remaining: List[CutInstance], stock):
            nonlocal states_explored, best_panels_found

            if states_explored >= self.MAX_SEARCH_STATES:
                return
            states_explored += 1

            if best_panels_found is not None and len(active_states) > best_panels_found:
                return

            state_signature = self._search_signature(active_states, remaining, stock)
            if state_signature in seen_search_states:
                return
            seen_search_states.add(state_signature)

            if not remaining:
                layouts = [state.layout for state in active_states if state.layout.cuts]
                if not layouts:
                    return

                result = self._build_result(copy.deepcopy(layouts))
                result.score = self._score_result(result, preferred_score)
                signature = self._layout_signature(result.layouts)
                if signature in seen_complete_signatures:
                    return

                seen_complete_signatures.add(signature)
                solutions.append(result)
                solutions.sort(key=lambda item: item.score, reverse=True)
                del solutions[self.MAX_EXHAUSTIVE_SOLUTIONS :]

                if best_panels_found is None or result.panels_needed < best_panels_found:
                    best_panels_found = result.panels_needed
                return

            if not stock and not self._has_any_possible_existing_placement(active_states, remaining):
                return

            for instance_index in self._distinct_remaining_indexes(remaining):
                instance = remaining[instance_index]
                next_remaining = remaining[:instance_index] + remaining[instance_index + 1 :]
                choices = self._all_search_choices(active_states, stock, instance)

                choices.sort(key=lambda choice: choice[-1])
                for choice in choices:
                    next_states, next_stock = self._apply_search_choice(
                        active_states,
                        stock,
                        instance,
                        choice,
                    )
                    search(next_states, next_remaining, next_stock)

        search([], list(instances), unused_panels)
        solutions.sort(key=lambda result: result.score, reverse=True)
        return solutions

    def _distinct_remaining_indexes(self, remaining: List[CutInstance]) -> List[int]:
        indexes: List[int] = []
        seen_keys = set()

        for index, instance in enumerate(remaining):
            cut = instance.cut
            key = (
                cut.name,
                cut.width_mm,
                cut.height_mm,
                cut.grain_direction,
                self._edge_band_signature(cut.required_edge_bands),
            )
            if key in seen_keys:
                continue
            seen_keys.add(key)
            indexes.append(index)

        return indexes

    def _has_any_possible_existing_placement(
        self,
        active_states: List[LayoutState],
        remaining: List[CutInstance],
    ) -> bool:
        return any(
            self._all_existing_state_choices(active_states, instance)
            for instance in remaining
        )

    def _all_search_choices(self, active_states, stock, instance):
        choices = self._all_existing_state_choices(active_states, instance)
        choices.extend(self._all_new_panel_choices(stock, instance))
        return choices

    def _all_existing_state_choices(self, active_states, instance):
        choices = []

        for state_index, state in enumerate(active_states):
            panel = self.panels[state.layout.panel_index]
            panel_primary = self._panel_primary_length(state.layout, state.direction)
            panel_cross = self._panel_cross_length(state.layout, state.direction)

            for shelf_index, shelf in enumerate(state.shelves):
                primary_pos = 0 if shelf.pieces_count == 0 else shelf.used_primary + self.kerf
                for width, height, rotated in self._orientations(instance.cut, "natural", panel):
                    primary_size, cross_size = self._to_primary_cross(width, height, state.direction)
                    if cross_size > shelf.size + self.EPSILON:
                        continue
                    if primary_pos + primary_size > panel_primary + self.EPSILON:
                        continue
                    if not self._placement_remainders_are_acceptable(
                        state,
                        shelf,
                        primary_pos,
                        primary_size,
                        cross_size,
                        is_new_shelf=False,
                    ):
                        continue
                    x, y = self._to_xy(primary_pos, shelf.offset, state.direction)
                    if not self._edge_bands_are_compatible(
                        panel,
                        instance.cut,
                        x,
                        y,
                        width,
                        height,
                        rotated,
                    ):
                        continue
                    score = self._placement_score(
                        state,
                        shelf,
                        primary_pos,
                        primary_size,
                        cross_size,
                        rotated,
                        is_new_shelf=False,
                        score_mode="reusable",
                    )
                    choices.append(
                        (
                            "existing",
                            state_index,
                            shelf_index,
                            None,
                            None,
                            width,
                            height,
                            rotated,
                            primary_pos,
                            shelf.offset,
                            primary_size,
                            cross_size,
                            score,
                        )
                    )

            cross_pos = self._next_shelf_offset(state)
            for width, height, rotated in self._orientations(instance.cut, "natural", panel):
                primary_size, cross_size = self._to_primary_cross(width, height, state.direction)
                if primary_size > panel_primary + self.EPSILON:
                    continue
                if cross_pos + cross_size > panel_cross + self.EPSILON:
                    continue
                shelf = Shelf(offset=cross_pos, size=cross_size)
                if not self._placement_remainders_are_acceptable(
                    state,
                    shelf,
                    0,
                    primary_size,
                    cross_size,
                    is_new_shelf=True,
                ):
                    continue
                x, y = self._to_xy(0, cross_pos, state.direction)
                if not self._edge_bands_are_compatible(
                    panel,
                    instance.cut,
                    x,
                    y,
                    width,
                    height,
                    rotated,
                ):
                    continue
                score = self._placement_score(
                    state,
                    shelf,
                    0,
                    primary_size,
                    cross_size,
                    rotated,
                    is_new_shelf=True,
                    score_mode="reusable",
                )
                choices.append(
                    (
                        "new_shelf",
                        state_index,
                        None,
                        None,
                        None,
                        width,
                        height,
                        rotated,
                        0,
                        cross_pos,
                        primary_size,
                        cross_size,
                        score,
                    )
                )

        return choices

    def _all_new_panel_choices(self, stock, instance):
        choices = []

        for stock_index, (panel_index, panel) in enumerate(stock):
            for direction in (self.HORIZONTAL, self.VERTICAL):
                layout = PanelLayout(
                    panel_index=panel_index,
                    panel_name=panel.name,
                    panel_width_mm=panel.width_mm,
                    panel_height_mm=panel.height_mm,
                    strip_direction=direction,
                    edge_bands=copy.deepcopy(panel.edge_bands),
                )
                state = LayoutState(layout=layout, direction=direction, shelves=[])
                panel_primary = self._panel_primary_length(layout, direction)
                panel_cross = self._panel_cross_length(layout, direction)

                for width, height, rotated in self._orientations(instance.cut, "natural", panel):
                    primary_size, cross_size = self._to_primary_cross(width, height, direction)
                    if primary_size > panel_primary + self.EPSILON:
                        continue
                    if cross_size > panel_cross + self.EPSILON:
                        continue

                    shelf = Shelf(offset=0, size=cross_size)
                    if not self._placement_remainders_are_acceptable(
                        state,
                        shelf,
                        0,
                        primary_size,
                        cross_size,
                        is_new_shelf=True,
                    ):
                        continue
                    x, y = self._to_xy(0, 0, direction)
                    if not self._edge_bands_are_compatible(
                        panel,
                        instance.cut,
                        x,
                        y,
                        width,
                        height,
                        rotated,
                    ):
                        continue
                    score = self._placement_score(
                        state,
                        shelf,
                        0,
                        primary_size,
                        cross_size,
                        rotated,
                        is_new_shelf=True,
                        score_mode="reusable",
                    )
                    choices.append(
                        (
                            "new_panel",
                            None,
                            None,
                            stock_index,
                            direction,
                            width,
                            height,
                            rotated,
                            0,
                            0,
                            primary_size,
                            cross_size,
                            score,
                        )
                    )

        return choices

    def _apply_search_choice(self, active_states, stock, instance, choice):
        (
            choice_type,
            state_index,
            shelf_index,
            stock_index,
            direction,
            width,
            height,
            rotated,
            primary_pos,
            cross_pos,
            primary_size,
            cross_size,
            _score,
        ) = choice

        next_states = copy.deepcopy(active_states)
        next_stock = list(stock)

        if choice_type == "new_panel":
            panel_index, panel = next_stock.pop(stock_index)
            state = self._new_layout_state(panel_index, panel, direction)
            next_states.append(state)
        else:
            state = next_states[state_index]

        if choice_type in ("new_panel", "new_shelf"):
            shelf = Shelf(offset=cross_pos, size=cross_size)
            state.shelves.append(shelf)
        else:
            shelf = state.shelves[shelf_index]

        x, y = self._to_xy(primary_pos, cross_pos, state.direction)
        state.layout.cuts.append(
            CutPosition(
                cut_id=instance.cut_id,
                cut_name=instance.cut.name,
                x_mm=x,
                y_mm=y,
                width_mm=width,
                height_mm=height,
                rotated=rotated,
                required_edge_bands=copy.deepcopy(instance.cut.required_edge_bands),
            )
        )
        shelf.used_primary = max(shelf.used_primary, primary_pos + primary_size)
        shelf.pieces_count += 1
        self._update_layout_stats(state.layout)

        return next_states, next_stock

    def _search_signature(self, active_states, remaining, stock):
        remaining_counts = {}
        for instance in remaining:
            cut = instance.cut
            key = (
                cut.name,
                round(cut.width_mm, 4),
                round(cut.height_mm, 4),
                cut.grain_direction,
                self._edge_band_signature(cut.required_edge_bands),
            )
            remaining_counts[key] = remaining_counts.get(key, 0) + 1

        layout_signature = self._layout_signature([state.layout for state in active_states])
        layout_grain_signature = tuple(
            (
                state_index,
                state.layout.panel_index,
                self.panels[state.layout.panel_index].grain_direction,
            )
            for state_index, state in enumerate(active_states)
        )
        stock_signature = tuple(
            sorted(
                (
                    panel_index,
                    round(panel.width_mm, 4),
                    round(panel.height_mm, 4),
                    panel.grain_direction,
                )
                for panel_index, panel in stock
            )
        )

        return (
            tuple(sorted(remaining_counts.items())),
            layout_signature,
            layout_grain_signature,
            stock_signature,
        )

    def _order_original(self, instances: List[CutInstance]) -> List[CutInstance]:
        return list(instances)

    def _order_by_area(self, instances: List[CutInstance]) -> List[CutInstance]:
        return sorted(
            instances,
            key=lambda inst: inst.cut.width_mm * inst.cut.height_mm,
            reverse=True,
        )

    def _order_by_width(self, instances: List[CutInstance]) -> List[CutInstance]:
        return sorted(
            instances,
            key=lambda inst: (
                inst.cut.width_mm,
                inst.cut.height_mm,
                inst.cut.width_mm * inst.cut.height_mm,
            ),
            reverse=True,
        )

    def _order_by_height(self, instances: List[CutInstance]) -> List[CutInstance]:
        return sorted(
            instances,
            key=lambda inst: (
                inst.cut.height_mm,
                inst.cut.width_mm,
                inst.cut.width_mm * inst.cut.height_mm,
            ),
            reverse=True,
        )

    def _order_by_long_side(self, instances: List[CutInstance]) -> List[CutInstance]:
        return sorted(
            instances,
            key=lambda inst: (
                max(inst.cut.width_mm, inst.cut.height_mm),
                min(inst.cut.width_mm, inst.cut.height_mm),
                inst.cut.width_mm * inst.cut.height_mm,
            ),
            reverse=True,
        )

    def _order_by_same_dimension(self, instances: List[CutInstance]) -> List[CutInstance]:
        return sorted(
            instances,
            key=lambda inst: (
                inst.cut.width_mm,
                inst.cut.height_mm,
                inst.cut.name,
            ),
            reverse=True,
        )

    # =============== PACKING GUILLOTINE ===============

    def _expand_cut_instances(self) -> List[CutInstance]:
        instances: List[CutInstance] = []

        for cut_index, cut in enumerate(self.cuts):
            base_id = cut.id or f"cut_{cut_index + 1}"
            for qty_index in range(cut.quantity):
                instances.append(
                    CutInstance(
                        cut=cut,
                        index=qty_index + 1,
                        cut_id=f"{base_id}_{qty_index + 1}",
                    )
                )

        return instances

    def _pack_instances(
        self,
        instances: List[CutInstance],
        direction: str,
        score_mode: str,
        orientation_mode: str,
    ) -> List[PanelLayout]:
        active_states: List[LayoutState] = []
        unused_panels = self._expand_panel_stock()
        unplaced: List[CutInstance] = []

        for instance in instances:
            candidate = self._find_best_candidate(
                active_states,
                instance,
                score_mode,
                orientation_mode,
            )

            if candidate is None:
                candidate, stock_index = self._find_best_new_panel_candidate(
                    unused_panels,
                    instance,
                    direction,
                    score_mode,
                    orientation_mode,
                )
                if candidate is not None and stock_index is not None:
                    active_states.append(candidate.state)
                    unused_panels.pop(stock_index)

            if candidate is None:
                unplaced.append(instance)
                continue

            self._place_candidate(candidate, instance)

        if unplaced:
            self._raise_unplaceable(unplaced)

        return [state.layout for state in active_states if state.layout.cuts]

    def _raise_unplaceable(self, unplaced: List[CutInstance]) -> None:
        summary = ", ".join(
            f"{item.cut.name} #{item.index} ({item.cut.width_mm:g}x{item.cut.height_mm:g})"
            for item in unplaced[:5]
        )
        if len(unplaced) > 5:
            summary += f", +{len(unplaced) - 5} autre(s)"
        raise ValueError(f"Impossible de placer toutes les decoupes: {summary}")

    def _expand_panel_stock(self) -> List[Tuple[int, Panel]]:
        stock: List[Tuple[int, Panel]] = []
        for panel_index, panel in enumerate(self.panels):
            for _ in range(panel.quantity):
                stock.append((panel_index, panel))

        stock.sort(key=lambda item: item[1].width_mm * item[1].height_mm)
        return stock

    def _new_layout_state(self, panel_index: int, panel: Panel, direction: str) -> LayoutState:
        layout = PanelLayout(
            panel_index=panel_index,
            panel_name=panel.name,
            panel_width_mm=panel.width_mm,
            panel_height_mm=panel.height_mm,
            strip_direction=direction,
            edge_bands=copy.deepcopy(panel.edge_bands),
        )
        return LayoutState(layout=layout, direction=direction, shelves=[])

    def _find_best_candidate(
        self,
        states: List[LayoutState],
        instance: CutInstance,
        score_mode: str,
        orientation_mode: str,
    ) -> Optional[PlacementCandidate]:
        best: Optional[PlacementCandidate] = None

        for state in states:
            candidate = self._find_candidate_in_state(
                state,
                instance,
                score_mode,
                orientation_mode,
            )
            if candidate is None:
                continue
            if best is None or candidate.score < best.score:
                best = candidate

        return best

    def _find_best_new_panel_candidate(
        self,
        unused_panels: List[Tuple[int, Panel]],
        instance: CutInstance,
        direction: str,
        score_mode: str,
        orientation_mode: str,
    ) -> Tuple[Optional[PlacementCandidate], Optional[int]]:
        best: Optional[PlacementCandidate] = None
        best_stock_index: Optional[int] = None

        for stock_index, (panel_index, panel) in enumerate(unused_panels):
            state = self._new_layout_state(panel_index, panel, direction)
            candidate = self._find_new_shelf_candidate(
                state,
                instance,
                score_mode,
                orientation_mode,
            )
            if candidate is None:
                continue
            if best is None or candidate.score < best.score:
                best = candidate
                best_stock_index = stock_index

        return best, best_stock_index

    def _find_candidate_in_state(
        self,
        state: LayoutState,
        instance: CutInstance,
        score_mode: str,
        orientation_mode: str,
    ) -> Optional[PlacementCandidate]:
        best: Optional[PlacementCandidate] = None

        for shelf in state.shelves:
            candidate = self._find_existing_shelf_candidate(
                state,
                shelf,
                instance,
                score_mode,
                orientation_mode,
            )
            if candidate is None:
                continue
            if best is None or candidate.score < best.score:
                best = candidate

        new_shelf_candidate = self._find_new_shelf_candidate(
            state,
            instance,
            score_mode,
            orientation_mode,
        )
        if new_shelf_candidate is not None and (
            best is None or new_shelf_candidate.score < best.score
        ):
            best = new_shelf_candidate

        return best

    def _find_existing_shelf_candidate(
        self,
        state: LayoutState,
        shelf: Shelf,
        instance: CutInstance,
        score_mode: str,
        orientation_mode: str,
    ) -> Optional[PlacementCandidate]:
        best: Optional[PlacementCandidate] = None
        primary_pos = 0 if shelf.pieces_count == 0 else shelf.used_primary + self.kerf
        panel_primary = self._panel_primary_length(state.layout, state.direction)
        panel = self.panels[state.layout.panel_index]

        for actual_width, actual_height, rotated in self._orientations(
            instance.cut,
            orientation_mode,
            panel,
        ):
            primary_size, cross_size = self._to_primary_cross(
                actual_width,
                actual_height,
                state.direction,
            )
            if cross_size > shelf.size + self.EPSILON:
                continue
            if primary_pos + primary_size > panel_primary + self.EPSILON:
                continue
            if not self._placement_remainders_are_acceptable(
                state,
                shelf,
                primary_pos,
                primary_size,
                cross_size,
                is_new_shelf=False,
            ):
                continue

            x, y = self._to_xy(primary_pos, shelf.offset, state.direction)
            if not self._edge_bands_are_compatible(
                panel,
                instance.cut,
                x,
                y,
                actual_width,
                actual_height,
                rotated,
            ):
                continue
            score = self._placement_score(
                state,
                shelf,
                primary_pos,
                primary_size,
                cross_size,
                rotated,
                is_new_shelf=False,
                score_mode=score_mode,
            )
            candidate = PlacementCandidate(
                state=state,
                shelf=shelf,
                primary_pos=primary_pos,
                cross_pos=shelf.offset,
                primary_size=primary_size,
                cross_size=cross_size,
                x=x,
                y=y,
                width=actual_width,
                height=actual_height,
                rotated=rotated,
                is_new_shelf=False,
                score=score,
            )
            if best is None or candidate.score < best.score:
                best = candidate

        return best

    def _find_new_shelf_candidate(
        self,
        state: LayoutState,
        instance: CutInstance,
        score_mode: str,
        orientation_mode: str,
    ) -> Optional[PlacementCandidate]:
        best: Optional[PlacementCandidate] = None
        cross_pos = self._next_shelf_offset(state)
        panel_primary = self._panel_primary_length(state.layout, state.direction)
        panel_cross = self._panel_cross_length(state.layout, state.direction)
        panel = self.panels[state.layout.panel_index]

        for actual_width, actual_height, rotated in self._orientations(
            instance.cut,
            orientation_mode,
            panel,
        ):
            primary_size, cross_size = self._to_primary_cross(
                actual_width,
                actual_height,
                state.direction,
            )
            if primary_size > panel_primary + self.EPSILON:
                continue
            if cross_pos + cross_size > panel_cross + self.EPSILON:
                continue

            shelf = Shelf(offset=cross_pos, size=cross_size)
            if not self._placement_remainders_are_acceptable(
                state,
                shelf,
                0,
                primary_size,
                cross_size,
                is_new_shelf=True,
            ):
                continue
            x, y = self._to_xy(0, cross_pos, state.direction)
            if not self._edge_bands_are_compatible(
                panel,
                instance.cut,
                x,
                y,
                actual_width,
                actual_height,
                rotated,
            ):
                continue
            score = self._placement_score(
                state,
                shelf,
                0,
                primary_size,
                cross_size,
                rotated,
                is_new_shelf=True,
                score_mode=score_mode,
            )
            candidate = PlacementCandidate(
                state=state,
                shelf=shelf,
                primary_pos=0,
                cross_pos=cross_pos,
                primary_size=primary_size,
                cross_size=cross_size,
                x=x,
                y=y,
                width=actual_width,
                height=actual_height,
                rotated=rotated,
                is_new_shelf=True,
                score=score,
            )
            if best is None or candidate.score < best.score:
                best = candidate

        return best

    def _orientations(
        self,
        cut: Cut,
        orientation_mode: str = "natural",
        panel: Optional[Panel] = None,
    ) -> List[Tuple[float, float, bool]]:
        natural = (cut.width_mm, cut.height_mm, False)
        rotated = (cut.height_mm, cut.width_mm, True)

        candidates = [natural]
        if (
            abs(cut.width_mm - cut.height_mm) > self.EPSILON
            or self._grain_constraint_applies(cut, panel)
            or self._edge_band_requirements(cut.required_edge_bands)
        ):
            candidates.append(rotated)

        if orientation_mode == "rotated":
            candidates = list(reversed(candidates))

        return [
            candidate
            for candidate in candidates
            if self._grain_is_compatible(cut, panel, candidate[2])
        ]

    def _grain_constraint_applies(self, cut: Cut, panel: Optional[Panel]) -> bool:
        return (
            panel is not None
            and cut.grain_direction != WoodGrainDirection.ANY
            and panel.grain_direction != WoodGrainDirection.ANY
        )

    def _edge_band_signature(self, edge_bands) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
        return (
            edge_bands.top,
            edge_bands.right,
            edge_bands.bottom,
            edge_bands.left,
        )

    def _edge_bands_are_compatible(
        self,
        panel: Panel,
        cut: Cut,
        x: float,
        y: float,
        width: float,
        height: float,
        rotated: bool,
    ) -> bool:
        if not self._edge_band_requirements(cut.required_edge_bands):
            return True

        for requirements in self._placed_edge_requirement_variants(cut.required_edge_bands, rotated):
            if self._edge_band_requirement_variant_matches(
                panel,
                requirements,
                x,
                y,
                width,
                height,
            ):
                return True

        return False

    def _edge_band_requirements(self, edge_bands):
        return {
            side: self._normalize_edge_band_name(getattr(edge_bands, side))
            for side in ("top", "right", "bottom", "left")
            if self._normalize_edge_band_name(getattr(edge_bands, side))
        }

    def _placed_edge_requirement_variants(self, required_edge_bands, rotated: bool):
        requirements = self._edge_band_requirements(required_edge_bands)
        if not rotated:
            turned_180 = {
                "top": "bottom",
                "right": "left",
                "bottom": "top",
                "left": "right",
            }
            return self._dedupe_edge_requirement_variants(
                [
                    requirements,
                    {
                        turned_180[final_side]: required_name
                        for final_side, required_name in requirements.items()
                    },
                ]
            )

        clockwise = {
            "top": "right",
            "right": "bottom",
            "bottom": "left",
            "left": "top",
        }
        counter_clockwise = {
            "top": "left",
            "right": "top",
            "bottom": "right",
            "left": "bottom",
        }

        return self._dedupe_edge_requirement_variants(
            [
                {
                    placed_side: required_name
                    for final_side, required_name in requirements.items()
                    for placed_side in (mapping[final_side],)
                }
                for mapping in (clockwise, counter_clockwise)
            ]
        )

    def _dedupe_edge_requirement_variants(self, variants):
        deduped = []
        seen = set()

        for variant in variants:
            key = tuple(sorted(variant.items()))
            if key in seen:
                continue
            seen.add(key)
            deduped.append(variant)

        return deduped

    def _edge_band_requirement_variant_matches(
        self,
        panel: Panel,
        requirements,
        x: float,
        y: float,
        width: float,
        height: float,
    ) -> bool:
        for placed_side, required_name in requirements.items():
            if not self._placed_side_is_on_panel_edge(panel, placed_side, x, y, width, height):
                return False
            panel_edge_name = self._normalize_edge_band_name(
                getattr(panel.edge_bands, placed_side)
            )
            if panel_edge_name != required_name:
                return False

        return True

    def _placed_side_is_on_panel_edge(
        self,
        panel: Panel,
        side: str,
        x: float,
        y: float,
        width: float,
        height: float,
    ) -> bool:
        if side == "top":
            return abs(y) <= self.EPSILON
        if side == "right":
            return abs((x + width) - panel.width_mm) <= self.EPSILON
        if side == "bottom":
            return abs((y + height) - panel.height_mm) <= self.EPSILON
        if side == "left":
            return abs(x) <= self.EPSILON
        return False

    def _normalize_edge_band_name(self, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        normalized = str(value).strip().casefold()
        return normalized or None

    def _grain_is_compatible(self, cut: Cut, panel: Optional[Panel], rotated: bool) -> bool:
        if not self._grain_constraint_applies(cut, panel):
            return True

        return (
            self._piece_grain_direction_from_panel(panel.grain_direction, rotated)
            == cut.grain_direction
        )

    def _piece_grain_direction_from_panel(
        self,
        panel_grain: WoodGrainDirection,
        rotated: bool,
    ) -> WoodGrainDirection:
        if not rotated:
            return panel_grain

        if panel_grain == WoodGrainDirection.HORIZONTAL:
            return WoodGrainDirection.VERTICAL
        if panel_grain == WoodGrainDirection.VERTICAL:
            return WoodGrainDirection.HORIZONTAL
        return WoodGrainDirection.ANY

    def _panel_primary_length(self, layout: PanelLayout, direction: str) -> float:
        return layout.panel_width_mm if direction == self.HORIZONTAL else layout.panel_height_mm

    def _panel_cross_length(self, layout: PanelLayout, direction: str) -> float:
        return layout.panel_height_mm if direction == self.HORIZONTAL else layout.panel_width_mm

    def _to_primary_cross(
        self,
        width: float,
        height: float,
        direction: str,
    ) -> Tuple[float, float]:
        if direction == self.HORIZONTAL:
            return width, height
        return height, width

    def _to_xy(self, primary_pos: float, cross_pos: float, direction: str) -> Tuple[float, float]:
        if direction == self.HORIZONTAL:
            return primary_pos, cross_pos
        return cross_pos, primary_pos

    def _next_shelf_offset(self, state: LayoutState) -> float:
        if not state.shelves:
            return 0
        return max(shelf.offset + shelf.size for shelf in state.shelves) + self.kerf

    def _is_acceptable_cut_size(self, size: float) -> bool:
        return size <= self.EPSILON or size + self.EPSILON >= self.minimum_cut

    def _is_allowed_cut_length(self, length: float) -> bool:
        if length <= self.EPSILON or self.max_cut_length is None:
            return True
        return length <= self.max_cut_length + self.EPSILON

    def _placement_remainders_are_acceptable(
        self,
        state: LayoutState,
        shelf: Shelf,
        primary_pos: float,
        primary_size: float,
        cross_size: float,
        is_new_shelf: bool,
    ) -> bool:
        panel_primary = self._panel_primary_length(state.layout, state.direction)
        panel_cross = self._panel_cross_length(state.layout, state.direction)
        remaining_primary = panel_primary - (primary_pos + primary_size)
        if not self._is_acceptable_cut_size(remaining_primary):
            return False
        if remaining_primary > self.EPSILON and not self._is_allowed_cut_length(shelf.size):
            return False

        if is_new_shelf:
            remaining_cross = panel_cross - (shelf.offset + shelf.size)
            return (
                self._is_acceptable_cut_size(remaining_cross)
                and self._is_allowed_cut_length(panel_primary if remaining_cross > self.EPSILON else 0)
            )

        cross_trim = shelf.size - cross_size
        return (
            self._is_acceptable_cut_size(cross_trim)
            and self._is_allowed_cut_length(primary_size if cross_trim > self.EPSILON else 0)
        )

    def _placement_score(
        self,
        state: LayoutState,
        shelf: Shelf,
        primary_pos: float,
        primary_size: float,
        cross_size: float,
        rotated: bool,
        is_new_shelf: bool,
        score_mode: str,
    ) -> Tuple[float, ...]:
        panel_primary = self._panel_primary_length(state.layout, state.direction)
        panel_cross = self._panel_cross_length(state.layout, state.direction)

        remaining_primary = panel_primary - (primary_pos + primary_size)
        remaining_cross = panel_cross - (shelf.offset + shelf.size)
        strip_waste = max(shelf.size - cross_size, 0) * primary_size
        future_offcut = max(
            remaining_cross * panel_primary,
            remaining_primary * shelf.size,
        )

        if score_mode == "reusable":
            return (
                float(is_new_shelf),
                float(rotated),
                -future_offcut,
                remaining_primary,
                strip_waste,
                remaining_cross,
            )

        if score_mode == "waste":
            return (
                float(is_new_shelf),
                float(rotated),
                strip_waste,
                remaining_primary,
                remaining_cross,
            )

        return (
            float(is_new_shelf),
            float(rotated),
            shelf.offset,
            primary_pos,
            remaining_primary,
            strip_waste,
        )

    def _place_candidate(self, candidate: PlacementCandidate, instance: CutInstance) -> None:
        if candidate.is_new_shelf:
            candidate.state.shelves.append(candidate.shelf)

        cut_pos = CutPosition(
            cut_id=instance.cut_id,
            cut_name=instance.cut.name,
            x_mm=candidate.x,
            y_mm=candidate.y,
            width_mm=candidate.width,
            height_mm=candidate.height,
            rotated=candidate.rotated,
            required_edge_bands=copy.deepcopy(instance.cut.required_edge_bands),
        )
        candidate.state.layout.cuts.append(cut_pos)

        candidate.shelf.used_primary = candidate.primary_pos + candidate.primary_size
        candidate.shelf.pieces_count += 1

        self._update_layout_stats(candidate.state.layout)

    # =============== HELPERS COMPATIBILITE / PLACEMENT ===============

    def _try_place_cut(self, layout: PanelLayout, cut: Cut) -> bool:
        state = self._state_from_existing_layout(layout)
        instance = CutInstance(
            cut=cut,
            index=len(layout.cuts) + 1,
            cut_id=f"{cut.id or 'cut'}_{len(layout.cuts) + 1}",
        )
        candidate = self._find_candidate_in_state(
            state,
            instance,
            score_mode="waste",
            orientation_mode="natural",
        )
        if candidate is None:
            return False
        self._place_candidate(candidate, instance)
        return True

    def _state_from_existing_layout(self, layout: PanelLayout) -> LayoutState:
        direction = getattr(layout, "strip_direction", None) or self.HORIZONTAL
        shelves: List[Shelf] = []

        for cut in sorted(layout.cuts, key=lambda item: self._shelf_inference_sort_key(item, direction)):
            primary_pos, cross_pos = self._cut_primary_cross_pos(cut, direction)
            primary_size, cross_size = self._to_primary_cross(
                cut.width_mm,
                cut.height_mm,
                direction,
            )
            shelf = self._find_matching_shelf(shelves, cross_pos, cross_size)
            if shelf is None:
                shelf = Shelf(offset=cross_pos, size=cross_size)
                shelves.append(shelf)
            shelf.used_primary = max(shelf.used_primary, primary_pos + primary_size)
            shelf.pieces_count += 1

        return LayoutState(layout=layout, direction=direction, shelves=shelves)

    def _cut_primary_cross_pos(self, cut: CutPosition, direction: str) -> Tuple[float, float]:
        if direction == self.HORIZONTAL:
            return cut.x_mm, cut.y_mm
        return cut.y_mm, cut.x_mm

    def _find_matching_shelf(
        self,
        shelves: List[Shelf],
        offset: float,
        size: float,
    ) -> Optional[Shelf]:
        for shelf in shelves:
            if abs(shelf.offset - offset) <= self.EPSILON and size <= shelf.size + self.EPSILON:
                return shelf
        return None

    def _can_fit(self, layout: PanelLayout, cut: Cut) -> bool:
        state = self._state_from_existing_layout(layout)
        instance = CutInstance(cut=cut, index=1, cut_id=cut.id or "cut")
        return (
            self._find_candidate_in_state(
                state,
                instance,
                score_mode="waste",
                orientation_mode="natural",
            )
            is not None
        )

    def _can_fit_simple_check(
        self,
        panel_width: float,
        panel_height: float,
        cut_width: float,
        cut_height: float,
    ) -> bool:
        return cut_width <= panel_width and cut_height <= panel_height

    def _find_possible_positions(self, layout: PanelLayout, cut: Cut) -> List[Tuple[float, float, bool]]:
        state = self._state_from_existing_layout(layout)
        instance = CutInstance(cut=cut, index=1, cut_id=cut.id or "cut")
        positions: List[Tuple[float, float, bool]] = []

        for shelf in state.shelves:
            candidate = self._find_existing_shelf_candidate(
                state,
                shelf,
                instance,
                "waste",
                "natural",
            )
            if candidate is not None:
                positions.append((candidate.x, candidate.y, candidate.rotated))

        candidate = self._find_new_shelf_candidate(state, instance, "waste", "natural")
        if candidate is not None:
            positions.append((candidate.x, candidate.y, candidate.rotated))

        positions.sort(key=lambda pos: (pos[1], pos[0], pos[2]))
        return positions

    def _overlaps_existing(
        self,
        layout: PanelLayout,
        x: float,
        y: float,
        width: float,
        height: float,
    ) -> bool:
        for cut_pos in layout.cuts:
            separated = (
                x >= cut_pos.x_mm + cut_pos.width_mm + self.kerf - self.EPSILON
                or cut_pos.x_mm >= x + width + self.kerf - self.EPSILON
                or y >= cut_pos.y_mm + cut_pos.height_mm + self.kerf - self.EPSILON
                or cut_pos.y_mm >= y + height + self.kerf - self.EPSILON
            )
            if not separated:
                return True
        return False

    def _estimate_waste_after_cut(self, layout: PanelLayout, cut: Cut) -> float:
        total_area = layout.panel_width_mm * layout.panel_height_mm
        used_area = sum(item.width_mm * item.height_mm for item in layout.cuts)
        return total_area - used_area - (cut.width_mm * cut.height_mm)

    def _update_layout_stats(self, layout: PanelLayout) -> None:
        total_area = layout.panel_width_mm * layout.panel_height_mm
        used_area = sum(cut.width_mm * cut.height_mm for cut in layout.cuts)
        layout.usage_percent = (used_area / total_area) * 100 if total_area > 0 else 0
        layout.waste_mm2 = max(total_area - used_area, 0)

    # =============== SEQUENCE DE COUPE ===============

    def _build_cut_plan(self, layouts: List[PanelLayout]) -> List[CutStep]:
        return self._build_strip_steps(layouts, relative_to_piece=False)

    def _build_cut_sequence(self, layouts: List[PanelLayout]) -> List[CutStep]:
        return self._build_strip_steps(layouts, relative_to_piece=True)

    def _build_strip_steps(
        self,
        layouts: List[PanelLayout],
        relative_to_piece: bool,
    ) -> List[CutStep]:
        steps: List[CutStep] = []
        step_number = 1

        for layout_number, layout in enumerate(layouts, start=1):
            direction = getattr(layout, "strip_direction", None) or self.HORIZONTAL
            if direction not in (self.HORIZONTAL, self.VERTICAL):
                direction = self.HORIZONTAL
            shelves = self._infer_shelves(layout, direction)
            panel_primary = self._panel_primary_length(layout, direction)
            panel_cross = self._panel_cross_length(layout, direction)
            remaining_cross = panel_cross
            panel_dependency_step = None
            panel_level = 0

            for shelf in shelves:
                shelf_parent_step = panel_dependency_step
                shelf_level = panel_level
                shelf_end = shelf.offset + shelf.size
                if shelf_end < panel_cross - self.EPSILON:
                    cut_position = shelf.size if relative_to_piece else shelf_end
                    piece_cross = remaining_cross if relative_to_piece else panel_cross
                    steps.append(
                        CutStep(
                            step_number=step_number,
                            panel_index=layout_number,
                            is_longitudinal=direction == self.HORIZONTAL,
                            cut_position_mm=cut_position,
                            pieces_count=shelf.pieces_count,
                            description=self._strip_cut_description(
                                direction,
                                cut_position,
                                shelf.size,
                                relative_to_piece,
                                panel_primary,
                                piece_cross,
                            ),
                            parent_step_number=panel_dependency_step,
                            level=panel_level,
                        )
                    )
                    shelf_parent_step = step_number
                    shelf_level = panel_level + 1
                    panel_dependency_step = step_number
                    panel_level += 1
                    step_number += 1

                shelf_cuts = self._cuts_for_shelf(layout, shelf, direction)
                remaining_primary = panel_primary
                piece_dependency_step = shelf_parent_step
                piece_level = shelf_level
                for cut in sorted(
                    shelf_cuts,
                    key=lambda item: self._cut_primary_cross_pos(item, direction)[0],
                ):
                    primary_pos, _ = self._cut_primary_cross_pos(cut, direction)
                    primary_size, _ = self._to_primary_cross(
                        cut.width_mm,
                        cut.height_mm,
                        direction,
                    )
                    cut_end = primary_pos + primary_size
                    piece_cut_step = None
                    current_piece_parent = piece_dependency_step
                    current_piece_level = piece_level
                    if cut_end < panel_primary - self.EPSILON:
                        cut_position = primary_size if relative_to_piece else cut_end
                        piece_primary = remaining_primary if relative_to_piece else panel_primary
                        steps.append(
                            CutStep(
                                step_number=step_number,
                                panel_index=layout_number,
                                is_longitudinal=direction == self.VERTICAL,
                                cut_position_mm=cut_position,
                                pieces_count=1,
                                description=self._piece_cut_description(
                                    direction,
                                    shelf.offset,
                                    cut_position,
                                    relative_to_piece,
                                    piece_primary,
                                    shelf.size,
                                    cut,
                                ),
                                parent_step_number=current_piece_parent,
                                level=current_piece_level,
                            )
                        )
                        piece_cut_step = step_number
                        step_number += 1

                    _, cross_size = self._to_primary_cross(
                        cut.width_mm,
                        cut.height_mm,
                        direction,
                    )
                    trim_size = shelf.size - cross_size
                    if trim_size > self.EPSILON:
                        trim_position = (
                            cross_size
                            if relative_to_piece
                            else (
                                cut.y_mm + cut.height_mm
                                if direction == self.HORIZONTAL
                                else cut.x_mm + cut.width_mm
                            )
                        )
                        trim_parent_step = (
                            piece_cut_step
                            if piece_cut_step is not None
                            else current_piece_parent
                        )
                        trim_level = (
                            current_piece_level + 1
                            if piece_cut_step is not None
                            else current_piece_level
                        )
                        steps.append(
                            CutStep(
                                step_number=step_number,
                                panel_index=layout_number,
                                is_longitudinal=direction == self.HORIZONTAL,
                                cut_position_mm=trim_position,
                                pieces_count=1,
                                description=self._trim_cut_description(
                                    direction,
                                    cut,
                                    trim_position,
                                    relative_to_piece,
                                    primary_size,
                                    shelf.size,
                                ),
                                parent_step_number=trim_parent_step,
                                level=trim_level,
                            )
                        )
                        step_number += 1

                    if piece_cut_step is not None:
                        piece_dependency_step = piece_cut_step
                        piece_level = current_piece_level + 1
                    remaining_primary = max(remaining_primary - primary_size - self.kerf, 0)

                remaining_cross = max(remaining_cross - shelf.size - self.kerf, 0)

        return steps

    def _strip_cut_description(
        self,
        direction: str,
        position: float,
        size: float,
        relative_to_piece: bool,
        piece_primary: float,
        piece_cross: float,
    ) -> str:
        if relative_to_piece:
            dimensions = self._format_piece_dimensions(direction, piece_primary, piece_cross)
            if direction == self.HORIZONTAL:
                return (
                    f"Coupe a {position:g} mm sur le morceau {dimensions} "
                    f"pour isoler une bande de {size:g} mm"
                )
            return (
                f"Coupe a {position:g} mm sur le morceau {dimensions} "
                f"pour isoler une colonne de {size:g} mm"
            )

        if direction == self.HORIZONTAL:
            return f"Coupe pleine longueur y={position:g} mm pour isoler une bande de {size:g} mm"
        return f"Coupe pleine hauteur x={position:g} mm pour isoler une colonne de {size:g} mm"

    def _piece_cut_description(
        self,
        direction: str,
        shelf_offset: float,
        position: float,
        relative_to_piece: bool,
        piece_primary: float,
        shelf_size: float,
        cut: CutPosition,
    ) -> str:
        if relative_to_piece:
            dimensions = self._format_piece_dimensions(direction, piece_primary, shelf_size)
            target = f" pour obtenir {cut.cut_name}" if cut.cut_name else ""
            if direction == self.HORIZONTAL:
                return f"Tronconnage a {position:g} mm dans la bande {dimensions}{target}"
            return f"Tronconnage a {position:g} mm dans la colonne {dimensions}{target}"

        if direction == self.HORIZONTAL:
            return f"Tronconnage de la bande y={shelf_offset:g} mm a x={position:g} mm"
        return f"Tronconnage de la colonne x={shelf_offset:g} mm a y={position:g} mm"

    def _trim_cut_description(
        self,
        direction: str,
        cut: CutPosition,
        position: float,
        relative_to_piece: bool,
        piece_primary: float,
        shelf_size: float,
    ) -> str:
        if relative_to_piece:
            dimensions = self._format_piece_dimensions(direction, piece_primary, shelf_size)
            if direction == self.HORIZONTAL:
                return (
                    f"Recoupe de {cut.cut_name} a {position:g} mm sur le morceau {dimensions} "
                    f"pour obtenir {cut.height_mm:g} mm"
                )
            return (
                f"Recoupe de {cut.cut_name} a {position:g} mm sur le morceau {dimensions} "
                f"pour obtenir {cut.width_mm:g} mm"
            )

        if direction == self.HORIZONTAL:
            return (
                f"Recoupe de {cut.cut_name} a y={position:g} mm "
                f"pour obtenir {cut.height_mm:g} mm"
            )
        return (
            f"Recoupe de {cut.cut_name} a x={position:g} mm "
            f"pour obtenir {cut.width_mm:g} mm"
        )

    def _format_piece_dimensions(self, direction: str, primary: float, cross: float) -> str:
        if direction == self.HORIZONTAL:
            width, height = primary, cross
        else:
            width, height = cross, primary
        return f"{width:g}x{height:g}"

    def _cuts_for_shelf(
        self,
        layout: PanelLayout,
        shelf: Shelf,
        direction: str,
    ) -> List[CutPosition]:
        cuts: List[CutPosition] = []
        for cut in layout.cuts:
            _, cross_pos = self._cut_primary_cross_pos(cut, direction)
            _, cross_size = self._to_primary_cross(cut.width_mm, cut.height_mm, direction)
            if abs(cross_pos - shelf.offset) <= self.EPSILON and cross_size <= shelf.size + self.EPSILON:
                cuts.append(cut)
        return cuts

    def _infer_shelves(self, layout: PanelLayout, direction: Optional[str] = None) -> List[Shelf]:
        direction = direction or getattr(layout, "strip_direction", None) or self.HORIZONTAL
        shelves: List[Shelf] = []
        for cut in sorted(layout.cuts, key=lambda item: self._shelf_inference_sort_key(item, direction)):
            primary_pos, cross_pos = self._cut_primary_cross_pos(cut, direction)
            primary_size, cross_size = self._to_primary_cross(cut.width_mm, cut.height_mm, direction)
            shelf = self._find_matching_shelf(shelves, cross_pos, cross_size)
            if shelf is None:
                shelf = Shelf(offset=cross_pos, size=cross_size)
                shelves.append(shelf)
            shelf.used_primary = max(shelf.used_primary, primary_pos + primary_size)
            shelf.pieces_count += 1
        return sorted(shelves, key=lambda item: item.offset)

    def _shelf_inference_sort_key(self, cut: CutPosition, direction: str) -> Tuple[float, float, float]:
        primary_pos, cross_pos = self._cut_primary_cross_pos(cut, direction)
        _, cross_size = self._to_primary_cross(cut.width_mm, cut.height_mm, direction)
        return cross_pos, -cross_size, primary_pos

    # =============== SCORING ===============

    def _score_result(self, result: OptimizationResult, preferred_score: str) -> float:
        total_area = sum(layout.panel_width_mm * layout.panel_height_mm for layout in result.layouts)
        largest_offcut_ratio = (
            self._largest_reusable_offcut_area(result.layouts) / total_area
            if total_area > 0
            else 0
        )

        if preferred_score == "cuts":
            return (
                -result.panels_needed * 10000
                - result.total_cuts_count * 100
                - result.total_waste_percent
                + largest_offcut_ratio * 150
            )

        if preferred_score == "waste":
            return (
                -result.panels_needed * 10000
                - result.total_waste_percent * 100
                + largest_offcut_ratio * 500
                - result.total_cuts_count
            )

        return (
            -result.panels_needed * 10000
            - result.total_waste_percent * 40
            - result.total_cuts_count * 12
            + largest_offcut_ratio * 500
        )

    def _score_balanced(self, result: OptimizationResult) -> float:
        return self._score_result(result, preferred_score="balanced")

    def _filter_equivalent_solutions(
        self,
        solutions: List[OptimizationResult],
    ) -> List[OptimizationResult]:
        filtered: List[OptimizationResult] = []
        seen = set()

        for result in solutions:
            signature = self._solution_equivalence_signature(result)
            if signature in seen:
                continue
            seen.add(signature)
            filtered.append(result)

        return filtered

    def _solution_equivalence_signature(self, result: OptimizationResult) -> Tuple:
        panel_signature = tuple(
            sorted(
                (
                    round(layout.panel_width_mm, 3),
                    round(layout.panel_height_mm, 3),
                )
                for layout in result.layouts
            )
        )
        offcut_profile = self._significant_offcut_profile(result.layouts)

        return (
            result.panels_needed,
            round(result.total_waste_mm2, 3),
            result.total_cuts_count,
            panel_signature,
            offcut_profile,
        )

    def _significant_offcut_profile(self, layouts: List[PanelLayout]) -> Tuple[Tuple[float, float], ...]:
        total_area = sum(layout.panel_width_mm * layout.panel_height_mm for layout in layouts)
        area_threshold = total_area * 0.05
        size_threshold = max(self.minimum_cut, 1)
        offcuts: List[Tuple[float, float, float]] = []

        def keep(width: float, height: float) -> None:
            if width <= self.EPSILON or height <= self.EPSILON:
                return
            if min(width, height) + self.EPSILON < size_threshold:
                return
            area = width * height
            if area + self.EPSILON < area_threshold:
                return
            offcuts.append((area, min(width, height), max(width, height)))

        for layout in layouts:
            if layout.offcuts:
                for offcut in layout.offcuts:
                    keep(
                        offcut.get("width_mm", 0),
                        offcut.get("height_mm", 0),
                    )
                continue

            direction = getattr(layout, "strip_direction", None) or self.HORIZONTAL
            shelves = self._infer_shelves(layout, direction)
            panel_primary = self._panel_primary_length(layout, direction)
            panel_cross = self._panel_cross_length(layout, direction)

            if not shelves:
                keep(panel_primary, panel_cross)
                continue

            used_cross = max(shelf.offset + shelf.size for shelf in shelves)
            cross_remainder = max(panel_cross - used_cross, 0)
            keep(panel_primary, cross_remainder)

            for shelf in shelves:
                keep(max(panel_primary - shelf.used_primary, 0), shelf.size)

        if not offcuts:
            return tuple()

        _area, width, height = max(offcuts, key=lambda item: item[0])
        return (
            (
                self._round_equivalence_dimension(width),
                self._round_equivalence_dimension(height),
            ),
        )

    def _round_equivalence_dimension(self, value: float) -> float:
        return round(value / 50) * 50

    def _largest_reusable_offcut_area(self, layouts: List[PanelLayout]) -> float:
        largest = 0.0

        for layout in layouts:
            if layout.offcuts:
                largest = max(
                    largest,
                    max(offcut.get("area_mm2", 0) for offcut in layout.offcuts),
                )
                continue

            direction = getattr(layout, "strip_direction", None) or self.HORIZONTAL
            shelves = self._infer_shelves(layout, direction)
            panel_primary = self._panel_primary_length(layout, direction)
            panel_cross = self._panel_cross_length(layout, direction)

            if not shelves:
                largest = max(largest, panel_primary * panel_cross)
                continue

            used_cross = max(shelf.offset + shelf.size for shelf in shelves)
            largest = max(largest, max(panel_cross - used_cross, 0) * panel_primary)

            for shelf in shelves:
                largest = max(
                    largest,
                    max(panel_primary - shelf.used_primary, 0) * shelf.size,
                )

        return largest

    def _calculate_time(self, cuts_count: int) -> float:
        return 10 + (cuts_count * 2)

    def _attach_inferred_offcuts(self, layout: PanelLayout) -> None:
        if layout.offcuts:
            return

        direction = getattr(layout, "strip_direction", None) or self.HORIZONTAL
        if direction not in (self.HORIZONTAL, self.VERTICAL):
            return

        shelves = self._infer_shelves(layout, direction)
        if not shelves:
            return

        panel_primary = self._panel_primary_length(layout, direction)
        panel_cross = self._panel_cross_length(layout, direction)

        def add_offcut(primary_pos: float, cross_pos: float, primary_size: float, cross_size: float) -> None:
            if primary_size <= self.EPSILON or cross_size <= self.EPSILON:
                return
            if direction == self.HORIZONTAL:
                x, y = primary_pos, cross_pos
                width, height = primary_size, cross_size
            else:
                x, y = cross_pos, primary_pos
                width, height = cross_size, primary_size
            layout.offcuts.append(
                {
                    "x_mm": x,
                    "y_mm": y,
                    "width_mm": width,
                    "height_mm": height,
                    "area_mm2": width * height,
                }
            )

        for shelf in shelves:
            if shelf.used_primary < panel_primary - self.EPSILON:
                start = shelf.used_primary + self.kerf
                add_offcut(
                    start,
                    shelf.offset,
                    panel_primary - start,
                    shelf.size,
                )

            for cut in self._cuts_for_shelf(layout, shelf, direction):
                primary_pos, cross_pos = self._cut_primary_cross_pos(cut, direction)
                primary_size, cross_size = self._to_primary_cross(
                    cut.width_mm,
                    cut.height_mm,
                    direction,
                )
                trim_start = cross_pos + cross_size + self.kerf
                trim_size = shelf.offset + shelf.size - trim_start
                add_offcut(primary_pos, trim_start, primary_size, trim_size)

        used_cross = max(shelf.offset + shelf.size for shelf in shelves)
        if used_cross < panel_cross - self.EPSILON:
            start = used_cross + self.kerf
            add_offcut(0, start, panel_primary, panel_cross - start)

    # =============== BUILD RESULT ===============

    def _build_result(
        self,
        layouts: List[PanelLayout],
        cut_sequence_override: Optional[List[CutStep]] = None,
        cut_plan_override: Optional[List[CutStep]] = None,
    ) -> OptimizationResult:
        for layout in layouts:
            self._update_layout_stats(layout)
            self._attach_inferred_offcuts(layout)

        if cut_plan_override is None:
            cut_plan = self._build_cut_plan(layouts)
        else:
            cut_plan = copy.deepcopy(cut_plan_override)
            for index, step in enumerate(cut_plan, start=1):
                step.step_number = index

        if cut_sequence_override is None:
            cut_sequence = self._build_cut_sequence(layouts)
        else:
            cut_sequence = copy.deepcopy(cut_sequence_override)
            for index, step in enumerate(cut_sequence, start=1):
                step.step_number = index

        total_panels = len(layouts)
        total_waste = sum(layout.waste_mm2 for layout in layouts)
        total_area = sum(layout.panel_width_mm * layout.panel_height_mm for layout in layouts)
        waste_percent = (total_waste / total_area * 100) if total_area > 0 else 0
        total_cuts = len(cut_sequence)
        estimated_time = self._calculate_time(total_cuts)
        total_cost = sum(self.panels[layout.panel_index].price_per_panel for layout in layouts)

        return OptimizationResult(
            project_name=self.request.project_name,
            strategy_used=self.strategy,
            panels_needed=total_panels,
            total_waste_mm2=total_waste,
            total_waste_percent=waste_percent,
            total_cuts_count=total_cuts,
            estimated_time_minutes=estimated_time,
            total_cost=total_cost,
            layouts=layouts,
            cut_plan=cut_plan,
            cut_sequence=cut_sequence,
            timestamp=datetime.now().isoformat(),
        )

    def _layout_signature(
        self,
        layouts: List[PanelLayout],
    ) -> Tuple[Tuple[str, Tuple[Tuple[float, ...], ...], Tuple[Tuple[float, ...], ...]], ...]:
        signature = []
        for layout in layouts:
            cuts = tuple(
                sorted(
                    (
                        round(cut.x_mm, 3),
                        round(cut.y_mm, 3),
                        round(cut.width_mm, 3),
                        round(cut.height_mm, 3),
                    )
                    for cut in layout.cuts
                )
            )
            offcuts = tuple(
                sorted(
                    (
                        round(offcut.get("x_mm", 0), 3),
                        round(offcut.get("y_mm", 0), 3),
                        round(offcut.get("width_mm", 0), 3),
                        round(offcut.get("height_mm", 0), 3),
                    )
                    for offcut in (layout.offcuts or [])
                )
            )
            signature.append((
                getattr(layout, "strip_direction", None) or self.HORIZONTAL,
                cuts,
                offcuts,
            ))
        return tuple(signature)
