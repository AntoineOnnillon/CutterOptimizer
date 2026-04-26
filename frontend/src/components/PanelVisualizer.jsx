import React from 'react';

function PanelVisualizer({ layout }) {
    if (!layout) return null;

    // Constantes pour la visualisation
    const CANVAS_WIDTH = 800;
    const CANVAS_HEIGHT = 600;
    const PADDING = 40;
    const SCALE_X = (CANVAS_WIDTH - PADDING * 2) / layout.panel_width_mm;
    const SCALE_Y = (CANVAS_HEIGHT - PADDING * 2) / layout.panel_height_mm;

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

    // Convertir coordonnées
    const toCanvasX = (mm) => PADDING + mm * SCALE_X;
    const toCanvasY = (mm) => PADDING + mm * SCALE_Y;
    const toCanvasW = (mm) => mm * SCALE_X;
    const toCanvasH = (mm) => mm * SCALE_Y;

    return (
        <div className="flex flex-col items-center">
            <svg
                width={CANVAS_WIDTH}
                height={CANVAS_HEIGHT}
                className="border-2 border-gray-400 bg-gray-50"
            >
                {/* Fond panneau */}
                <rect
                    x={PADDING}
                    y={PADDING}
                    width={toCanvasW(layout.panel_width_mm)}
                    height={toCanvasH(layout.panel_height_mm)}
                    fill="#D4AF37"
                    fillOpacity="0.3"
                    stroke="#8B7500"
                    strokeWidth="2"
                />

                {/* Découpes */}
                {layout.cuts.map((cut, index) => (
                    <g key={cut.cut_id}>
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
                    </g>
                ))}

                {/* Grille/Références */}
                {/* Marques horizontales */}
                {[0, layout.panel_width_mm / 2, layout.panel_width_mm].map((x, idx) => (
                    <g key={`h-${idx}`}>
                        <line
                            x1={toCanvasX(x)}
                            y1={PADDING - 5}
                            x2={toCanvasX(x)}
                            y2={PADDING}
                            stroke="#666"
                            strokeWidth="1"
                        />
                        <text
                            x={toCanvasX(x)}
                            y={PADDING - 15}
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
                            x1={PADDING - 5}
                            y1={toCanvasY(y)}
                            x2={PADDING}
                            y2={toCanvasY(y)}
                            stroke="#666"
                            strokeWidth="1"
                        />
                        <text
                            x={PADDING - 20}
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
