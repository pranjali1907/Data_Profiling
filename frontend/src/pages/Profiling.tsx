import React from 'react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  PieChart, 
  Pie, 
  Cell 
} from 'recharts';
import { ChevronRight, Sparkles } from 'lucide-react';
import { StageStepper } from '../components/StageStepper';
import type { ProfilingResults } from '../types';

interface ProfilingProps {
  profiling: ProfilingResults | null;
  onNavigate?: (stage: string) => void;
  hasAppliedCleansing?: boolean;
}

const COLORS = ['#6366f1', '#a855f7', '#34d399', '#f59e0b', '#f43f5e', '#64748b'];

export const Profiling: React.FC<ProfilingProps> = ({ 
  profiling,
  onNavigate = () => {},
  hasAppliedCleansing = false
}) => {
  if (!profiling) return null;

  const profiles = profiling.column_profiles;

  // Chart Data 1: Missing values by column
  const missingData = profiles
    .map(p => ({
      name: p.column,
      missing: p.missing_values,
      pct: p.missing_percentage
    }))
    .filter(p => p.missing > 0);

  // Chart Data 2: Logical Type distribution
  const typeCounts: Record<string, number> = {};
  profiles.forEach(p => {
    typeCounts[p.logical_type] = (typeCounts[p.logical_type] || 0) + 1;
  });
  const typeData = Object.keys(typeCounts).map(k => ({
    name: k,
    value: typeCounts[k]
  }));

  const getStatusPill = (pct: number) => {
    if (pct === 0) return 'bg-emerald-50 text-emerald-700 border-emerald-100';
    if (pct < 15) return 'bg-amber-50 text-amber-700 border-amber-100';
    return 'bg-rose-50 text-rose-700 border-rose-100';
  };

  return (
    <div className="p-8 space-y-6 max-w-6xl mx-auto">
      <StageStepper 
        currentStage="profiling" 
        onNavigate={onNavigate} 
        hasAppliedCleansing={hasAppliedCleansing} 
      />

      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 border-b border-slate-200 pb-4">
        <div>
          <h2 className="text-xl font-black text-slate-800 tracking-tight">Stage 1 — Data Quality & Profiling Results</h2>
          <p className="text-xs text-slate-500 mt-1">
            Detailed statistical metrics and quality indicators collected during deterministic scan.
          </p>
        </div>
        <button
          type="button"
          onClick={() => onNavigate('classification')}
          className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-700 text-white font-extrabold text-xs px-4 py-2.5 rounded-xl shadow-sm transition-all cursor-pointer shrink-0"
        >
          <Sparkles className="w-4 h-4" />
          <span>Proceed to Stage 2: AI Cleansing</span>
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>

      {/* Grid of charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Chart 1: Missing values */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
          <h3 className="text-xs font-extrabold uppercase text-slate-500 tracking-wider">Missing Values by Column</h3>
          <div className="h-64">
            {missingData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={missingData}>
                  <XAxis dataKey="name" stroke="#94a3b8" fontSize={9} tickLine={false} />
                  <YAxis stroke="#94a3b8" fontSize={9} tickLine={false} />
                  <Tooltip 
                    contentStyle={{ background: '#0f172a', color: '#fff', fontSize: 10, borderRadius: 8 }} 
                  />
                  <Bar dataKey="missing" fill="#6366f1" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-400 font-semibold">
                🎉 No missing cells detected in the entire dataset!
              </div>
            )}
          </div>
        </div>

        {/* Chart 2: Data type distribution */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
          <h3 className="text-xs font-extrabold uppercase text-slate-500 tracking-wider">Logical Type Distribution</h3>
          <div className="h-64 flex items-center justify-center">
            <div className="w-1/2 h-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={typeData}
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={80}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {typeData.map((_, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ fontSize: 10, borderRadius: 8 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="w-1/2 space-y-2 font-semibold text-xs text-slate-700">
              {typeData.map((type, idx) => (
                <div key={type.name} className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded" style={{ backgroundColor: COLORS[idx % COLORS.length] }}></div>
                  <span>{type.name}: {type.value} {type.value === 1 ? 'column' : 'columns'}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Columns details profiling table */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden p-6 space-y-4">
        <h3 className="text-sm font-extrabold text-slate-800 tracking-tight">Columns Profile Summary</h3>
        <div className="overflow-x-auto border border-slate-100 rounded-lg">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 font-bold text-slate-500 text-left uppercase tracking-wider">
              <tr>
                <th className="px-4 py-3">Column Name</th>
                <th className="px-4 py-3">Physical Type</th>
                <th className="px-4 py-3">Missing</th>
                <th className="px-4 py-3">Unique</th>
                <th className="px-4 py-3">Quality Score</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Sample Values</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-slate-100 font-medium text-slate-700">
              {profiles.map((p, idx) => {
                const quality = 100 - Math.round(p.missing_percentage);
                return (
                  <tr key={idx} className="hover:bg-slate-50/50">
                    <td className="px-4 py-3 font-extrabold text-slate-800">{p.column}</td>
                    <td className="px-4 py-3">
                      <code className="bg-slate-100 px-1.5 py-0.5 rounded text-[10px] font-mono text-slate-650">
                        {p.pandas_dtype}
                      </code>
                    </td>
                    <td className="px-4 py-3 text-slate-500">
                      {p.missing_values.toLocaleString()} ({p.missing_percentage}%)
                    </td>
                    <td className="px-4 py-3 text-slate-500">{p.unique_values.toLocaleString()}</td>
                    <td className="px-4 py-3 font-extrabold text-slate-800">{quality}%</td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] border font-bold ${getStatusPill(p.missing_percentage)}`}>
                        {p.missing_percentage === 0 ? 'Good' : p.missing_percentage < 15 ? 'Warning' : 'Critical'}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-[10px] text-slate-550 max-w-xs truncate" title={p.sample_values.join(', ')}>
                      {p.sample_values.join(', ') || '—'}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
export default Profiling;
