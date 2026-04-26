import React, { useEffect, useState } from 'react';
import { Trash2, Edit, Clock } from 'lucide-react';
import toast from 'react-hot-toast';
import axios from 'axios';

function ProjectsList({ projects, onSelectProject }) {
    const [localProjects, setLocalProjects] = useState(projects);
    const [isDeleting, setIsDeleting] = useState(null);

    useEffect(() => {
        setLocalProjects(projects);
    }, [projects]);

    const handleDelete = async (projectId) => {
        if (!window.confirm('Êtes-vous sûr de vouloir supprimer ce projet ?')) {
            return;
        }

        setIsDeleting(projectId);
        try {
            await axios.delete(`${process.env.REACT_APP_API_URL}/api/projects/${projectId}`);
            setLocalProjects(localProjects.filter((p) => p.id !== projectId));
            toast.success('Projet supprimé');
        } catch (error) {
            console.error('Erreur suppression:', error);
            toast.error('Erreur lors de la suppression');
        } finally {
            setIsDeleting(null);
        }
    };

    const formatDate = (dateString) => {
        return new Date(dateString).toLocaleDateString('fr-FR', {
            day: 'numeric',
            month: 'long',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
        });
    };

    if (localProjects.length === 0) {
        return (
            <div className="text-center py-12">
                <p className="text-gray-600 mb-4">Aucun projet sauvegardé</p>
                <p className="text-gray-500 text-sm">
                    Créez un nouveau projet pour commencer
                </p>
            </div>
        );
    }

    return (
        <div className="projects-list">
            <div className="mb-8">
                <h1 className="text-3xl font-bold text-gray-800">Mes projets</h1>
                <p className="text-gray-600">Sélectionnez un projet pour le modifier</p>
            </div>

            <div className="space-y-4">
                {localProjects.map((project) => (
                    <div
                        key={project.id}
                        className="bg-white rounded-lg shadow-md p-6 hover:shadow-lg transition"
                    >
                        <div className="flex items-start justify-between">
                            <div className="flex-1">
                                <h3 className="text-xl font-bold text-gray-800 mb-2">
                                    {project.project_name}
                                </h3>
                                {project.description && (
                                    <p className="text-gray-600 mb-2">{project.description}</p>
                                )}
                                <div className="flex items-center gap-6 text-sm text-gray-500">
                                    <div className="flex items-center gap-1">
                                        <Clock size={16} />
                                        Modifié: {formatDate(project.updated_at)}
                                    </div>
                                    {project.tags && project.tags.length > 0 && (
                                        <div className="flex gap-2">
                                            {project.tags.map((tag) => (
                                                <span
                                                    key={tag}
                                                    className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded"
                                                >
                                                    {tag}
                                                </span>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            </div>

                            <div className="flex gap-2 ml-4">
                                <button
                                    onClick={() => onSelectProject(project)}
                                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 flex items-center gap-2 transition"
                                >
                                    <Edit size={16} />
                                    Ouvrir
                                </button>
                                <button
                                    onClick={() => handleDelete(project.id)}
                                    disabled={isDeleting === project.id}
                                    className="px-4 py-2 bg-red-100 text-red-600 rounded-lg hover:bg-red-200 disabled:opacity-50 flex items-center gap-2 transition"
                                >
                                    <Trash2 size={16} />
                                </button>
                            </div>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
}

export default ProjectsList;
