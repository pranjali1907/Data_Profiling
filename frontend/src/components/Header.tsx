import React from 'react';
import { Database, ShieldAlert, CheckCircle2, User } from 'lucide-react';
import type { JobStatus } from '../types';

interface HeaderProps {
  datasetName: string | null;
  jobStatus: JobStatus | null;
}

export const Header: React.FC<HeaderProps> = ({ datasetName, jobStatus }) => {
  const getStatusBadge = () => {
    if (!jobStatus) return null;
    
    switch (jobStatus.status) {
      case 'Pending':
        return (
          <span className="flex items-center gap-1.5 px-2.5 py-1 text-xs font-semibold rounded-full bg-amber-50 text-amber-700 border border-amber-200">
            <Database className="w-3.5 h-3.5 animate-pulse" /> Pending
          </span>
        );
      case 'Running':
        return (
          <span className="flex items-center gap-1.5 px-2.5 py-1 text-xs font-semibold rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200">
            <Database className="w-3.5 h-3.5 animate-spin" /> Analyzing
          </span>
        );
      case 'Completed':
        return (
          <span className="flex items-center gap-1.5 px-2.5 py-1 text-xs font-semibold rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
            <CheckCircle2 className="w-3.5 h-3.5" /> Completed
          </span>
        );
      case 'Failed':
        return (
          <span className="flex items-center gap-1.5 px-2.5 py-1 text-xs font-semibold rounded-full bg-rose-50 text-rose-700 border border-rose-200">
            <ShieldAlert className="w-3.5 h-3.5" /> Failed
          </span>
        );
      default:
        return null;
    }
  };

  return (
    <header className="bg-white border-b border-slate-200 h-16 px-8 flex items-center justify-between sticky top-0 z-30 shadow-sm">
      <div className="flex items-center gap-4">
        <h2 className="text-lg font-bold text-slate-800 tracking-tight">
          AI Data Quality Studio
        </h2>
        {datasetName && (
          <div className="flex items-center gap-2 text-slate-400">
            <span className="text-xs">•</span>
            <span className="text-xs font-medium text-slate-500 bg-slate-100 px-2.5 py-0.5 rounded-md truncate max-w-[200px]" title={datasetName}>
              {datasetName}
            </span>
          </div>
        )}
      </div>

      <div className="flex items-center gap-4">
        {getStatusBadge()}
        
        <div className="border-l border-slate-200 h-6 pl-4 flex items-center gap-2">
          <div className="bg-indigo-50 text-indigo-600 p-1.5 rounded-full">
            <User className="w-4 h-4" />
          </div>
          <span className="text-xs font-bold text-slate-700">Analyst</span>
        </div>
      </div>
    </header>
  );
};
export default Header;
