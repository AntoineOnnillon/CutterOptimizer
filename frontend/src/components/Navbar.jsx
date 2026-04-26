import React from 'react';
import { Hammer, Settings } from 'lucide-react';

function Navbar() {
    return (
        <nav className="navbar bg-gradient-to-r from-blue-600 to-blue-800 text-white shadow-lg">
            <div className="navbar-content max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
                <div className="flex items-center gap-3">
                    <Hammer size={32} />
                    <h1 className="text-2xl font-bold">Cutter Optimizer</h1>
                </div>
                <div className="flex items-center gap-6">
                    <span className="text-sm opacity-80">v1.0.0</span>
                    <Settings size={24} className="cursor-pointer hover:opacity-75" />
                </div>
            </div>
        </nav>
    );
}

export default Navbar;
