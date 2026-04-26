import React from 'react';
import { Home, Plus, FileText } from 'lucide-react';

function Sidebar({ currentPage, onNavigate, onNewProject, onViewProjects }) {
    const menuItems = [
        { id: 'dashboard', label: 'Tableau de bord', icon: Home },
        { id: 'editor', label: 'Nouveau projet', icon: Plus },
        { id: 'projects', label: 'Mes projets', icon: FileText },
    ];

    return (
        <aside className="sidebar w-64 bg-gray-900 text-white shadow-lg flex flex-col">
            <div className="flex-1">
                <nav className="p-4 space-y-2">
                    {menuItems.map((item) => {
                        const Icon = item.icon;
                        return (
                            <button
                                key={item.id}
                                onClick={() => {
                                    if (item.id === 'editor') {
                                        onNewProject();
                                    } else if (item.id === 'projects') {
                                        onViewProjects();
                                    } else {
                                        onNavigate(item.id);
                                    }
                                }}
                                className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg transition ${currentPage === item.id
                                        ? 'bg-blue-600'
                                        : 'hover:bg-gray-800'
                                    }`}
                            >
                                <Icon size={20} />
                                <span>{item.label}</span>
                            </button>
                        );
                    })}
                </nav>
            </div>

            <div className="border-t border-gray-700 p-4">
                <div className="text-xs text-gray-400">
                    <p>© 2026</p>
                    <p>Cutter Optimizer v1.0.0</p>
                </div>
            </div>
        </aside>
    );
}

export default Sidebar;
