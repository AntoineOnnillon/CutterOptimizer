import React, { useState } from 'react';
import { Plus, Trash2, Zap, Save } from 'lucide-react';
import toast from 'react-hot-toast';
import PanelForm from '../components/PanelForm';
import CutForm from '../components/CutForm';
import axios from 'axios';

function ProjectEditor({ project, onOptimize, onSave }) {
    const [projectName, setProjectName] = useState(project?.project_name || 'Nouveau projet');
    const [panels, setPanels] = useState(project?.optimization_request?.panels || []);
    const [cuts, setCuts] = useState(project?.optimization_request?.cuts || []);
    const [strategy, setStrategy] = useState(project?.optimization_request?.strategy || 'balanced');
    const [kerfWidth, setKerfWidth] = useState(project?.optimization_request?.kerf?.kerf_width_mm || 3.0);
    const [isOptimizing, setIsOptimizing] = useState(false);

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
                edge_type: 'none',
                allow_rotation: true,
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
            const request = {
                project_name: projectName,
                panels,
                cuts,
                strategy,
                kerf: { kerf_width_mm: kerfWidth, first_cut_loss_mm: 5, apply_compensation: true },
                max_solutions: 3,
            };

            const response = await axios.post(
                `${process.env.REACT_APP_API_URL}/api/optimize`,
                request
            );

            if (response.data && response.data.length > 0) {
                onOptimize(response.data);
                toast.success('Optimisation réussie !');
            } else {
                toast.error('Aucune solution trouvée');
            }
        } catch (error) {
            console.error('Erreur optimisation:', error);
            toast.error(error.response?.data?.detail || 'Erreur lors de l\'optimisation');
        } finally {
            setIsOptimizing(false);
        }
    };

    const handleSaveProject = async () => {
        try {
            const saveData = {
                project_name: projectName,
                description: '',
                optimization_request: {
                    project_name: projectName,
                    panels,
                    cuts,
                    kerf: { kerf_width_mm: kerfWidth, first_cut_loss_mm: 5, apply_compensation: true },
                    strategy,
                    max_solutions: 3,
                },
                optimization_result: null,
                created_at: new Date().toISOString(),
                updated_at: new Date().toISOString(),
                tags: [],
            };

            await axios.post(
                `${process.env.REACT_APP_API_URL}/api/projects`,
                saveData
            );

            toast.success('Projet sauvegardé avec succès !');
            onSave();
        } catch (error) {
            console.error('Erreur sauvegarde:', error);
            toast.error('Erreur lors de la sauvegarde');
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
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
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
                                onChange={(e) => setKerfWidth(parseFloat(e.target.value))}
                                step={0.1}
                                className="input-field"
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
                            <CutForm cut={cut} onUpdate={(updated) => updateCut(index, updated)} />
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
                    className="flex-1 btn-primary flex items-center justify-center gap-2"
                >
                    <Save size={20} />
                    Sauvegarder projet
                </button>
                <button
                    onClick={handleOptimize}
                    disabled={isOptimizing}
                    className="flex-1 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 flex items-center justify-center gap-2 transition"
                >
                    <Zap size={20} />
                    {isOptimizing ? 'Optimisation...' : 'Optimiser'}
                </button>
            </div>
        </div>
    );
}

export default ProjectEditor;
