import React from 'react';
import { 
  LayoutDashboard, 
  Upload, 
  BarChart3, 
  Sparkles, 
  Network,
  ShieldCheck,
  Table, 
  FileText, 
  RefreshCcw 
} from 'lucide-react';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  datasetName: string | null;
  hasJob: boolean;
  onReset: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ 
  activeTab, 
  setActiveTab, 
  datasetName, 
  hasJob,
  onReset 
}) => {
  const menuItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, requiresJob: true },
    { id: 'upload', label: 'Upload Dataset', icon: Upload, requiresJob: false },
    { id: 'profiling', label: 'Stage 1: Data Profiling', icon: BarChart3, requiresJob: true },
    { id: 'classification', label: 'Stage 2: AI Classification & Cleansing', icon: Sparkles, requiresJob: true },
    { id: 'schema', label: 'Stage 3: Target Schema Mapping', icon: Network, requiresJob: true },
    { id: 'gate', label: 'Stage 4: Pre-Migration Gate', icon: ShieldCheck, requiresJob: true },
    { id: 'preview', label: 'Data Preview Spreadsheet', icon: Table, requiresJob: true },
    { id: 'reports', label: 'Reports & Exports', icon: FileText, requiresJob: true },
  ];

  return (
    <aside className="w-64 bg-slate-900 text-slate-300 min-h-screen flex flex-col justify-between shadow-lg">
      <div className="p-6">
        <div className="flex items-center gap-3 mb-8">
          <div className="bg-indigo-600 p-2 rounded-lg text-white">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <h1 className="font-extrabold text-white text-base tracking-wide leading-none">DQ STUDIO</h1>
            <span className="text-[10px] text-slate-500 font-semibold tracking-wider uppercase">Enterprise Suite</span>
          </div>
        </div>

        <nav className="space-y-1">
          {menuItems.map((item) => {
            const Icon = item.icon;
            const disabled = item.requiresJob && !hasJob;
            const active = activeTab === item.id;
            
            return (
              <button
                key={item.id}
                onClick={() => !disabled && setActiveTab(item.id)}
                disabled={disabled}
                className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-lg text-xs font-semibold tracking-wide transition-all ${
                  active 
                    ? 'bg-indigo-600 text-white shadow-md' 
                    : disabled 
                      ? 'text-slate-600 cursor-not-allowed' 
                      : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="p-6 border-t border-slate-850">
        {datasetName && (
          <div className="mb-4 bg-slate-800 p-3 rounded-lg">
            <div className="text-[10px] uppercase font-bold text-slate-500">Active dataset</div>
            <div className="text-xs font-semibold text-white truncate max-w-full" title={datasetName}>
              {datasetName}
            </div>
            <button
              onClick={onReset}
              className="mt-2 text-[10px] flex items-center gap-1 text-slate-400 hover:text-indigo-400 font-bold transition-colors"
            >
              <RefreshCcw className="w-3 h-3" /> Change Dataset
            </button>
          </div>
        )}
        <div className="text-[10px] text-slate-500 text-center font-medium">
          Production Version 4.0 (Enterprise)
        </div>
      </div>
    </aside>
  );
};
export default Sidebar;
