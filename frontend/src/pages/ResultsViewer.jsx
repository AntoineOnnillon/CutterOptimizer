import React, { useState } from 'react';
import { ArrowLeft, Download } from 'lucide-react';
import PanelVisualizer from '../components/PanelVisualizer';
import CutsList from '../components/CutsList';

const MAX_VISIBLE_STEP_LEVEL = 6;

const getStepLevel = (step) => {
    const level = Number(step.level);
    if (!Number.isFinite(level) || level <= 0) {
        return 0;
    }
    return Math.min(level, MAX_VISIBLE_STEP_LEVEL);
};

const hasParentStep = (step) => (
    step.parent_step_number !== undefined && step.parent_step_number !== null
);

function CutStepsTree({ steps, itemKeyPrefix, printMode = false }) {
    const hasDependencyData = steps.some((step) => (
        step.level !== undefined || step.parent_step_number !== undefined
    ));

    return (
        <ol className={printMode ? 'cut-step-tree print-step-tree' : 'space-y-2 text-sm text-gray-700'}>
            {steps.map((step) => {
                const level = getStepLevel(step);
                const parent = step.parent_step_number;
                const dependencyText = hasParentStep(step)
                    ? `Dépend de l'étape ${parent}`
                    : hasDependencyData
                        ? 'Départ panneau'
                        : 'Dépendance non disponible';
                const marginLeft = printMode ? `${level * 6}mm` : `${level * 1.25}rem`;

                if (printMode) {
                    return (
                        <li
                            key={`${itemKeyPrefix}-${step.step_number}`}
                            style={{ marginLeft }}
                        >
                            <span>
                                {step.step_number}. {step.description}
                            </span>
                            {hasParentStep(step) && (
                                <span className="cut-step-dependency">
                                    {' '}(dépend de {parent})
                                </span>
                            )}
                        </li>
                    );
                }

                return (
                    <li
                        key={`${itemKeyPrefix}-${step.step_number}`}
                        className="relative"
                        style={{ marginLeft }}
                    >
                        <div
                            className={`flex items-start gap-3 rounded-md border px-3 py-2 ${
                                level > 0
                                    ? 'border-blue-100 bg-blue-50'
                                    : 'border-gray-200 bg-gray-50'
                            }`}
                        >
                            <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-gray-900 text-xs font-semibold text-white">
                                {step.step_number}
                            </span>
                            <div className="min-w-0 flex-1">
                                <p className="text-gray-800">{step.description}</p>
                                <p className="mt-1 text-xs text-gray-500">{dependencyText}</p>
                            </div>
                        </div>
                    </li>
                );
            })}
        </ol>
    );
}

function CutStepsSection({ title, steps, itemKeyPrefix }) {
    if (!steps || steps.length === 0) {
        return null;
    }

    return (
        <div className="mt-6 bg-white rounded-lg shadow-md p-4">
            <h2 className="text-xl font-bold text-gray-800 mb-4">{title}</h2>
            <CutStepsTree steps={steps} itemKeyPrefix={itemKeyPrefix} />
        </div>
    );
}

