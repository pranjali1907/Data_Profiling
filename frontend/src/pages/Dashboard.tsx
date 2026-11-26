import React from 'react';
import { 
  Database, 
  Grid, 
  ShieldAlert, 
  Trash2, 
  AlertCircle, 
  ChevronRight, 
  Sparkles 
} from 'lucide-react';
import { KpiCard } from '../components/KpiCard';
import { QualityScore } from '../components/QualityScore';
import type { ProfilingResults, SemanticMapping, CleansingSuggestion } from '../types';

interface DashboardProps {
  profiling: ProfilingResults | null;
  classifications: SemanticMapping[] | null;
  suggestions: CleansingSuggestion[] | null;
  setActiveTab: (tab: string) => void;
  changesCount: number;
}

export const Dashboard: React.FC<DashboardProps> = ({
  profiling,
  classifications,
  suggestions,
  setActiveTab,
  changesCount
}) => {
  if (!profiling) return null;

  const totalRows = profiling.rows;
  const totalCols = profiling.columns;
  const currentScore = profiling.quality_score;
  const initialScore = profiling.initial_quality_score ?? currentScore;
  const missingCount = profiling.total_missing_values;
  const duplicateCount = profiling.duplicate_rows;
  const issuesCount = suggestions ? suggestions.length : profiling.anomalies.length;
  
  const resolvedCount = changesCount;
  const remainingCount = Math.max(0, issuesCount - resolvedCount);
  const hasApplied = resolvedCount > 0 || (profiling.has_applied_cleansing ?? false);

  let beforeScore = initialScore;
  let afterScore = currentScore;

  if (hasApplied) {
    beforeScore = initialScore;
    afterScore = currentScore;
  } else {
    beforeScore = currentScore;
    // Calculate projected potential score
    const approvedSuggestionsCount = suggestions ? suggestions.filter(s => s.approved).length : 0;
    const potentialImprovement = issuesCount > 0 ? (approvedSuggestionsCount / issuesCount) * (100.0 - currentScore) * 0.8 : 0;
    afterScore = Math.min(100.0, parseFloat((currentScore + potentialImprovement).toFixed(1)));
  }


  return (
    <div className="p-8 space-y-8 max-w-6xl mx-auto">
      {/* Overview Banner */}
      <div className="flex items-center justify-between bg-slate-900 text-white rounded-2xl p-6 shadow-sm">
        <div className="space-y-1">
          <span className="text-[10px] text-indigo-400 font-extrabold uppercase tracking-widest block">Quality Pipeline Status</span>
          <h2 className="text-xl font-black tracking-tight text-white">Completed & Ready for Cleansing</h2>
          <p className="text-[11px] text-slate-400 font-semibold">
            Stage 1 rule profiling and Stage 2 AI semantic analysis run successfully.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setActiveTab('classification')}
            className="flex items-center gap-1.5 bg-indigo-600 hover:bg-indigo-750 text-white px-4 py-2 rounded-lg text-xs font-bold shadow-sm transition-colors cursor-pointer"
          >
            Review Cleansing <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* KPI Cards Row */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <KpiCard
          title="Total Rows"
          value={totalRows.toLocaleString()}
          subtext="Full dataset"
          icon={Database}
          color="slate"
        />
        <KpiCard
          title="Columns"
          value={totalCols}
          subtext="Variables profiled"
          icon={Grid}
          color="slate"
        />
        <KpiCard
          title="Quality Score"
          value={`${currentScore}%`}
          subtext={resolvedCount > 0 ? "Post-Cleansing rating" : "Initial rating"}
          icon={AlertCircle}
          color={currentScore >= 80 ? 'emerald' : currentScore >= 60 ? 'amber' : 'rose'}
        />
        <KpiCard
          title="Issues Detected"
          value={issuesCount}
          subtext="Flagged occurrences"
          icon={ShieldAlert}
          color="rose"
        />
        <KpiCard
          title="Missing Values"
          value={missingCount}
          subtext="Empty cell count"
          icon={AlertCircle}
          color="amber"
        />
        <KpiCard
          title="Duplicates"
          value={duplicateCount}
          subtext="Redundant records"
          icon={Trash2}
          color="slate"
        />
      </div>

      {/* Main Grid Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Radial Progress Dial */}
        <div className="lg:col-span-1 space-y-6">
          <QualityScore beforeScore={beforeScore} afterScore={afterScore} hasApplied={hasApplied} />
          
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
            <h4 className="text-xs font-extrabold uppercase text-slate-500 tracking-wider">Quality Improvements</h4>
            <div className="space-y-3 font-semibold text-xs text-slate-700">
              <div className="flex justify-between">
                <span className="text-slate-500">Quality score:</span>
                <span className="font-extrabold">{currentScore}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Resolved issues:</span>
                <span className="text-emerald-650 font-extrabold">+{resolvedCount} applied</span>
              </div>

              <div className="flex justify-between">
                <span className="text-slate-500">Remaining items:</span>
                <span className="text-rose-600 font-extrabold">{remainingCount} left</span>
              </div>
            </div>
          </div>
        </div>

        {/* Right Stage checklists */}
        <div className="lg:col-span-2 space-y-6">
          {/* Stage 1 Checklist card */}
          <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-4">
            <div className="flex items-center gap-2 pb-2 border-b border-slate-100">
              <Database className="w-5 h-5 text-indigo-500" />
              <h3 className="text-sm font-extrabold text-slate-800 tracking-tight">Stage 1 — Rule-Based Data Profiling</h3>
            </div>
            
            <p className="text-xs text-slate-500">
              Calculates cell statistics, empty counts, ranges, standard deviations, and detects structural formatting issues.
            </p>

            <div className="grid grid-cols-2 gap-4 text-xs font-semibold text-slate-700">
              <div className="bg-slate-50 p-3 rounded-lg border border-slate-100">
                <span className="text-slate-400 block text-[9px] uppercase font-bold">Uniqueness Range</span>
                <span className="font-extrabold">0% - 100% evaluated</span>
              </div>
              <div className="bg-slate-50 p-3 rounded-lg border border-slate-100">
                <span className="text-slate-400 block text-[9px] uppercase font-bold">Numeric Outliers</span>
                <span className="font-extrabold">{profiling.anomalies.filter(a => a.anomaly_type === 'Outlier').length} detected</span>
              </div>
            </div>
          </div>

          {/* Stage 2 Checklist card */}
          <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-4">
            <div className="flex items-center gap-2 pb-2 border-b border-slate-100">
              <Sparkles className="w-5 h-5 text-indigo-650" />
              <h3 className="text-sm font-extrabold text-slate-800 tracking-tight">Stage 2 — AI Semantic Classification & Cleansing</h3>
            </div>

            <p className="text-xs text-slate-500">
              Identifies columns semantic roles (EMAIL, PHONE, DATE) using data distributions and triggers standardization rules.
            </p>

            <div className="grid grid-cols-2 gap-4 text-xs font-semibold text-slate-700">
              <div className="bg-slate-50 p-3 rounded-lg border border-slate-100">
                <span className="text-slate-400 block text-[9px] uppercase font-bold">Classified variables</span>
                <span className="font-extrabold">
                  {classifications ? classifications.length : 0} columns mapped
                </span>
              </div>
              <div className="bg-slate-50 p-3 rounded-lg border border-slate-100">
                <span className="text-slate-400 block text-[9px] uppercase font-bold">Cleansing recommendations</span>
                <span className="font-extrabold">
                  {suggestions ? suggestions.length : 0} suggestions generated
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Action buttons footer */}
      <div className="flex flex-wrap gap-4 pt-4 justify-center border-t border-slate-200">
        <button
          onClick={() => setActiveTab('classification')}
          className="flex items-center gap-2 bg-indigo-50 hover:bg-indigo-100 text-indigo-750 px-5 py-3 rounded-xl border border-indigo-150 text-xs font-extrabold transition-colors shadow-sm"
        >
          <Sparkles className="w-4 h-4" /> Stage 2 AI Classification & Cleansing
        </button>
        <button
          onClick={() => setActiveTab('schema')}
          className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-700 text-white px-5 py-3 rounded-xl text-xs font-extrabold transition-colors shadow-sm"
        >
          <Grid className="w-4 h-4" /> Stage 3 Target Schema Mapping
        </button>
        <button
          onClick={() => setActiveTab('gate')}
          className="flex items-center gap-2 bg-emerald-600 hover:bg-emerald-700 text-white px-5 py-3 rounded-xl text-xs font-extrabold transition-colors shadow-sm"
        >
          <ShieldAlert className="w-4 h-4" /> Stage 4 Migration Gate
        </button>
      </div>
    </div>
  );
};
export default Dashboard;
