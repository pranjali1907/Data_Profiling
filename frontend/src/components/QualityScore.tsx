import React from 'react';
import { ArrowRight, ShieldCheck, Sparkles } from 'lucide-react';

interface QualityScoreProps {
  beforeScore: number;
  afterScore: number;
  hasApplied?: boolean;
}

export const QualityScore: React.FC<QualityScoreProps> = ({ 
  beforeScore, 
  afterScore,
  hasApplied = false
}) => {
  const getScoreColor = (score: number) => {
    if (score >= 90) return 'text-emerald-600 bg-emerald-50 border-emerald-200';
    if (score >= 70) return 'text-amber-600 bg-amber-50 border-amber-200';
    return 'text-rose-600 bg-rose-50 border-rose-200';
  };

  const diff = parseFloat((afterScore - beforeScore).toFixed(1));
  const improvement = Math.max(0, diff);

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
      <div className="flex items-center justify-between">
        <span className="text-[10px] uppercase font-extrabold tracking-wider text-slate-500">
          Quality Score Progression
        </span>
        {hasApplied && improvement > 0 ? (
          <span className="flex items-center gap-0.5 px-2 py-0.5 text-[10px] font-black rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
            +{improvement}% Improved
          </span>
        ) : !hasApplied && improvement > 0 ? (
          <span className="flex items-center gap-0.5 px-2 py-0.5 text-[10px] font-black rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200">
            <Sparkles className="w-3 h-3 text-indigo-500" /> +{improvement}% Potential
          </span>
        ) : (
          <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-slate-100 text-slate-600">
            {hasApplied ? "Completed" : "Initial Profiling"}
          </span>
        )}
      </div>

      <div className="flex items-center justify-around py-2">
        <div className="text-center space-y-1">
          <div className="text-[10px] text-slate-400 font-bold uppercase">
            {hasApplied ? "Initial" : "Before"}
          </div>
          <div className={`w-16 h-16 rounded-full border-2 flex items-center justify-center font-black text-lg ${getScoreColor(beforeScore)}`}>
            {beforeScore}%
          </div>
        </div>

        <div className="text-slate-300">
          <ArrowRight className="w-5 h-5" />
        </div>

        <div className="text-center space-y-1">
          <div className="text-[10px] text-slate-500 font-bold uppercase">
            {hasApplied ? "After Cleaning" : "Projected"}
          </div>
          <div className={`w-16 h-16 rounded-full border-2 flex items-center justify-center font-black text-lg shadow-sm ${getScoreColor(afterScore)}`}>
            {afterScore}%
          </div>
        </div>
      </div>

      <div className="text-[10px] text-slate-500 text-center font-semibold bg-slate-50 p-2.5 rounded-lg flex items-center justify-center gap-1.5 border border-slate-100">
        <ShieldCheck className="w-4 h-4 text-emerald-600 shrink-0" />
        {hasApplied 
          ? `Cleansing verified: ${improvement > 0 ? `quality increased by ${improvement}%` : 'dataset anomalies standardized'}.`
          : "Cleansing improves metrics by standardizing patterns and fixing anomalies."}
      </div>
    </div>
  );
};
export default QualityScore;
