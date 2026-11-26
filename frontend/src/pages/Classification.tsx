import React, { useState } from 'react';
import { Sparkles, CheckSquare, Layers, Cpu, Zap, CheckCircle2, Loader2, ChevronRight } from 'lucide-react';
import { ClassificationTable } from '../components/ClassificationTable';
import { IssueTable } from '../components/IssueTable';
import { StageStepper } from '../components/StageStepper';
import type { SemanticMapping, CleansingSuggestion } from '../types';

interface ClassificationProps {
  classifications: SemanticMapping[] | null;
  suggestions: CleansingSuggestion[] | null;
  onApplyCleansing: (approvedIds: string[], rejectedIds: string[]) => void;
  isCleansingLoading: boolean;
  hasAppliedCleansing: boolean;
  onNavigate?: (stage: string) => void;
}

export const Classification: React.FC<ClassificationProps> = ({ 
  classifications,
  suggestions,
  onApplyCleansing,
  isCleansingLoading,
  hasAppliedCleansing,
  onNavigate = () => {}
}) => {
  const [activeSubTab, setActiveSubTab] = useState<'classifications' | 'cleansing'>('classifications');

  if (!classifications) return null;

  const actionableCount = suggestions ? suggestions.filter(s => s.approved).length || suggestions.length : 0;

  const handlePerformAll = () => {
    if (!suggestions || suggestions.length === 0) return;
    const toApprove = suggestions.filter(s => s.approved).map(s => s.issue_id);
    const approvedIds = toApprove.length > 0 ? toApprove : suggestions.map(s => s.issue_id);
    const rejectedIds = suggestions.map(s => s.issue_id).filter(id => !approvedIds.includes(id));
    onApplyCleansing(approvedIds, rejectedIds);
  };

  const handleApplyColumn = (colName: string) => {
    if (!suggestions || suggestions.length === 0) return;
    const cls = classifications.find(c => c.column === colName);
    const isId = cls?.predicted_type === 'IDENTIFIER';
    
    const colIssueIds = suggestions
      .filter(s => s.column === colName || (isId && s.column === 'Dataset'))
      .map(s => s.issue_id);
    
    const alreadyApproved = suggestions.filter(s => s.approved).map(s => s.issue_id);
    const newApproved = Array.from(new Set([...alreadyApproved, ...colIssueIds]));
    const rejectedIds = suggestions.map(s => s.issue_id).filter(id => !newApproved.includes(id));
    
    onApplyCleansing(newApproved, rejectedIds);
  };

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-6">
      <StageStepper 
        currentStage="classification" 
        onNavigate={onNavigate} 
        hasAppliedCleansing={hasAppliedCleansing} 
      />

      {/* Header & Sub-Tab Navigation */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-slate-200 pb-5">
        <div>
          <div className="flex items-center gap-2 text-xs font-extrabold text-indigo-600 uppercase tracking-wider">
            <Sparkles className="w-4 h-4" /> Stage 2 — AI Classification & Cleansing
          </div>
          <h2 className="text-2xl font-black text-slate-900 tracking-tight mt-1">
            Universal AI Semantic Classification & Cleansing
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            AI-powered semantic role predictions, domain format inference, and Human-in-the-Loop cell corrections.
          </p>
        </div>

        {/* LLM Model Provider Badge & Quick Advance */}
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => onNavigate('schema')}
            className="flex items-center gap-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 font-extrabold text-xs px-3.5 py-1.5 rounded-lg transition-colors cursor-pointer"
          >
            <span>Skip to Stage 3: Schema</span>
            <ChevronRight className="w-3.5 h-3.5" />
          </button>
          <div className="flex items-center gap-2 bg-indigo-50 border border-indigo-150 px-3.5 py-1.5 rounded-full text-xs font-extrabold text-indigo-700">
            <Cpu className="w-4 h-4 text-indigo-600 animate-pulse" />
            <span>Single-Pass Batch LLM Engine</span>
          </div>
        </div>
      </div>

      {/* Hero Recommendation Action Banner */}
      <div className="bg-gradient-to-r from-indigo-50 via-blue-50 to-indigo-50 border border-indigo-200 rounded-xl p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 shadow-sm">
        <div className="space-y-1">
          <div className="flex items-center gap-2 text-indigo-950 font-black text-sm">
            <Sparkles className="w-4 h-4 text-indigo-600" />
            One-Click Data Cleansing & Migration Optimization
          </div>
          <p className="text-xs text-indigo-700">
            {hasAppliedCleansing ? (
              <span className="font-semibold text-emerald-700">
                ✓ Recommendations successfully executed! All approved imputations, deduplications, and formatting fixes have been applied to optimize dataset quality and migration readiness. Auto-advancing to Stage 3...
              </span>
            ) : (
              <span>
                <strong>{actionableCount} recommended cleansing operations ready to apply</strong>. Standardize categorical casings, impute missing values/placeholders, and eliminate duplicate keys.
              </span>
            )}
          </p>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={handlePerformAll}
            disabled={isCleansingLoading || !suggestions?.length}
            className={`flex items-center gap-2 font-extrabold text-xs px-4 py-2.5 rounded-lg transition-all shadow-sm cursor-pointer disabled:opacity-50 ${
              hasAppliedCleansing
                ? 'bg-emerald-600 hover:bg-emerald-700 text-white'
                : 'bg-indigo-600 hover:bg-indigo-700 text-white'
            }`}
          >
            {isCleansingLoading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" /> Performing Recommendations...
              </>
            ) : hasAppliedCleansing ? (
              <>
                <CheckCircle2 className="w-4 h-4" /> Re-apply All ({actionableCount})
              </>
            ) : (
              <>
                <Zap className="w-4 h-4" /> Perform All Recommendations ({actionableCount})
              </>
            )}
          </button>

          {hasAppliedCleansing && (
            <button
              type="button"
              onClick={() => onNavigate('schema')}
              className="flex items-center gap-1.5 font-extrabold text-xs px-4 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white shadow-sm transition-all cursor-pointer"
            >
              <span>Next: Stage 3</span>
              <ChevronRight className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>

      {/* Sub-Tab Selector */}
      <div className="flex gap-3 border-b border-slate-200">
        <button
          onClick={() => setActiveSubTab('classifications')}
          className={`flex items-center gap-2 px-5 py-2.5 text-xs font-extrabold transition-all border-b-2 ${
            activeSubTab === 'classifications'
              ? 'border-indigo-600 text-indigo-600 bg-indigo-50/50'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Layers className="w-4 h-4" /> AI Column Roles ({classifications.length})
        </button>

        <button
          onClick={() => setActiveSubTab('cleansing')}
          className={`flex items-center gap-2 px-5 py-2.5 text-xs font-extrabold transition-all border-b-2 ${
            activeSubTab === 'cleansing'
              ? 'border-indigo-600 text-indigo-600 bg-indigo-50/50'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <CheckSquare className="w-4 h-4" /> Cleansing Recommendations ({suggestions ? suggestions.length : 0})
        </button>
      </div>

      {/* View Content */}
      {activeSubTab === 'classifications' ? (
        <ClassificationTable 
          classifications={classifications} 
          suggestions={suggestions}
          onApplyColumn={handleApplyColumn}
          isCleansingLoading={isCleansingLoading}
          hasAppliedCleansing={hasAppliedCleansing}
        />
      ) : (
        <IssueTable 
          suggestions={suggestions || []} 
          onApply={onApplyCleansing} 
          isLoading={isCleansingLoading}
          hasApplied={hasAppliedCleansing}
        />
      )}
    </div>
  );
};
export default Classification;