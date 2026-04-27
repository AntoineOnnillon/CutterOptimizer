import React from 'react';

function CutForm({ cut, onUpdate, edgeBandOptions = [] }) {
    const edgeSides = [
        { key: 'top', label: 'Haut' },
        { key: 'right', label: 'Droite' },
        { key: 'bottom', label: 'Bas' },
        { key: 'left', label: 'Gauche' },
    ];
    const requiredEdgeBands = cut.required_edge_bands || {};
    const getOptionsForSide = (side) => {
        const currentValue = requiredEdgeBands[side];
        if (currentValue && !edgeBandOptions.includes(currentValue)) {
            return [...edgeBandOptions, currentValue];
        }
        return edgeBandOptions;
    };

    const handleChange = (field, value) => {
        onUpdate({
            ...cut,
            [field]:
                field === 'quantity' ? parseInt(value) :
                    parseFloat(value) || value,
        });
    };

    const handleRequiredEdgeBandChange = (side, value) => {
        onUpdate({
            ...cut,
            required_edge_bands: {
                ...requiredEdgeBands,
                [side]: value,
            },
        });
    };

    return (
        <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Nom de la découpe
                    </label>
                    <input
                        type="text"
                        value={cut.name}
                        onChange={(e) => handleChange('name', e.target.value)}
                        className="input-field"
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Quantité
                    </label>
                    <input
                        type="number"
                        value={cut.quantity}
                        onChange={(e) => handleChange('quantity', e.target.value)}
                        min={1}
                        className="input-field"
                    />
                </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Largeur finale (mm)
                    </label>
                    <input
                        type="number"
                        value={cut.width_mm}
                        onChange={(e) => handleChange('width_mm', e.target.value)}
                        className="input-field"
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Hauteur finale (mm)
                    </label>
                    <input
                        type="number"
                        value={cut.height_mm}
                        onChange={(e) => handleChange('height_mm', e.target.value)}
                        className="input-field"
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Tolérance (mm)
                    </label>
                    <input
                        type="number"
                        value={cut.tolerance_mm}
                        onChange={(e) => handleChange('tolerance_mm', e.target.value)}
                        step={0.1}
                        className="input-field"
                    />
                </div>
            </div>

            <div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Fil du bois
                    </label>
                    <select
                        value={cut.grain_direction}
                        onChange={(e) => handleChange('grain_direction', e.target.value)}
                        className="input-field"
                    >
                        <option value="horizontal">Horizontal</option>
                        <option value="vertical">Vertical</option>
                        <option value="any">Indifférent</option>
                    </select>
                </div>
            </div>

            <div>
                <h3 className="text-sm font-semibold text-gray-700 mb-2">Chants obligatoires</h3>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                    {edgeSides.map((side) => (
                        <div key={side.key}>
                            <label className="block text-xs font-medium text-gray-600 mb-1">
                                {side.label}
                            </label>
                            <select
                                value={requiredEdgeBands[side.key] || ''}
                                onChange={(e) => handleRequiredEdgeBandChange(side.key, e.target.value)}
                                className="input-field"
                                disabled={getOptionsForSide(side.key).length === 0}
                            >
                                <option value="">
                                    {edgeBandOptions.length === 0 ? 'Aucun chant nommé' : 'Aucun'}
                                </option>
                                {getOptionsForSide(side.key).map((edgeBand) => (
                                    <option key={`${side.key}-${edgeBand}`} value={edgeBand}>
                                        {edgeBand}
                                    </option>
                                ))}
                            </select>
                        </div>
                    ))}
                </div>
            </div>

            <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                    Notes
                </label>
                <textarea
                    value={cut.notes || ''}
                    onChange={(e) => handleChange('notes', e.target.value)}
                    className="input-field"
                    rows={2}
                    placeholder="Plateau, surface lisse..."
                />
            </div>
        </div>
    );
}

export default CutForm;
