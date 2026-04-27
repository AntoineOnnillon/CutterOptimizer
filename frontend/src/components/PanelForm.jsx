import React from 'react';

function PanelForm({ panel, onUpdate }) {
    const edgeSides = [
        { key: 'top', label: 'Haut' },
        { key: 'right', label: 'Droite' },
        { key: 'bottom', label: 'Bas' },
        { key: 'left', label: 'Gauche' },
    ];
    const edgeBands = panel.edge_bands || {};

    const handleChange = (field, value) => {
        onUpdate({
            ...panel,
            [field]: field === 'quantity' ? parseInt(value) : parseFloat(value) || value,
        });
    };

    const handleEdgeBandChange = (side, value) => {
        onUpdate({
            ...panel,
            edge_bands: {
                ...edgeBands,
                [side]: value,
            },
        });
    };

    return (
        <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Nom du panneau
                    </label>
                    <input
                        type="text"
                        value={panel.name}
                        onChange={(e) => handleChange('name', e.target.value)}
                        className="input-field"
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Quantité en stock
                    </label>
                    <input
                        type="number"
                        value={panel.quantity}
                        onChange={(e) => handleChange('quantity', e.target.value)}
                        min={1}
                        className="input-field"
                    />
                </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Largeur (mm)
                    </label>
                    <input
                        type="number"
                        value={panel.width_mm}
                        onChange={(e) => handleChange('width_mm', e.target.value)}
                        className="input-field"
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Hauteur (mm)
                    </label>
                    <input
                        type="number"
                        value={panel.height_mm}
                        onChange={(e) => handleChange('height_mm', e.target.value)}
                        className="input-field"
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Épaisseur (mm)
                    </label>
                    <input
                        type="number"
                        value={panel.thickness_mm}
                        onChange={(e) => handleChange('thickness_mm', e.target.value)}
                        className="input-field"
                    />
                </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Fil du bois
                    </label>
                    <select
                        value={panel.grain_direction}
                        onChange={(e) => handleChange('grain_direction', e.target.value)}
                        className="input-field"
                    >
                        <option value="horizontal">Horizontal</option>
                        <option value="vertical">Vertical</option>
                        <option value="any">Indifférent</option>
                    </select>
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Prix par panneau (€)
                    </label>
                    <input
                        type="number"
                        value={panel.price_per_panel}
                        onChange={(e) => handleChange('price_per_panel', e.target.value)}
                        step={0.01}
                        className="input-field"
                    />
                </div>
            </div>

            <div>
                <h3 className="text-sm font-semibold text-gray-700 mb-2">Chants existants du panneau</h3>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                    {edgeSides.map((side) => (
                        <div key={side.key}>
                            <label className="block text-xs font-medium text-gray-600 mb-1">
                                {side.label}
                            </label>
                            <input
                                type="text"
                                value={edgeBands[side.key] || ''}
                                onChange={(e) => handleEdgeBandChange(side.key, e.target.value)}
                                className="input-field"
                                placeholder="Nom du chant"
                            />
                        </div>
                    ))}
                </div>
            </div>

            <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                    Notes
                </label>
                <textarea
                    value={panel.notes || ''}
                    onChange={(e) => handleChange('notes', e.target.value)}
                    className="input-field"
                    rows={2}
                    placeholder="MDF 18mm, bonne qualité..."
                />
            </div>
        </div>
    );
}

export default PanelForm;
