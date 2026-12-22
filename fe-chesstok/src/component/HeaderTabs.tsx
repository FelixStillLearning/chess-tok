import React from 'react';
import { Plus, Flame, Zap, Trophy, Skull } from 'lucide-react';

interface HeaderTabsProps {
  activeTab: string;
  onSelectTab: (tab: string) => void;
  onOpenImport: () => void;
}

export const HeaderTabs: React.FC<HeaderTabsProps> = ({
  activeTab,
  onSelectTab,
  onOpenImport,
}) => {
  const tabs = [
    { id: 'all', label: 'For You', icon: <Flame className="w-3.5 h-3.5" /> },
    { id: 'tactics', label: 'Tactics', icon: <Zap className="w-3.5 h-3.5" /> },
    { id: 'immortal', label: 'Immortal', icon: <Trophy className="w-3.5 h-3.5" /> },
    { id: 'blunders', label: 'Blunders', icon: <Skull className="w-3.5 h-3.5" /> },
  ];

  return (
    <header className="shrink-0 z-30 flex items-center justify-between px-2 py-2 min-[440px]:px-3 bg-gradient-to-b from-black/80 via-black/40 to-transparent pointer-events-auto">
      {/* Brand logo */}
      <div className="hidden min-[350px]:flex items-center">
        <span className="text-sm font-black tracking-tight text-white">
          Chess<span className="text-cyan-400">Tok</span>
        </span>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 text-[11px] whitespace-nowrap min-[440px]:text-xs font-bold">
        {tabs.map((tab) => {
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => onSelectTab(tab.id)}
              className={`flex items-center gap-1 transition-all pb-0.5 ${
                isActive
                  ? 'text-white border-b-2 border-white scale-105 drop-shadow'
                  : 'text-neutral-400 hover:text-neutral-200'
              }`}
            >
              <span className="hidden min-[440px]:block">{tab.icon}</span>
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Import Button */}
      <button
        onClick={onOpenImport}
        className="flex items-center gap-1 p-2 rounded-full bg-cyan-500/20 hover:bg-cyan-500 text-cyan-300 hover:text-black font-extrabold text-[11px] border border-cyan-400/30 transition-all shadow-sm"
        title="Import Game / PGN"
      >
        <Plus className="w-3.5 h-3.5" />
        <span className="sr-only min-[440px]:not-sr-only">Import</span>
      </button>
    </header>
  );
};
