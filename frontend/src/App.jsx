import React, { useState, useEffect } from 'react';
import './App.css';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';
import Dashboard from './pages/Dashboard';
import ProjectEditor from './pages/ProjectEditor';
import ProjectsList from './pages/ProjectsList';
import ResultsViewer from './pages/ResultsViewer';
import { Toaster } from 'react-hot-toast';
import toast from 'react-hot-toast';

function App() {
    const [currentPage, setCurrentPage] = useState('dashboard');
    const [projects, setProjects] = useState([]);
    const [currentProject, setCurrentProject] = useState(null);
    const [optimizationResults, setOptimizationResults] = useState(null);

    // Charger projets au démarrage
    useEffect(() => {
        loadProjects();
    }, []);

    const loadProjects = async () => {
        try {
            const response = await fetch(process.env.REACT_APP_API_URL + '/api/projects');
            if (response.ok) {
                const data = await response.json();
                setProjects(data);
            }
        } catch (error) {
            console.error('Erreur chargement projets:', error);
        }
    };

    const handleNewProject = () => {
        setCurrentProject(null);
        setOptimizationResults(null);
        setCurrentPage('editor');
    };

    const handleOpenProject = async (project) => {
        try {
            const response = await fetch(
                `${process.env.REACT_APP_API_URL}/api/projects/${project.id}`
            );
            if (!response.ok) {
                throw new Error('Projet introuvable');
            }

            const fullProject = await response.json();
            setCurrentProject(fullProject);
            setOptimizationResults(fullProject.optimization_result ? [fullProject.optimization_result] : null);
            setCurrentPage('editor');
        } catch (error) {
            console.error('Erreur ouverture projet:', error);
            toast.error('Erreur lors de l’ouverture du projet');
        }
    };

    const handleOptimize = async (results, request, savedProject = null) => {
        setOptimizationResults(results);
        setCurrentProject((previousProject) => (
            savedProject || {
                ...(previousProject || {}),
                project_name: request.project_name,
                description: previousProject?.description || '',
                optimization_request: request,
                optimization_result: results[0] || null,
                created_at: previousProject?.created_at || new Date().toISOString(),
                updated_at: new Date().toISOString(),
                tags: previousProject?.tags || [],
            }
        ));
        await loadProjects();
        setCurrentPage('results');
    };

    const handleViewProjects = () => {
        loadProjects();
        setCurrentPage('projects');
    };

    const renderPage = () => {
        switch (currentPage) {
            case 'editor':
                return (
                    <ProjectEditor
                        project={currentProject}
                        onOptimize={handleOptimize}
                        onSave={async (savedProject) => {
                            await loadProjects();
                            setCurrentProject(savedProject);
                            setCurrentPage('dashboard');
                        }}
                    />
                );
            case 'results':
                return (
                    <ResultsViewer
                        results={optimizationResults}
                        onBackToEditor={() => setCurrentPage('editor')}
                    />
                );
            case 'projects':
                return (
                    <ProjectsList
                        projects={projects}
                        onSelectProject={handleOpenProject}
                    />
                );
            case 'dashboard':
            default:
                return (
                    <Dashboard
                        projectsCount={projects.length}
                        onNewProject={handleNewProject}
                        onViewProjects={handleViewProjects}
                    />
                );
        }
    };

    return (
        <div className="App">
            <Navbar />
            <div className="app-container">
                <Sidebar
                    currentPage={currentPage}
                    onNavigate={setCurrentPage}
                    onNewProject={handleNewProject}
                    onViewProjects={handleViewProjects}
                />
                <main className="main-content">
                    {renderPage()}
                </main>
            </div>
            <Toaster position="top-right" />
        </div>
    );
}

export default App;
