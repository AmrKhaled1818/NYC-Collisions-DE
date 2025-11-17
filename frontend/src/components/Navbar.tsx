import { Car, FileText } from 'lucide-react';

interface NavbarProps {
  activeCategory: string;
  onCategoryChange: (category: string) => void;
}

export default function Navbar({ activeCategory, onCategoryChange }: NavbarProps) {
  const categories = [
    { id: 'research', label: 'Research Questions', icon: FileText },
  ];

  return (
    <nav className="sticky top-0 z-50 backdrop-blur-xl bg-black/40 border-b border-white/10 h-20">
      <div className="container mx-auto px-6 h-full">
        <div className="flex items-center justify-between h-full">
          {/* Left Section - Logo and Title */}
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-white/20 to-white/5 backdrop-blur-md flex items-center justify-center border border-white/20">
              <Car className="w-5 h-5 text-white" />
            </div>
            <div className="flex flex-col gap-0">
              <h1 className="text-white text-2xl tracking-tight">NYC Traffic Collisions</h1>
              <p className="text-xs text-neutral-400">Analytics Dashboard</p>
            </div>
          </div>

          {/* Right Section - Category Buttons */}
          <div className="flex items-center gap-4">
            {/* Category Buttons */}
            <div className="flex items-center gap-2">
              {categories.map((category) => {
                const Icon = category.icon;
                const isActive = activeCategory === category.id;
                return (
                  <button
                    key={category.id}
                    onClick={() => onCategoryChange(category.id)}
                    className={`flex items-center gap-2 px-4 py-2.5 rounded-lg transition-all duration-300 backdrop-blur-md border ${
                      isActive
                        ? 'bg-white/20 border-white/30 text-white shadow-lg shadow-white/10'
                        : 'bg-white/5 border-white/10 text-neutral-400 hover:bg-white/10 hover:text-white hover:border-white/20'
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                    <span className="text-sm">{category.label}</span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </nav>
  );
}

