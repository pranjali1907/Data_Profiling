import React from 'react';
import { ShieldCheck, CheckCircle2, XCircle, AlertTriangle, Download, FileText, Zap, Sparkles, Loader2, ChevronRight } from 'lucide-react';
import { StageStepper } from '../components/StageStepper';
import type { MigrationGateResponse, CleansingSuggestion } from '../types';

interface MigrationGateProps {
  migrationGate: MigrationGateResponse | null;
  jobId: string | null;
  datasetName: string | null;
  getDownloadCsvUrl: (jobId: string) => string;
  getDownloadExcelUrl: (jobId: string) => string;
  getDownloadReportUrl: (jobId: string) => string;
  suggestions?: CleansingSuggestion[] | null;
  onApplyCleansing?: (approvedIds: string[], rejectedIds: string[]) => void;
  isCleansingLoading?: boolean;
  hasAppliedCleansing?: boolean;
  onNavigate?: (stage: string) => void;
}

export const MigrationGate: React.FC<MigrationGateProps> = ({
  migrationGate,
  jobId,
  datasetName: _datasetName,
  getDownloadCsvUrl,
  getDownloadExcelUrl: _getDownloadExcelUrl,
  getDownloadReportUrl,
  suggestions,
  onApplyCleansing,
  isCleansingLoading,
  hasAppliedCleansing,
  onNavigate = () => {}
}) => {
  if (!migrationGate) return null;

  const handleAutoRemediate = () => {
    if (!onApplyCleansing || !suggestions || suggestions.length === 0) return;
    const toApprove = suggestions.filter(s => s.approved).map(s => s.issue_id);
    const approvedIds = toApprove.length > 0 ? toApprove : suggestions.map(s => s.issue_id);
    const rejectedIds = suggestions.map(s => s.issue_id).filter(id => !approvedIds.includes(id));
    onApplyCleansing(approvedIds, rejectedIds);
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'READY_FOR_MIGRATION':
        return (
          <span className="flex items-center gap-1.5 bg-emerald-50 text-emerald-700 border border-emerald-200 px-3 py-1 rounded-full text-xs font-black">
            <CheckCircle2 className="w-4 h-4" /> Ready for Migration
          </span>
        );
      case 'NEEDS_REVIEW':
        return (
          <span className="flex items-center gap-1.5 bg-amber-50 text-amber-700 border border-amber-200 px-3 py-1 rounded-full text-xs font-black">
            <AlertTriangle className="w-4 h-4" /> Needs Review
          </span>
        );
      default:
        return (
          <span className="flex items-center gap-1.5 bg-rose-50 text-rose-700 border border-rose-200 px-3 py-1 rounded-full text-xs font-black">
            <XCircle className="w-4 h-4" /> Migration Blocked
          </span>
        );
    }
  };

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-6">
      <StageStepper 
        currentStage="gate" 
        onNavigate={onNavigate} 
        hasAppliedCleansing={hasAppliedCleansing}
        migrationScore={migrationGate.readiness_score}
      />

      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center gap-2 text-xs font-extrabold text-indigo-600 uppercase tracking-wider">
            <ShieldCheck className="w-4 h-4" /> Stage 4 — Pre-Migration Validation Gate
          </div>
          <h2 className="text-2xl font-black text-slate-900 tracking-tight mt-1">
            Migration Readiness Pre-Flight Checklist
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Automated pre-flight verification gate validating 1:1 type-specific constraints, unique primary keys, and data integrity.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {getStatusBadge(migrationGate.gate_status)}
          <button
            type="button"
            onClick={() => onNavigate('preview')}
            className="flex items-center gap-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 font-extrabold text-xs px-3.5 py-1.5 rounded-lg transition-colors cursor-pointer"
          >
            <span>Preview Data</span>
            <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Migration Readiness Score Gauge */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm flex flex-col justify-between space-y-4">
          <div className="text-xs uppercase font-extrabold text-slate-500 tracking-wider">
            Migration Readiness Score
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-5xl font-black text-slate-900">
              {migrationGate.readiness_score}%
            </span>
            <span className="text-xs font-extrabold text-slate-400">Target Pass: 90%</span>
          </div>
          <div className="w-full bg-slate-100 rounded-full h-2.5 overflow-hidden">
            <div
              className={`h-full transition-all ${
                migrationGate.readiness_score >= 90
                  ? 'bg-emerald-500'
                  : migrationGate.readiness_score >= 70
                    ? 'bg-amber-500'
                    : 'bg-rose-500'
              }`}
              style={{ width: `${migrationGate.readiness_score}%` }}
            />
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm flex flex-col justify-between space-y-4">
          <div className="text-xs uppercase font-extrabold text-slate-500 tracking-wider">
            Pre-Flight Checklist Metrics
          </div>
          <div className="grid grid-cols-3 gap-2 text-xs font-bold">
            <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-100 text-center">
              <span className="text-slate-400 block text-[9px] uppercase font-bold">Passed</span>
              <span className="text-emerald-600 text-lg font-black">{migrationGate.passed_checks}</span>
            </div>
            <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-100 text-center">
              <span className="text-slate-400 block text-[9px] uppercase font-bold">Warnings</span>
              <span className="text-amber-600 text-lg font-black">{migrationGate.warnings_count ?? migrationGate.checks.filter(c => c.status === 'Warning').length}</span>
            </div>
            <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-100 text-center">
              <span className="text-slate-400 block text-[9px] uppercase font-bold">Failed</span>
              <span className="text-rose-600 text-lg font-black">{migrationGate.failed_checks}</span>
            </div>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm flex flex-col justify-between space-y-3">
          <div className="text-xs uppercase font-extrabold text-slate-500 tracking-wider">
            Target System Export Actions
          </div>
          {jobId ? (
            <div className="space-y-2">
              <a
                href={getDownloadCsvUrl(jobId)}
                download
                className="w-full flex items-center justify-center gap-2 bg-indigo-600 hover:bg-indigo-700 text-white py-2 rounded-lg text-xs font-extrabold transition-all shadow-sm"
              >
                <Download className="w-3.5 h-3.5" /> Export Cleaned CSV
              </a>
              <a
                href={getDownloadReportUrl(jobId)}
                download
                className="w-full flex items-center justify-center gap-2 bg-slate-100 hover:bg-slate-200 text-slate-800 py-2 rounded-lg text-xs font-extrabold transition-all"
              >
                <FileText className="w-3.5 h-3.5" /> Download Executive Gate Summary
              </a>
            </div>
          ) : (
            <div className="text-xs text-slate-400">No active job</div>
          )}
        </div>
      </div>

      {/* Auto-Remediate Action Banner */}
      {onApplyCleansing && (migrationGate.failed_checks > 0 || migrationGate.readiness_score < 100) && (
        <div className="bg-gradient-to-r from-amber-50 via-indigo-50 to-blue-50 border border-indigo-200 rounded-xl p-5 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 shadow-sm">
          <div className="space-y-1">
            <div className="flex items-center gap-2 text-indigo-950 font-black text-sm">
              <Zap className="w-4 h-4 text-amber-500 fill-amber-500" />
              Optimize Migration Readiness Score
            </div>
            <p className="text-xs text-indigo-900 leading-relaxed">
              {migrationGate.failed_checks > 0 ? (
                <>
                  <strong>{migrationGate.failed_checks} constraint check{migrationGate.failed_checks > 1 ? 's' : ''} failing</strong>. Auto-remediate by executing approved cleansing recommendations (handling missing values, deduplicating keys, fixing formatting) to achieve optimal 100% readiness.
                </>
              ) : (
                <>
                  Dataset satisfies threshold requirements. Run auto-remediation to resolve remaining warnings and achieve a flawless 100% pre-flight score.
                </>
              )}
            </p>
          </div>
          <button
            type="button"
            onClick={handleAutoRemediate}
            disabled={isCleansingLoading || !suggestions?.length}
            className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-extrabold text-xs px-4 py-2.5 rounded-lg transition-all shadow shrink-0 cursor-pointer"
          >
            {isCleansingLoading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" /> Remediating & Recalculating Gate...
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4" /> ⚡ Auto-Remediate to 100% Readiness
              </>
            )}
          </button>
        </div>
      )}

      {/* Celebratory Banner when 100% is reached */}
      {hasAppliedCleansing && migrationGate.readiness_score === 100 && (
        <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-emerald-800">
          <div className="flex items-center gap-2.5">
            <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
            <div className="text-xs">
              <span className="font-extrabold">Optimal Migration Readiness Achieved!</span> Dataset has been successfully cleansed and satisfies all pre-flight constraints (100% Readiness).
            </div>
          </div>
          <span className="px-2.5 py-1 bg-emerald-100 text-emerald-800 rounded text-[11px] font-black uppercase tracking-wider self-start sm:self-auto">
            Gate Status: PASSED (100%)
          </span>
        </div>
      )}

      {/* Alert Banner if any failed checks with Inline Auto-Remediate Button */}
      {migrationGate.failed_checks > 0 && (
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-5 flex flex-col lg:flex-row items-start lg:items-center justify-between gap-4 text-rose-800 shadow-sm">
          <div className="flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
            <div className="text-xs space-y-1">
              <div className="font-extrabold text-rose-900 text-sm">
                {migrationGate.failed_checks} Pre-Flight Constraint Violation{migrationGate.failed_checks > 1 ? 's' : ''} Detected
              </div>
              <div className="text-rose-700 leading-relaxed">
                {migrationGate.checks.filter(c => c.status === 'Fail').map(c => `'${c.field_name}' (${c.check_type})`).join(', ')} failed validation because the raw dataset contains corrupted string placeholders (like <code>'ERROR'</code> and <code>'UNKNOWN'</code>) inside numeric, currency, and date columns.
              </div>
            </div>
          </div>
          {onApplyCleansing && (
            <button
              type="button"
              onClick={handleAutoRemediate}
              disabled={isCleansingLoading || !suggestions?.length}
              className="flex items-center gap-2 bg-rose-600 hover:bg-rose-700 disabled:opacity-50 text-white font-extrabold text-xs px-4 py-2.5 rounded-lg transition-all shadow shrink-0 cursor-pointer self-start lg:self-auto"
            >
              {isCleansingLoading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" /> Remediating Violations...
                </>
              ) : (
                <>
                  <Zap className="w-4 h-4" /> ⚡ Auto-Remediate to 100% Pass
                </>
              )}
            </button>
          )}
        </div>
      )}

      {/* Checklist Table - 1:1 Type-Specific Verification Per Column */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden p-6 space-y-4">
        <div>
          <h3 className="text-sm font-extrabold text-slate-800 tracking-tight">
            Pre-Flight Validation Gate Checklist Items ({migrationGate.checks.length} Columns Total)
          </h3>
          <p className="text-[11px] text-slate-400 font-semibold mt-1">
            1:1 Type-Specific Data Conformance Validation — each column is directly validated against its specific data type and domain rules.
          </p>
        </div>

        <div className="overflow-x-auto border border-slate-100 rounded-lg">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 font-bold text-slate-500 text-left uppercase tracking-wider">
              <tr>
                <th className="px-4 py-3">Target Field</th>
                <th className="px-4 py-3">Type-Specific Check</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Failing Rows</th>
                <th className="px-4 py-3">Diagnostic Message</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-slate-100 font-medium text-slate-700">
              {migrationGate.checks.map((item) => (
                <tr key={item.check_id} className="hover:bg-slate-50/50">
                  <td className="px-4 py-3 font-extrabold text-slate-900">
                    <span className="font-mono text-xs font-black text-indigo-950">{item.field_name}</span>
                  </td>
                  <td className="px-4 py-3">
                    <span className="inline-block bg-slate-100 text-slate-700 font-bold px-2 py-0.5 rounded text-[11px] border border-slate-200">
                      {item.check_type}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`px-2.5 py-1 rounded text-[10px] font-extrabold border ${
                        item.status === 'Pass'
                          ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                          : item.status === 'Warning'
                            ? 'bg-amber-50 text-amber-700 border-amber-200'
                            : 'bg-rose-50 text-rose-700 border-rose-200'
                      }`}
                    >
                      {item.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-bold text-slate-800">{item.failing_rows_count}</td>
                  <td className="px-4 py-3 text-slate-600 max-w-md truncate" title={item.message}>
                    {item.message}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
export default MigrationGate;