function ResultsViewer({ results, onBackToEditor }) {
    const [selectedSolution, setSelectedSolution] = useState(0);
    const [selectedPanelLayout, setSelectedPanelLayout] = useState(0);

    if (!results || results.length === 0) {
        return (
            <div className="text-center py-12">
                <p className="text-gray-600">Aucun résultat à afficher</p>
            </div>
        );
    }

    const result = results[selectedSolution];
    const currentLayout = result.layouts[selectedPanelLayout];
    const getStepsForPanel = (steps, panelIndex) => (
        (steps || []).filter(
            (step) => step.panel_index === panelIndex + 1
        )
    );
    const cutPlan = getStepsForPanel(result.cut_plan, selectedPanelLayout);
    const cutSequence = getStepsForPanel(result.cut_sequence, selectedPanelLayout);

    const runPrint = () => {
        const originalTitle = document.title;
        const projectName = result.project_name || 'plan-de-coupe';
        const safeProjectName = projectName
            .toLowerCase()
            .replace(/[^a-z0-9]+/g, '-')
            .replace(/(^-|-$)/g, '');
        document.title = `${safeProjectName || 'plan-de-coupe'}-solution-${selectedSolution + 1}`;
        window.print();
        window.setTimeout(() => {
            document.title = originalTitle;
        }, 500);
    };

    const handleExportPrint = () => {
        runPrint();
    };

    return (
        <div className="results-viewer">
            <div className="mb-6 flex items-center justify-between">
                <h1 className="text-3xl font-bold text-gray-800">Résultats d'optimisation</h1>
                <div className="flex gap-2">
                    {onBackToEditor && (
                        <button
                            onClick={onBackToEditor}
                            className="px-4 py-2 bg-gray-700 text-white rounded-lg hover:bg-gray-800 flex items-center gap-2"
                        >
                            <ArrowLeft size={20} />
                            Paramètres
                        </button>
                    )}
                    <button
                        onClick={handleExportPrint}
                        className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 flex items-center gap-2"
                    >
                        <Download size={20} />
                        Exporter / imprimer
                    </button>
                </div>
            </div>

            {/* Solutions Tabs */}
            {results.length > 1 && (
                <div className="bg-white rounded-lg shadow-md p-4 mb-6">
                    <h3 className="font-bold text-gray-800 mb-3">Solutions</h3>
                    <div className="flex gap-2 flex-wrap">
                        {results.map((_, idx) => (
                            <button
                                key={idx}
                                onClick={() => {
                                    setSelectedSolution(idx);
                                    setSelectedPanelLayout(0);
                                }}
                                className={`px-4 py-2 rounded-lg transition ${selectedSolution === idx
                                        ? 'bg-blue-600 text-white'
                                        : 'bg-gray-200 text-gray-800 hover:bg-gray-300'
                                    }`}
                            >
                                Solution {idx + 1}
                            </button>
                        ))}
                    </div>
                </div>
            )}

            {/* Key Metrics */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
                <div className="bg-white rounded-lg shadow-md p-4">
                    <p className="text-gray-600 text-sm">Panneaux nécessaires</p>
                    <p className="text-3xl font-bold text-gray-800">{result.panels_needed}</p>
                </div>
                <div className="bg-white rounded-lg shadow-md p-4">
                    <p className="text-gray-600 text-sm">Chutes (% en moyenne)</p>
                    <p className="text-3xl font-bold text-orange-600">
                        {result.total_waste_percent.toFixed(1)}%
                    </p>
                </div>
                <div className="bg-white rounded-lg shadow-md p-4">
                    <p className="text-gray-600 text-sm">Coupes estimées</p>
                    <p className="text-3xl font-bold text-gray-800">{result.total_cuts_count}</p>
                </div>
                <div className="bg-white rounded-lg shadow-md p-4">
                    <p className="text-gray-600 text-sm">Temps estimé</p>
                    <p className="text-3xl font-bold text-gray-800">
                        {result.estimated_time_minutes.toFixed(0)} min
                    </p>
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Visualizer */}
                <div className="lg:col-span-2">
                    <div className="bg-white rounded-lg shadow-md p-4">
                        <h2 className="text-xl font-bold text-gray-800 mb-4">
                            Plan de coupe - Panneau {selectedPanelLayout + 1} / {result.layouts.length}
                        </h2>

                        {result.layouts.length > 0 && (
                            <>
                                <PanelVisualizer layout={currentLayout} />

                                {result.layouts.length > 1 && (
                                    <div className="mt-4 flex gap-2 flex-wrap">
                                        {result.layouts.map((_, idx) => (
                                            <button
                                                key={idx}
                                                onClick={() => setSelectedPanelLayout(idx)}
                                                className={`px-3 py-2 rounded text-sm transition ${selectedPanelLayout === idx
                                                        ? 'bg-blue-600 text-white'
                                                        : 'bg-gray-200 text-gray-800 hover:bg-gray-300'
                                                    }`}
                                            >
                                                Panneau {idx + 1}
                                            </button>
                                        ))}
                                    </div>
                                )}
                            </>
                        )}
                    </div>
                </div>

                {/* Stats */}
                <div className="space-y-4">
                    <div className="bg-white rounded-lg shadow-md p-4">
                        <h3 className="font-bold text-gray-800 mb-3">Statistiques détaillées</h3>
                        <div className="space-y-2 text-sm">
                            <div className="flex justify-between">
                                <span className="text-gray-600">Utilisation panneau:</span>
                                <span className="font-semibold">
                                    {(100 - result.total_waste_percent).toFixed(1)}%
                                </span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-gray-600">Chutes totales:</span>
                                <span className="font-semibold">
                                    {(result.total_waste_mm2 / 1000000).toFixed(2)} m²
                                </span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-gray-600">Coût total:</span>
                                <span className="font-semibold">{result.total_cost.toFixed(2)} €</span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-gray-600">Stratégie:</span>
                                <span className="font-semibold uppercase text-xs">
                                    {result.strategy_used}
                                </span>
                            </div>
                        </div>
                    </div>

                    <div className="bg-blue-50 rounded-lg shadow-md p-4 border-l-4 border-blue-600">
                        <p className="text-sm text-gray-700">
                            <strong>💡 Conseil :</strong> Vérifiez que toutes les découpes tiennent
                            bien sur le plan de coupe et respectez les traits de scie.
                        </p>
                    </div>
                </div>
            </div>

            {/* Cuts Detail */}
            <div className="mt-6 bg-white rounded-lg shadow-md p-4">
                <h2 className="text-xl font-bold text-gray-800 mb-4">Détail des découpes</h2>
                <CutsList layout={currentLayout} />
            </div>

            <CutStepsSection
                title="Plan de coupe"
                steps={cutPlan}
                itemKeyPrefix="plan"
            />

            <CutStepsSection
                title="Séquence de coupe"
                steps={cutSequence}
                itemKeyPrefix="sequence"
            />

            <section className="print-only">
                <header className="print-header">
                    <h1>Plan de coupe</h1>
                    <p>{result.project_name || 'Projet sans nom'} - Solution {selectedSolution + 1}</p>
                </header>

                <div className="print-summary">
                    <div>
                        <strong>Panneaux nécessaires</strong>
                        <span>{result.panels_needed}</span>
                    </div>
                    <div>
                        <strong>Utilisation</strong>
                        <span>{(100 - result.total_waste_percent).toFixed(1)}%</span>
                    </div>
                    <div>
                        <strong>Chutes</strong>
                        <span>{(result.total_waste_mm2 / 1000000).toFixed(2)} m²</span>
                    </div>
                    <div>
                        <strong>Coupes estimées</strong>
                        <span>{result.total_cuts_count}</span>
                    </div>
                </div>

                {result.layouts.map((layout, panelIndex) => {
                    const panelPlan = getStepsForPanel(result.cut_plan, panelIndex);
                    const panelSequence = getStepsForPanel(result.cut_sequence, panelIndex);

                    return (
                        <article key={`print-panel-${panelIndex}`} className="print-page">
                            <h2>
                                Panneau {panelIndex + 1} / {result.layouts.length}
                            </h2>
                            <PanelVisualizer layout={layout} printMode />

                            <div className="print-section">
                                <h3>Détail des découpes</h3>
                                <CutsList layout={layout} />
                            </div>

                            {panelPlan.length > 0 && (
                                <div className="print-section">
                                    <h3>Plan de coupe</h3>
                                    <CutStepsTree
                                        steps={panelPlan}
                                        itemKeyPrefix={`print-plan-${panelIndex}`}
                                        printMode
                                    />
                                </div>
                            )}

                            {panelSequence.length > 0 && (
                                <div className="print-section">
                                    <h3>Séquence de coupe</h3>
                                    <CutStepsTree
                                        steps={panelSequence}
                                        itemKeyPrefix={`print-step-${panelIndex}`}
                                        printMode
                                    />
                                </div>
                            )}
                        </article>
                    );
                })}
            </section>
        </div>
    );
}

export default ResultsViewer;
