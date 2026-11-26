import React from 'react';
import { Database, Sparkles, Network, ShieldCheck, Loader2 } from 'lucide-react';
import type { JobStatus } from '../types';

interface ProgressCardProps {
  jobStatus: JobStatus | null;
}

export const ProgressCard: React.FC<ProgressCardProps> = ({ jobStatus }) => {
  if (!jobStatus) return null;

  const s1Progress = jobStatus.progress_stage1 || 0;
  const s2Progress = jobStatus.progress_stage2 || 0;
  const s3Progress = jobStatus.progress_stage3 || 0;
  const s4Progress = jobStatus.progress_stage4 || 0;

  const getStatusText = () => {
    switch (jobStatus.status) {
      case 'Pending':
        return 'Queueing enterprise 4-stage analysis pipeline...';
      case 'Running':
        return 'Executing structural profiling, AI classification, schema mapping & validation gate...';
      case 'Completed':
        return 'Full 4-Stage analysis finished! Automatically advancing to Stage 1...';
      case 'Failed':
        return `Failed: ${jobStatus.error_message || 'Unknown processing error.'}`;
      default:
        return '';
    }
  };

  return (
    <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm max-w-xl mx-auto space-y-6">
      <div className="flex flex-col items-center text-center space-y-2">
        <div className="bg-indigo-50 border border-indigo-100 text-indigo-600 p-3 rounded-full">
          <Loader2 className="w-6 h-6 animate-spin" />
        </div>
        <h3 className="text-lg font-extrabold text-slate-800 tracking-tight">AI Quality & Migration Engine</h3>
        <p className="text-xs text-slate-500 font-semibold">{getStatusText()}</p>
      </div>

      <div className="space-y-4">
        {/* Stage 1 Progress Card */}
        <div className="border border-slate-100 rounded-xl p-3.5 bg-slate-50 space-y-2">
          <div className="flex justify-between items-center">
            <div className="flex items-center gap-2">
              <Database className="w-4 h-4 text-slate-500" />
              <span className="text-xs font-bold text-slate-700">Stage 1: Data Profiling</span>
            </div>
            <span className="text-xs font-extrabold text-indigo-600">{s1Progress}%</span>
          </div>
          <div className="w-full bg-slate-200 h-2 rounded-full overflow-hidden">
            <div className="bg-indigo-500 h-full rounded-full transition-all duration-500" style={{ width: `${s1Progress}%` }}></div>
          </div>
        </div>

        {/* Stage 2 Progress Card */}
        <div className="border border-slate-100 rounded-xl p-3.5 bg-slate-50 space-y-2">
          <div className="flex justify-between items-center">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-indigo-500" />
              <span className="text-xs font-bold text-indigo-700">Stage 2: AI Classification & Cleansing</span>
            </div>
            <span className="text-xs font-extrabold text-indigo-600">{s2Progress}%</span>
          </div>
          <div className="w-full bg-slate-200 h-2 rounded-full overflow-hidden">
            <div className="bg-indigo-600 h-full rounded-full transition-all duration-500" style={{ width: `${s2Progress}%` }}></div>
          </div>
        </div>

        {/* Stage 3 Progress Card */}
        <div className="border border-slate-100 rounded-xl p-3.5 bg-slate-50 space-y-2">
          <div className="flex justify-between items-center">
            <div className="flex items-center gap-2">
              <Network className="w-4 h-4 text-indigo-600" />
              <span className="text-xs font-bold text-slate-800">Stage 3: Target Schema Mapping</span>
            </div>
            <span className="text-xs font-extrabold text-indigo-600">{s3Progress}%</span>
          </div>
          <div className="w-full bg-slate-200 h-2 rounded-full overflow-hidden">
            <div className="bg-indigo-600 h-full rounded-full transition-all duration-500" style={{ width: `${s3Progress}%` }}></div>
          </div>
        </div>

        {/* Stage 4 Progress Card */}
        <div className="border border-slate-100 rounded-xl p-3.5 bg-slate-50 space-y-2">
          <div className="flex justify-between items-center">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald-600" />
              <span className="text-xs font-bold text-slate-800">Stage 4: Migration Gate Validation</span>
            </div>
            <span className="text-xs font-extrabold text-emerald-600">{s4Progress}%</span>
          </div>
          <div className="w-full bg-slate-200 h-2 rounded-full overflow-hidden">
            <div className="bg-emerald-500 h-full rounded-full transition-all duration-500" style={{ width: `${s4Progress}%` }}></div>
          </div>
        </div>
      </div>
    </div>
  );
};
export default ProgressCard;
