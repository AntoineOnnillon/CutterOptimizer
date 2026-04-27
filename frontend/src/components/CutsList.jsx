import React from 'react';

function CutsList({ layout }) {
    if (!layout || !layout.cuts || layout.cuts.length === 0) {
        return <p className="text-gray-600">Aucune découpe sur ce panneau</p>;
    }

    const edgeLabels = {
        top: 'H',
        right: 'D',
        bottom: 'B',
        left: 'G',
    };

    const formatEdgeBands = (edgeBands = {}) => (
        Object.entries(edgeLabels)
            .map(([side, label]) => {
                const value = edgeBands?.[side];
                return value ? `${label}: ${value}` : null;
            })
            .filter(Boolean)
            .join(', ')
    );

    return (
        <div className="overflow-x-auto">
            <table className="w-full text-sm">
                <thead className="bg-gray-100">
                    <tr>
                        <th className="px-4 py-2 text-left font-semibold text-gray-700">Nom</th>
                        <th className="px-4 py-2 text-left font-semibold text-gray-700">Largeur (mm)</th>
                        <th className="px-4 py-2 text-left font-semibold text-gray-700">Hauteur (mm)</th>
                        <th className="px-4 py-2 text-left font-semibold text-gray-700">Position X (mm)</th>
                        <th className="px-4 py-2 text-left font-semibold text-gray-700">Position Y (mm)</th>
                        <th className="px-4 py-2 text-left font-semibold text-gray-700">Chants requis</th>
                        <th className="px-4 py-2 text-center font-semibold text-gray-700">Rotation</th>
                    </tr>
                </thead>
                <tbody>
                    {layout.cuts.map((cut, index) => (
                        <tr
                            key={cut.cut_id}
                            className={index % 2 === 0 ? 'bg-gray-50' : 'bg-white'}
                        >
                            <td className="px-4 py-2 text-gray-800 font-medium">{cut.cut_name}</td>
                            <td className="px-4 py-2 text-gray-700">{cut.width_mm.toFixed(1)}</td>
                            <td className="px-4 py-2 text-gray-700">{cut.height_mm.toFixed(1)}</td>
                            <td className="px-4 py-2 text-gray-700">{cut.x_mm.toFixed(1)}</td>
                            <td className="px-4 py-2 text-gray-700">{cut.y_mm.toFixed(1)}</td>
                            <td className="px-4 py-2 text-gray-700">
                                {formatEdgeBands(cut.required_edge_bands) || (
                                    <span className="text-gray-400">—</span>
                                )}
                            </td>
                            <td className="px-4 py-2 text-center">
                                {cut.rotated ? (
                                    <span className="inline-block px-2 py-1 bg-yellow-100 text-yellow-800 text-xs rounded">
                                        90°
                                    </span>
                                ) : (
                                    <span className="text-gray-400">—</span>
                                )}
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
}

export default CutsList;
