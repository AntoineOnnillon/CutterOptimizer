import React, { useState } from 'react';
import { Plus, Trash2, Zap, Save } from 'lucide-react';
import toast from 'react-hot-toast';
import PanelForm from '../components/PanelForm';
import CutForm from '../components/CutForm';
import axios from 'axios';

function ProjectEditor({ project, onOptimize, onSave }) {
    const edgeSides = ['top', 'right', 'bottom', 'left'];
    const projectId = project?.id;
    const [projectName, setProjectName] = useState(project?.project_name || 'Nouveau projet');
    const [panels, setPanels] = useState(project?.optimization_request?.panels || []);
    const [cuts, setCuts] = useState(project?.optimization_request?.cuts || []);
    const [strategy, setStrategy] = useState(project?.optimization_request?.strategy || 'balanced');
    const [kerfWidth, setKerfWidth] = useState(project?.optimization_request?.kerf?.kerf_width_mm || 3.0);
    const [minimumCut, setMinimumCut] = useState(project?.optimization_request?.kerf?.minimum_cut_mm ?? 0);
    const [maxCutLengthEnabled, setMaxCutLengthEnabled] = useState(
        project?.optimization_request?.kerf?.max_cut_length_enabled ?? false
    );
    const [maxCutLength, setMaxCutLength] = useState(
        project?.optimization_request?.kerf?.max_cut_length_mm ?? 0
    );
    const [isOptimizing, setIsOptimizing] = useState(false);
    const [isSaving, setIsSaving] = useState(false);
    const edgeBandOptions = Array.from(
        new Set(
            panels.flatMap((panel) => (
                Object.values(panel.edge_bands || {})
                    .map((value) => String(value || '').trim())
                    .filter(Boolean)
            ))
        )
    ).sort((a, b) => a.localeCompare(b));

    const buildKerfSettings = () => ({
        kerf_width_mm: kerfWidth,
        first_cut_loss_mm: 5,
        minimum_cut_mm: minimumCut,
        max_cut_length_enabled: maxCutLengthEnabled,
        max_cut_length_mm: maxCutLengthEnabled && maxCutLength > 0 ? maxCutLength : null,
        apply_compensation: true,
    });

    const normalizeEdgeBands = (edgeBands = {}) => (
        edgeSides.reduce((normalized, side) => {
            const value = String(edgeBands?.[side] || '').trim();
            normalized[side] = value || null;
            return normalized;
        }, {})
    );

    const normalizePanelForRequest = (panel) => ({
        ...panel,
        edge_bands: normalizeEdgeBands(panel.edge_bands),
    });

    const normalizeCutForRequest = (cut) => {
        const { allow_rotation, edge_type, ...requestCut } = cut;
        requestCut.required_edge_bands = normalizeEdgeBands(cut.required_edge_bands);
        return requestCut;
    };

    const buildOptimizationRequest = () => ({
        project_name: projectName,
        panels: panels.map(normalizePanelForRequest),
        cuts: cuts.map(normalizeCutForRequest),
        strategy,
        kerf: buildKerfSettings(),
        max_solutions: 20,
    });

    const buildProjectSaveData = (request, optimizationResult = null) => {
        const now = new Date().toISOString();
        return {
            project_name: projectName,
            description: project?.description || '',
            optimization_request: request,
            optimization_result: optimizationResult,
            created_at: project?.created_at || now,
            updated_at: now,
            tags: project?.tags || [],
        };
    };

    const persistProject = async (saveData) => {
        const response = projectId
            ? await axios.put(
                `${process.env.REACT_APP_API_URL}/api/projects/${projectId}`,
                saveData
            )
            : await axios.post(
                `${process.env.REACT_APP_API_URL}/api/projects`,
                saveData
            );

        return {
            id: response.data.id,
            ...saveData,
        };
    };

    const addPanel = () => {
        setPanels([
            ...panels,
            {
                id: `panel_${Date.now()}`,
                name: `Panneau ${panels.length + 1}`,
                width_mm: 2800,
                height_mm: 2070,
                thickness_mm: 18,
                quantity: 1,
                grain_direction: 'any',
                edge_bands: {},
                price_per_panel: 0,
                notes: '',
            },
        ]);
    };

    const updatePanel = (index, panel) => {
        const newPanels = [...panels];
        newPanels[index] = panel;
        setPanels(newPanels);
    };

    const removePanel = (index) => {
        setPanels(panels.filter((_, i) => i !== index));
        toast.success('Panneau supprimé');
    };

    const addCut = () => {
        setCuts([
            ...cuts,
            {
                id: `cut_${Date.now()}`,
                name: `Découpe ${cuts.length + 1}`,
                width_mm: 600,
                height_mm: 400,
                quantity: 1,
                grain_direction: 'any',
                required_edge_bands: {},
                tolerance_mm: 0,
                notes: '',
            },
        ]);
    };

    const updateCut = (index, cut) => {
        const newCuts = [...cuts];
        newCuts[index] = cut;
        setCuts(newCuts);
    };

    const removeCut = (index) => {
        setCuts(cuts.filter((_, i) => i !== index));
        toast.success('Découpe supprimée');
    };

    const handleOptimize = async () => {
        if (panels.length === 0) {
            toast.error('Ajoutez au moins un panneau');
            return;
        }
        if (cuts.length === 0) {
            toast.error('Ajoutez au moins une découpe');
            return;
        }

        setIsOptimizing(true);
        try {
            const request = buildOptimizationRequest();

            const response = await axios.post(
                `${process.env.REACT_APP_API_URL}/api/optimize`,
                request
            );

            if (response.data && response.data.length > 0) {
                setIsSaving(true);
                try {
                    const saveData = buildProjectSaveData(request, response.data[0]);
                    const savedProject = await persistProject(saveData);
                    await onOptimize(response.data, request, savedProject);
                    toast.success('Optimisation réussie et projet sauvegardé !');
                } catch (saveError) {
                    console.error('Erreur sauvegarde après optimisation:', saveError);
                    await onOptimize(response.data, request);
                    toast.error(
                        saveError.response?.data?.detail ||
                        'Optimisation réussie, mais sauvegarde impossible'
                    );
                }
            } else {
                toast.error('Aucune solution trouvée');
            }
        } catch (error) {
            console.error('Erreur optimisation:', error);
            toast.error(error.response?.data?.detail || 'Erreur lors de l\'optimisation');
        } finally {
            setIsOptimizing(false);
            setIsSaving(false);
        }
    };

    const handleSaveProject = async () => {
        if (panels.length === 0) {
            toast.error('Ajoutez au moins un panneau avant de sauvegarder');
            return;
        }
        if (cuts.length === 0) {
            toast.error('Ajoutez au moins une découpe avant de sauvegarder');
            return;
        }

        setIsSaving(true);
        try {
            const request = buildOptimizationRequest();
            const saveData = buildProjectSaveData(request, null);
            const savedProject = await persistProject(saveData);

            toast.success('Projet sauvegardé avec succès !');
            onSave(savedProject);
        } catch (error) {
            console.error('Erreur sauvegarde:', error);
            toast.error(error.response?.data?.detail || 'Erreur lors de la sauvegarde');
        } finally {
            setIsSaving(false);
        }
    };

    return (
        <div className="project-editor">
            <div className="mb-8">
                <div className="flex items-center gap-4 mb-6">
                    <input
                        type="text"
                        value={projectName}
                        onChange={(e) => setProjectName(e.target.value)}
                        className="input-field text-2xl font-bold"
                        placeholder="Nom du projet"
                    />
                </div>

                {/* Settings */}
                <div className="bg-white rounded-lg shadow-md p-6 mb-6">
                    <h2 className="text-xl font-bold text-gray-800 mb-4">Paramètres</h2>
                    <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Stratégie d'optimisation
                            </label>
                            <select
                                value={strategy}
                                onChange={(e) => setStrategy(e.target.value)}
                                className="input-field"
                            >
                                <option value="min_cuts">Minimiser coupes</option>
                                <option value="min_waste">Minimiser chutes</option>
                                <option value="min_time">Minimiser temps</option>
                                <option value="balanced">Équilibrée</option>
                            </select>
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Épaisseur trait de scie (mm)
                            </label>
                            <input
                                type="number"
                                value={kerfWidth}
                                onChange={(e) => setKerfWidth(parseFloat(e.target.value) || 0)}
                                step={0.1}
                                className="input-field"
                            />
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Coupe minimum acceptée (mm)
                            </label>
                            <input
                                type="number"
                                value={minimumCut}
                                onChange={(e) => setMinimumCut(parseFloat(e.target.value) || 0)}
                                min={0}
                                step={1}
                                className="input-field"
                            />
                        </div>
                        <div>
                            <div className="flex items-center justify-between gap-3 mb-2">
                                <label className="block text-sm font-medium text-gray-700">
                                    Longueur max. de coupe (mm)
                                </label>
                                <input
                                    type="checkbox"
                                    checked={maxCutLengthEnabled}
                                    onChange={(e) => setMaxCutLengthEnabled(e.target.checked)}
                                    className="h-4 w-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                                />
                            </div>
                            <input
                                type="number"
                                value={maxCutLength}
                                onChange={(e) => setMaxCutLength(parseFloat(e.target.value) || 0)}
                                min={0}
                                step={1}
                                disabled={!maxCutLengthEnabled}
                                className="input-field disabled:bg-gray-100 disabled:text-gray-500"
                            />
                        </div>
                    </div>
                </div>
            </div>

            {/* Panels Section */}
            <div className="mb-8">
                <div className="flex items-center justify-between mb-4">
                    <h2 className="text-2xl font-bold text-gray-800">Panneaux disponibles</h2>
                    <button onClick={addPanel} className="btn-primary flex items-center gap-2">
                        <Plus size={20} />
                        Ajouter panneau
                    </button>
                </div>

                <div className="space-y-4">
                    {panels.map((panel, index) => (
                        <div key={panel.id} className="bg-white rounded-lg shadow-md p-4">
                            <PanelForm
                                panel={panel}
                                onUpdate={(updated) => updatePanel(index, updated)}
                            />
                            <button
                                onClick={() => removePanel(index)}
                                className="mt-4 px-3 py-2 bg-red-100 text-red-600 rounded hover:bg-red-200 flex items-center gap-2"
                            >
                                <Trash2 size={16} />
                                Supprimer
                            </button>
                        </div>
                    ))}
                </div>
            </div>

            {/* Cuts Section */}
            <div className="mb-8">
                <div className="flex items-center justify-between mb-4">
                    <h2 className="text-2xl font-bold text-gray-800">Découpes à réaliser</h2>
                    <button onClick={addCut} className="btn-primary flex items-center gap-2">
                        <Plus size={20} />
                        Ajouter découpe
                    </button>
                </div>

                <div className="space-y-4">
                    {cuts.map((cut, index) => (
                        <div key={cut.id} className="bg-white rounded-lg shadow-md p-4">
                            <CutForm
                                cut={cut}
                                edgeBandOptions={edgeBandOptions}
                                onUpdate={(updated) => updateCut(index, updated)}
                            />
                            <button
                                onClick={() => removeCut(index)}
                                className="mt-4 px-3 py-2 bg-red-100 text-red-600 rounded hover:bg-red-200 flex items-center gap-2"
                            >
                                <Trash2 size={16} />
                                Supprimer
                            </button>
                        </div>
                    ))}
                </div>
            </div>

            {/* Action Buttons */}
            <div className="flex gap-4 sticky bottom-0 bg-white p-4 rounded-lg shadow-lg">
                <button
                    onClick={handleSaveProject}
                    disabled={isSaving || isOptimizing}
                    className="flex-1 btn-primary flex items-center justify-center gap-2"
                >
                    <Save size={20} />
                    {isSaving ? 'Sauvegarde...' : 'Sauvegarder projet'}
                </button>
                <button
                    onClick={handleOptimize}
                    disabled={isOptimizing || isSaving}
                    className="flex-1 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 flex items-center justify-center gap-2 transition"
                >
                    <Zap size={20} />
                    {isOptimizing ? 'Optimisation / sauvegarde...' : 'Optimiser'}
                </button>
            </div>
        </div>
    );
}

export default ProjectEditor;
