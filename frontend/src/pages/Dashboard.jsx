import React from 'react';
import { Plus, FolderOpen, TrendingUp } from 'lucide-react';

function Dashboard({ projectsCount, onNewProject, onViewProjects }) {
    return (
        <div className="dashboard">
            <div className="mb-8">
                <h1 className="text-4xl font-bold text-gray-800 mb-2">
                    Bienvenue dans Cutter Optimizer
                </h1>
                <p className="text-gray-600">
                    Optimisez vos découpes de panneaux de bois et réduisez les chutes
                </p>
            </div>

            {/* Stats Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                <div className="bg-white rounded-lg shadow-md p-6">
                    <div className="flex items-center justify-between">
                        <div>
                            <p className="text-gray-600 text-sm">Projets créés</p>
                            <p className="text-3xl font-bold text-gray-800">{projectsCount}</p>
                        </div>
                        <FolderOpen className="text-blue-600" size={32} />
                    </div>
                </div>

                <div className="bg-white rounded-lg shadow-md p-6">
                    <div className="flex items-center justify-between">
                        <div>
                            <p className="text-gray-600 text-sm">Économies estimées</p>
                            <p className="text-3xl font-bold text-green-600">+35%</p>
                        </div>
                        <TrendingUp className="text-green-600" size={32} />
                    </div>
                </div>

                <div className="bg-white rounded-lg shadow-md p-6">
                    <div className="flex items-center justify-between">
                        <div>
                            <p className="text-gray-600 text-sm">Status système</p>
                            <p className="text-3xl font-bold text-emerald-600">Actif</p>
                        </div>
                        <div className="w-12 h-12 bg-emerald-100 rounded-full flex items-center justify-center">
                            <div className="w-3 h-3 bg-emerald-600 rounded-full animate-pulse"></div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Quick Actions */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="bg-white rounded-lg shadow-md p-8">
                    <h2 className="text-xl font-bold text-gray-800 mb-4">
                        Créer un nouveau projet
                    </h2>
                    <p className="text-gray-600 mb-6">
                        Commencez un nouveau projet d'optimisation de découpes.
                        Configurez vos panneaux et définissez vos découpes.
                    </p>
                    <button
                        onClick={onNewProject}
                        className="btn-primary flex items-center gap-2"
                    >
                        <Plus size={20} />
                        Nouveau projet
                    </button>
                </div>

                <div className="bg-white rounded-lg shadow-md p-8">
                    <h2 className="text-xl font-bold text-gray-800 mb-4">
                        Ouvrir un projet existant
                    </h2>
                    <p className="text-gray-600 mb-6">
                        Consultez vos projets précédents, modifiez-les ou générez
                        de nouvelles solutions d'optimisation.
                    </p>
                    <button
                        onClick={onViewProjects}
                        className="btn-primary flex items-center gap-2"
                    >
                        <FolderOpen size={20} />
                        Mes projets ({projectsCount})
                    </button>
                </div>
            </div>

            {/* Features Overview */}
            <div className="mt-12 bg-white rounded-lg shadow-md p-8">
                <h2 className="text-2xl font-bold text-gray-800 mb-6">
                    Fonctionnalités principales
                </h2>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="flex gap-4">
                        <div className="text-2xl text-blue-600">📊</div>
                        <div>
                            <h3 className="font-bold text-gray-800">Optimisation intelligente</h3>
                            <p className="text-gray-600 text-sm">
                                Plusieurs stratégies : moins de coupes, moins de chutes, moins de temps
                            </p>
                        </div>
                    </div>

                    <div className="flex gap-4">
                        <div className="text-2xl text-blue-600">🎨</div>
                        <div>
                            <h3 className="font-bold text-gray-800">Visualisation graphique</h3>
                            <p className="text-gray-600 text-sm">
                                Voir le plan de coupe sur chaque panneau
                            </p>
                        </div>
                    </div>

                    <div className="flex gap-4">
                        <div className="text-2xl text-blue-600">📋</div>
                        <div>
                            <h3 className="font-bold text-gray-800">Liste de débit détaillée</h3>
                            <p className="text-gray-600 text-sm">
                                Export et impression pour l'atelier
                            </p>
                        </div>
                    </div>

                    <div className="flex gap-4">
                        <div className="text-2xl text-blue-600">💾</div>
                        <div>
                            <h3 className="font-bold text-gray-800">Sauvegarde complète</h3>
                            <p className="text-gray-600 text-sm">
                                Retrouvez tous vos projets et résultats
                            </p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

export default Dashboard;
