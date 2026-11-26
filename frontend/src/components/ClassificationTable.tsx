import React from 'react';
import { Sparkles, ShieldAlert, CheckCircle2, Play, Loader2 } from 'lucide-react';
import type { SemanticMapping, CleansingSuggestion } from '../types';

interface ClassificationTableProps {
  classifications: SemanticMapping[];
  suggestions?: CleansingSuggestion[] | null;
  onApplyColumn?: (columnName: string) => void;
  isCleansingLoading?: boolean;
  hasAppliedCleansing?: boolean;
}

export const ClassificationTable: React.FC<ClassificationTableProps> = ({ 
  classifications,
  suggestions,
  onApplyColumn,
  isCleansingLoading,
  hasAppliedCleansing
}) => {
  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'Rule-Based':
        return (
          <span className="flex items-center gap-1 w-max px-2.5 py-0.5 text-[10px] font-bold rounded bg-slate-50 text-slate-700 border border-slate-200">
            <CheckCircle2 className="w-3 h-3 text-slate-500" /> Deterministic
          </span>
        );
      case 'Needs Review':
        return (
          <span className="flex items-center gap-1 w-max px-2.5 py-0.5 text-[10px] font-bold rounded bg-rose-50 text-rose-700 border border-rose-150">
            <ShieldAlert className="w-3 h-3 text-rose-500" /> Needs Review
          </span>
        );
      default:
        return (
          <span className="flex items-center gap-1 w-max px-2.5 py-0.5 text-[10px] font-bold rounded bg-indigo-50 text-indigo-700 border border-indigo-150">
            <Sparkles className="w-3 h-3 text-indigo-500" /> AI Classification
          </span>
        );
    }
  };

  const getColSuggestionsCount = (colName: string, predType: string) => {
    if (!suggestions) return 0;
    return suggestions.filter(s => 
      s.column === colName || 
      (predType === 'IDENTIFIER' && s.column === 'Dataset')
    ).length;
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden p-6 space-y-4">
      <div>
        <h3 className="text-sm font-extrabold text-slate-800 tracking-tight">Stage 2 — AI Semantic Classification & Cleansing Rules</h3>
        <p className="text-[11px] text-slate-400 font-semibold mt-1">
          Displays inferred semantic roles and data types with executable cleansing recommendations for each column.
        </p>
      </div>

      <div className="overflow-x-auto border border-slate-100 rounded-lg">
        <table className="min-w-full divide-y divide-slate-200 text-xs">
          <thead className="bg-slate-50 font-bold text-slate-500 text-left uppercase tracking-wider">
            <tr>
              <th className="px-4 py-3">Column Name</th>
              <th className="px-4 py-3">Semantic Role / Logical Type</th>
              <th className="px-4 py-3">Confidence</th>
              <th className="px-4 py-3">Inference Engine</th>
              <th className="px-4 py-3">Explanation</th>
              <th className="px-4 py-3">Recommended Clean Rule & Action</th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-slate-100 font-medium text-slate-700">
            {classifications.length > 0 ? (
              classifications.map((item, idx) => {
                const issueCount = getColSuggestionsCount(item.column, item.predicted_type);
                return (
                  <tr key={idx} className="hover:bg-slate-50/50">
                    <td className="px-4 py-3 font-extrabold text-slate-800">{item.column}</td>
                    <td className="px-4 py-3">
                      <code className="bg-indigo-50 text-indigo-700 px-2 py-0.5 rounded text-[11px] font-black font-mono">
                        {item.predicted_type}
                      </code>
                    </td>
                    <td className="px-4 py-3">
                      <span className="font-extrabold text-indigo-600">
                        {Math.round(item.confidence * 100)}%
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      {getStatusBadge(item.status)}
                    </td>
                    <td className="px-4 py-3 text-slate-500 font-medium max-w-xs truncate" title={item.reason}>
                      {item.reason}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-between gap-3">
                        <span className="text-slate-600 font-medium text-[11px]">{item.suggested_action}</span>
                        {hasAppliedCleansing ? (
                          <span className="inline-flex items-center gap-1 text-[10px] font-black text-emerald-700 bg-emerald-50 border border-emerald-200 px-2 py-0.5 rounded-full shrink-0">
                            <CheckCircle2 className="w-3 h-3 text-emerald-600" /> Optimized
                          </span>
                        ) : issueCount > 0 && onApplyColumn ? (
                          <button
                            type="button"
                            onClick={() => onApplyColumn(item.column)}
                            disabled={isCleansingLoading}
                            className="inline-flex items-center gap-1.5 text-[10px] font-black text-indigo-700 bg-indigo-50 hover:bg-indigo-100 border border-indigo-200 px-2.5 py-1 rounded-md transition-all shadow-2xs shrink-0 cursor-pointer disabled:opacity-50"
                            title={`Perform recommendation for ${item.column} (${issueCount} items)`}
                          >
                            {isCleansingLoading ? (
                              <Loader2 className="w-3 h-3 animate-spin text-indigo-600" />
                            ) : (
                              <Play className="w-2.5 h-2.5 fill-indigo-600 text-indigo-600" />
                            )}
                            Perform ({issueCount})
                          </button>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                );
              })
            ) : (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-slate-400 font-semibold">
                  No semantic mappings loaded.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="callout bg-indigo-50/30 border border-indigo-100 rounded-lg p-3 text-[10px] text-indigo-900 leading-relaxed">
        <strong>💡 Heuristics & Inference Strategy</strong><br />
        AI-assisted classification uses data patterns, statistical analysis, validation rules, and LLM reasoning to infer column semantics and recommend actionable data-quality operations.
      </div>
    </div>
  );
};
export default ClassificationTable;