import React from 'react';

function PanelVisualizer({ layout, printMode = false }) {
    if (!layout) return null;

    // Constantes pour la visualisation
    const BASE_CANVAS_WIDTH = printMode ? 1000 : 800;
    const BASE_CANVAS_HEIGHT = 600;
    const PADDING = printMode ? 28 : 40;
    const MAX_PANEL_WIDTH = BASE_CANVAS_WIDTH - PADDING * 2;
    const MAX_PANEL_HEIGHT = printMode ? 620 : BASE_CANVAS_HEIGHT - PADDING * 2;
    const SCALE = Math.min(
        MAX_PANEL_WIDTH / layout.panel_width_mm,
        MAX_PANEL_HEIGHT / layout.panel_height_mm
    );
    const PANEL_DRAW_WIDTH = layout.panel_width_mm * SCALE;
    const PANEL_DRAW_HEIGHT = layout.panel_height_mm * SCALE;
    const CANVAS_WIDTH = printMode
        ? Math.ceil(PANEL_DRAW_WIDTH + PADDING * 2)
        : BASE_CANVAS_WIDTH;
    const CANVAS_HEIGHT = printMode
        ? Math.ceil(PANEL_DRAW_HEIGHT + PADDING * 2)
        : BASE_CANVAS_HEIGHT;
    const ORIGIN_X = printMode ? PADDING : (CANVAS_WIDTH - PANEL_DRAW_WIDTH) / 2;
    const ORIGIN_Y = printMode ? PADDING : (CANVAS_HEIGHT - PANEL_DRAW_HEIGHT) / 2;

    // Couleurs pour les découpes
    const colors = [
        '#FF6B6B',
        '#4ECDC4',
        '#45B7D1',
        '#FFA07A',
        '#98D8C8',
        '#F7DC6F',
        '#BB8FCE',
        '#85C1E2',
    ];

    const getColorForCut = (index) => colors[index % colors.length];
    const stripDirection = layout.strip_direction || 'horizontal';
    const isGuillotine = stripDirection === 'guillotine';
    const offcuts = layout.offcuts || [];
    const sortedOffcuts = [...offcuts].sort(
        (a, b) => (b.area_mm2 || 0) - (a.area_mm2 || 0)
    );
    const panelEdgeBands = layout.edge_bands || {};
    const panelEdgeBandEntries = [
        { side: 'top', label: 'H', value: panelEdgeBands.top },
        { side: 'right', label: 'D', value: panelEdgeBands.right },
        { side: 'bottom', label: 'B', value: panelEdgeBands.bottom },
        { side: 'left', label: 'G', value: panelEdgeBands.left },
    ].filter((edge) => edge.value);
    const largestOffcut = sortedOffcuts.reduce((largest, offcut) => {
        if (!largest || (offcut.area_mm2 || 0) > (largest.area_mm2 || 0)) {
            return offcut;
        }
        return largest;
    }, null);
    const formatMm = (value) => Number(value || 0).toFixed(0);

    const shelves = isGuillotine
        ? []
        : Array.from(
            layout.cuts
                .reduce((map, cut) => {
                    const key = stripDirection === 'vertical'
                        ? cut.x_mm.toFixed(3)
                        : cut.y_mm.toFixed(3);
                    const shelf = map.get(key) || {
                        offset: stripDirection === 'vertical' ? cut.x_mm : cut.y_mm,
                        size: 0,
                        pieceEdges: new Set(),
                    };
                    shelf.size = Math.max(
                        shelf.size,
                        stripDirection === 'vertical' ? cut.width_mm : cut.height_mm
                    );
                    shelf.pieceEdges.add(
                        (
                            stripDirection === 'vertical'
                                ? cut.y_mm + cut.height_mm
                                : cut.x_mm + cut.width_mm
                        ).toFixed(3)
                    );
                    map.set(key, shelf);
                    return map;
                }, new Map())
                .values()
        ).sort((a, b) => a.offset - b.offset);

    // Convertir coordonnées
    const toCanvasX = (mm) => ORIGIN_X + mm * SCALE;
    const toCanvasY = (mm) => ORIGIN_Y + mm * SCALE;
    const toCanvasW = (mm) => mm * SCALE;
    const toCanvasH = (mm) => mm * SCALE;
    const canShowLabel = (widthMm, heightMm, minWidth = 44, minHeight = 24) => (
        toCanvasW(widthMm) >= minWidth && toCanvasH(heightMm) >= minHeight
    );

    return (
        <div className={`flex flex-col items-center ${printMode ? 'print-panel-visualizer' : ''}`}>
            <svg
                width={CANVAS_WIDTH}
                height={CANVAS_HEIGHT}
                viewBox={`0 0 ${CANVAS_WIDTH} ${CANVAS_HEIGHT}`}
                preserveAspectRatio="xMidYMid meet"
                className="border-2 border-gray-400 bg-gray-50"
            >
                {/* Fond panneau */}
                <rect
                    x={ORIGIN_X}
                    y={ORIGIN_Y}
                    width={toCanvasW(layout.panel_width_mm)}
                    height={toCanvasH(layout.panel_height_mm)}
                    fill="#D4AF37"
                    fillOpacity="0.3"
                    stroke="#8B7500"
                    strokeWidth="2"
                />

                {/* Chants existants du panneau */}
                {panelEdgeBandEntries.map((edge) => {
                    if (edge.side === 'top') {
                        return (
                            <g key={`panel-edge-${edge.side}`}>
                                <line
                                    x1={toCanvasX(0)}
                                    y1={toCanvasY(0)}
                                    x2={toCanvasX(layout.panel_width_mm)}
                                    y2={toCanvasY(0)}
                                    stroke="#2563EB"
                                    strokeWidth="4"
                                />
                                <text
                                    x={toCanvasX(layout.panel_width_mm / 2)}
                                    y={ORIGIN_Y - 6}
                                    textAnchor="middle"
                                    fontSize="11"
                                    fontWeight="600"
                                    fill="#1D4ED8"
                                >
                                    {edge.label}: {edge.value}
                                </text>
                            </g>
                        );
                    }
                    if (edge.side === 'right') {
                        return (
                            <g key={`panel-edge-${edge.side}`}>
                                <line
                                    x1={toCanvasX(layout.panel_width_mm)}
                                    y1={toCanvasY(0)}
                                    x2={toCanvasX(layout.panel_width_mm)}
                                    y2={toCanvasY(layout.panel_height_mm)}
                                    stroke="#2563EB"
                                    strokeWidth="4"
                                />
                                <text
                                    x={toCanvasX(layout.panel_width_mm) + 8}
                                    y={toCanvasY(layout.panel_height_mm / 2)}
                                    textAnchor="start"
                                    fontSize="11"
                                    fontWeight="600"
                                    fill="#1D4ED8"
                                >
                                    {edge.label}: {edge.value}
                                </text>
                            </g>
                        );
                    }
                    if (edge.side === 'bottom') {
                        return (
                            <g key={`panel-edge-${edge.side}`}>
                                <line
                                    x1={toCanvasX(0)}
                                    y1={toCanvasY(layout.panel_height_mm)}
                                    x2={toCanvasX(layout.panel_width_mm)}
                                    y2={toCanvasY(layout.panel_height_mm)}
                                    stroke="#2563EB"
                                    strokeWidth="4"
                                />
                                <text
                                    x={toCanvasX(layout.panel_width_mm / 2)}
                                    y={toCanvasY(layout.panel_height_mm) + 16}
                                    textAnchor="middle"
                                    fontSize="11"
                                    fontWeight="600"
                                    fill="#1D4ED8"
                                >
                                    {edge.label}: {edge.value}
                                </text>
                            </g>
                        );
                    }
                    return (
                        <g key={`panel-edge-${edge.side}`}>
                            <line
                                x1={toCanvasX(0)}
                                y1={toCanvasY(0)}
                                x2={toCanvasX(0)}
                                y2={toCanvasY(layout.panel_height_mm)}
                                stroke="#2563EB"
                                strokeWidth="4"
                            />
                            <text
                                x={ORIGIN_X - 8}
                                y={toCanvasY(layout.panel_height_mm / 2)}
                                textAnchor="end"
                                fontSize="11"
                                fontWeight="600"
                                fill="#1D4ED8"
                            >
                                {edge.label}: {edge.value}
                            </text>
                        </g>
                    );
                })}

                {/* Chutes réelles */}
                {offcuts.map((offcut, index) => (
                    <g key={`offcut-${index}-${offcut.x_mm}-${offcut.y_mm}`}>
                        <title>
                            Chute {formatMm(offcut.width_mm)}×{formatMm(offcut.height_mm)} mm
                        </title>
                        <rect
                            x={toCanvasX(offcut.x_mm)}
                            y={toCanvasY(offcut.y_mm)}
                            width={toCanvasW(offcut.width_mm)}
                            height={toCanvasH(offcut.height_mm)}
                            fill="#E5E7EB"
                            fillOpacity="0.75"
                            stroke="#6B7280"
                            strokeWidth="1.5"
                            strokeDasharray="6 4"
                        />
                        {canShowLabel(offcut.width_mm, offcut.height_mm, 70, 26) && (
                            <text
                                x={toCanvasX(offcut.x_mm) + toCanvasW(offcut.width_mm) / 2}
                                y={toCanvasY(offcut.y_mm) + toCanvasH(offcut.height_mm) / 2}
                                textAnchor="middle"
                                dominantBaseline="middle"
                                fontSize="11"
                                fontWeight="600"
                                fill="#374151"
                                pointerEvents="none"
                            >
                                {formatMm(offcut.width_mm)}×{formatMm(offcut.height_mm)}
                            </text>
                        )}
                    </g>
                ))}

                {/* Découpes */}
                {layout.cuts.map((cut, index) => (
                    <g key={`${cut.cut_id}-${index}`}>
                        <title>
                            {cut.cut_name} {formatMm(cut.width_mm)}×{formatMm(cut.height_mm)} mm
                        </title>
                        <rect
                            x={toCanvasX(cut.x_mm)}
                            y={toCanvasY(cut.y_mm)}
                            width={toCanvasW(cut.width_mm)}
                            height={toCanvasH(cut.height_mm)}
                            fill={getColorForCut(index)}
                            fillOpacity="0.7"
                            stroke="#333"
                            strokeWidth="2"
                        />
                        {canShowLabel(cut.width_mm, cut.height_mm) && (
                            <text
                                x={toCanvasX(cut.x_mm) + toCanvasW(cut.width_mm) / 2}
                                y={toCanvasY(cut.y_mm) + toCanvasH(cut.height_mm) / 2}
                                textAnchor="middle"
                                dominantBaseline="middle"
                                fontSize="12"
                                fontWeight="bold"
                                fill="white"
                                textShadow="0 0 3px black"
                                pointerEvents="none"
                            >
                                {cut.cut_name}
                            </text>
                        )}
                    </g>
                ))}

                {/* Lignes de coupe guillotine */}
                {shelves.map((shelf, shelfIndex) => {
                    const shelfEnd = shelf.offset + shelf.size;
                    return (
                        <g key={`shelf-${shelfIndex}`}>
                            {stripDirection === 'vertical' ? (
                                shelfEnd < layout.panel_width_mm && (
                                    <line
                                        x1={toCanvasX(shelfEnd)}
                                        y1={toCanvasY(0)}
                                        x2={toCanvasX(shelfEnd)}
                                        y2={toCanvasY(layout.panel_height_mm)}
                                        stroke="#111827"
                                        strokeWidth="2"
                                        strokeDasharray="8 5"
                                    />
                                )
                            ) : (
                                shelfEnd < layout.panel_height_mm && (
                                    <line
                                        x1={toCanvasX(0)}
                                        y1={toCanvasY(shelfEnd)}
                                        x2={toCanvasX(layout.panel_width_mm)}
                                        y2={toCanvasY(shelfEnd)}
                                        stroke="#111827"
                                        strokeWidth="2"
                                        strokeDasharray="8 5"
                                    />
                                )
                            )}
                            {Array.from(shelf.pieceEdges).map((pieceEdge) => {
                                const edge = Number(pieceEdge);
                                if (
                                    stripDirection === 'vertical'
                                        ? edge >= layout.panel_height_mm
                                        : edge >= layout.panel_width_mm
                                ) {
                                    return null;
                                }

                                return (
                                    stripDirection === 'vertical' ? (
                                        <line
                                            key={`cross-${shelfIndex}-${pieceEdge}`}
                                            x1={toCanvasX(shelf.offset)}
                                            y1={toCanvasY(edge)}
                                            x2={toCanvasX(shelfEnd)}
                                            y2={toCanvasY(edge)}
                                            stroke="#111827"
                                            strokeWidth="1.5"
                                            strokeDasharray="5 4"
                                        />
                                    ) : (
                                        <line
                                            key={`cross-${shelfIndex}-${pieceEdge}`}
                                            x1={toCanvasX(edge)}
                                            y1={toCanvasY(shelf.offset)}
                                            x2={toCanvasX(edge)}
                                            y2={toCanvasY(shelfEnd)}
                                            stroke="#111827"
                                            strokeWidth="1.5"
                                            strokeDasharray="5 4"
                                        />
                                    )
                                );
                            })}
                        </g>
                    );
                })}

                {/* Grille/Références */}
                {/* Marques horizontales */}
                {[0, layout.panel_width_mm / 2, layout.panel_width_mm].map((x, idx) => (
                    <g key={`h-${idx}`}>
                        <line
                            x1={toCanvasX(x)}
                            y1={ORIGIN_Y - 5}
                            x2={toCanvasX(x)}
                            y2={ORIGIN_Y}
                            stroke="#666"
                            strokeWidth="1"
                        />
                        <text
                            x={toCanvasX(x)}
                            y={ORIGIN_Y - 15}
                            textAnchor="middle"
                            fontSize="10"
                            fill="#666"
                        >
                            {x.toFixed(0)}
                        </text>
                    </g>
                ))}

                {/* Marques verticales */}
                {[0, layout.panel_height_mm / 2, layout.panel_height_mm].map((y, idx) => (
                    <g key={`v-${idx}`}>
                        <line
                            x1={ORIGIN_X - 5}
                            y1={toCanvasY(y)}
                            x2={ORIGIN_X}
                            y2={toCanvasY(y)}
                            stroke="#666"
                            strokeWidth="1"
                        />
                        <text
                            x={ORIGIN_X - 20}
                            y={toCanvasY(y) + 4}
                            textAnchor="end"
                            fontSize="10"
                            fill="#666"
                        >
                            {y.toFixed(0)}
                        </text>
                    </g>
                ))}
            </svg>

            {/* Légende */}
            <div className="mt-4 w-full">
                <p className="text-sm text-gray-600 mb-2">
                    Panneau: {layout.panel_width_mm} × {layout.panel_height_mm} mm | Utilisation:{' '}
                    {layout.usage_percent.toFixed(1)}% | Chutes: {(layout.waste_mm2 / 1000000).toFixed(2)} m²
                </p>
                {largestOffcut && (
                    <p className="text-sm text-gray-600 mb-2">
                        Plus grande chute: {formatMm(largestOffcut.width_mm)} ×{' '}
                        {formatMm(largestOffcut.height_mm)} mm
                    </p>
                )}
                {sortedOffcuts.length > 0 && (
                    <div className="mb-3">
                        <p className="text-sm font-semibold text-gray-700 mb-1">Chutes détaillées</p>
                        <div className="flex flex-wrap gap-2">
                            {sortedOffcuts.slice(0, 10).map((offcut, index) => (
                                <span
                                    key={`offcut-label-${index}-${offcut.x_mm}-${offcut.y_mm}`}
                                    className="text-xs text-gray-700 bg-gray-100 border border-gray-300 rounded px-2 py-1"
                                >
                                    {formatMm(offcut.width_mm)}×{formatMm(offcut.height_mm)}
                                </span>
                            ))}
                            {sortedOffcuts.length > 10 && (
                                <span className="text-xs text-gray-500 py-1">
                                    +{sortedOffcuts.length - 10} autre(s)
                                </span>
                            )}
                        </div>
                    </div>
                )}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                    {layout.cuts.map((cut, index) => (
                        <div key={cut.cut_id} className="flex items-center gap-2">
                            <div
                                className="w-4 h-4 rounded"
                                style={{ backgroundColor: getColorForCut(index) }}
                            />
                            <span className="text-xs text-gray-700 truncate">
                                {cut.cut_name} ({cut.width_mm}×{cut.height_mm})
                            </span>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}

export default PanelVisualizer;
