import React, { useState } from 'react';
import { ShieldCheck, Search, Filter } from 'lucide-react';
import type { CleansingSuggestion } from '../types';

interface IssueTableProps {
  suggestions: CleansingSuggestion[];
  onApply: (approvedIds: string[], rejectedIds: string[]) => void;
  isLoading: boolean;
  hasApplied: boolean;
}

export const IssueTable: React.FC<IssueTableProps> = ({ 
  suggestions, 
  onApply, 
  isLoading,
  hasApplied
}) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [severityFilter, setSeverityFilter] = useState('All');
  const [columnFilter, setColumnFilter] = useState('All');
  const [issueTypeFilter, setIssueTypeFilter] = useState('All');
  
  // Track check state locally
  const [approvedIds, setApprovedIds] = useState<string[]>(
    suggestions.filter(s => s.approved).map(s => s.issue_id)
  );

  React.useEffect(() => {
    setApprovedIds(suggestions.filter(s => s.approved).map(s => s.issue_id));
  }, [suggestions]);

  // Available unique columns and issue types
  const uniqueColumns = React.useMemo(() => {
    return Array.from(new Set(suggestions.map(s => s.column))).sort();
  }, [suggestions]);

  const uniqueIssueTypes = React.useMemo(() => {
    return Array.from(new Set(suggestions.map(s => s.issue_type))).sort();
  }, [suggestions]);

  const toggleApproval = (id: string) => {
    setApprovedIds(prev => 
      prev.includes(id) ? prev.filter(item => item !== id) : [...prev, id]
    );
  };

  const selectAll = () => {
    const visibleIds = filteredSuggestions.map(s => s.issue_id);
    setApprovedIds(prev => Array.from(new Set([...prev, ...visibleIds])));
  };

  const deselectAll = () => {
    const visibleIds = filteredSuggestions.map(s => s.issue_id);
    setApprovedIds(prev => prev.filter(id => !visibleIds.includes(id)));
  };

  const handleApplyChanges = () => {
    const rejectedIds = suggestions
      .map(s => s.issue_id)
      .filter(id => !approvedIds.includes(id));
    onApply(approvedIds, rejectedIds);
  };

  const [currentPage, setCurrentPage] = useState(1);
  const pageSize = 50;

  // Filters
  const filteredSuggestions = suggestions.filter(s => {
    const colMatch = s.column.toLowerCase().includes(searchTerm.toLowerCase());
    const valMatch = s.original_value.toLowerCase().includes(searchTerm.toLowerCase());
    const issueMatch = s.issue_type.toLowerCase().includes(searchTerm.toLowerCase());
    const severityMatch = severityFilter === 'All' || s.severity === severityFilter;
    const colFilterMatch = columnFilter === 'All' || s.column === columnFilter;
    const issueTypeMatch = issueTypeFilter === 'All' || s.issue_type === issueTypeFilter;
    return (colMatch || valMatch || issueMatch) && severityMatch && colFilterMatch && issueTypeMatch;
  });

  const totalPages = Math.ceil(filteredSuggestions.length / pageSize) || 1;
  const paginatedSuggestions = filteredSuggestions.slice((currentPage - 1) * pageSize, currentPage * pageSize);

  const getSeverityPill = (severity: string) => {
    switch (severity) {
      case 'High':
        return 'bg-rose-50 text-rose-750 border-rose-100';
      case 'Medium':
        return 'bg-amber-50 text-amber-750 border-amber-100';
      default:
        return 'bg-slate-50 text-slate-750 border-slate-100';
    }
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden space-y-4 p-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-100 pb-4">
        <div>
          <h3 className="text-sm font-extrabold text-slate-800 tracking-tight flex items-center gap-2">
            Stage 2 — Cleansing Recommendations Review
            <span className="bg-indigo-100 text-indigo-800 px-2.5 py-0.5 rounded-full text-xs font-black">
              {suggestions.length} Total Issues Detected
            </span>
          </h3>
          <p className="text-[11px] text-slate-400 font-semibold mt-1">
            Review recommendations below. Unchecked corrections will be rejected and preserved in their original form.
          </p>
        </div>
        
        <div className="flex gap-2">
          <button
            onClick={selectAll}
            className="px-3 py-1.5 text-[10px] font-bold text-indigo-600 bg-indigo-50 border border-indigo-150 rounded-lg hover:bg-indigo-100 transition-colors"
          >
            Accept All Visible ({filteredSuggestions.length})
          </button>
          <button
            onClick={deselectAll}
            className="px-3 py-1.5 text-[10px] font-bold text-slate-600 bg-slate-50 border border-slate-200 rounded-lg hover:bg-slate-100 transition-colors"
          >
            Reject All Visible
          </button>
        </div>
      </div>

      {/* Filters toolbar */}
      <div className="flex flex-col sm:flex-row gap-2.5">
        <div className="flex-1 relative min-w-[200px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search column, values, or issues..."
            value={searchTerm}
            onChange={(e) => { setSearchTerm(e.target.value); setCurrentPage(1); }}
            className="w-full pl-9 pr-4 py-2 border border-slate-200 rounded-lg text-xs focus:outline-none focus:border-indigo-500 font-medium"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Column Filter Dropdown */}
          <select
            value={columnFilter}
            onChange={(e) => { setColumnFilter(e.target.value); setCurrentPage(1); }}
            className="border border-slate-200 rounded-lg text-xs font-bold text-slate-600 px-2.5 py-2 bg-white focus:outline-none focus:border-indigo-500 max-w-[150px] truncate"
            title="Filter by column"
          >
            <option value="All">All Columns ({uniqueColumns.length})</option>
            {uniqueColumns.map((col) => (
              <option key={col} value={col}>{col}</option>
            ))}
          </select>

          {/* Issue Type Filter Dropdown */}
          <select
            value={issueTypeFilter}
            onChange={(e) => { setIssueTypeFilter(e.target.value); setCurrentPage(1); }}
            className="border border-slate-200 rounded-lg text-xs font-bold text-slate-600 px-2.5 py-2 bg-white focus:outline-none focus:border-indigo-500 max-w-[170px] truncate"
            title="Filter by issue type"
          >
            <option value="All">All Issue Types ({uniqueIssueTypes.length})</option>
            {uniqueIssueTypes.map((itype) => (
              <option key={itype} value={itype}>{itype}</option>
            ))}
          </select>

          {/* Severity Filter Dropdown */}
          <div className="flex items-center gap-1">
            <Filter className="w-3.5 h-3.5 text-slate-400" />
            <select
              value={severityFilter}
              onChange={(e) => { setSeverityFilter(e.target.value); setCurrentPage(1); }}
              className="border border-slate-200 rounded-lg text-xs font-bold text-slate-600 px-2.5 py-2 bg-white focus:outline-none focus:border-indigo-500"
            >
              <option value="All">All Severities</option>
              <option value="High">High Severity</option>
              <option value="Medium">Medium Severity</option>
              <option value="Low">Low Severity</option>
            </select>
          </div>
        </div>
      </div>

      <div className="overflow-x-auto max-h-[420px]">
        <table className="min-w-full divide-y divide-slate-200 text-xs">
          <thead className="bg-slate-50 sticky top-0 z-10">
            <tr>
              <th className="px-4 py-3 text-left font-bold text-slate-500 uppercase tracking-wider w-12">Apply</th>
              <th className="px-4 py-3 text-left font-bold text-slate-500 uppercase tracking-wider">Row</th>
              <th className="px-4 py-3 text-left font-bold text-slate-500 uppercase tracking-wider">Column</th>
              <th className="px-4 py-3 text-left font-bold text-slate-500 uppercase tracking-wider">Original</th>
              <th className="px-4 py-3 text-left font-bold text-slate-500 uppercase tracking-wider">Suggested</th>
              <th className="px-4 py-3 text-left font-bold text-slate-500 uppercase tracking-wider">Issue Type</th>
              <th className="px-4 py-3 text-left font-bold text-slate-500 uppercase tracking-wider">Confidence</th>
              <th className="px-4 py-3 text-left font-bold text-slate-500 uppercase tracking-wider">Action</th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-slate-100 font-medium text-slate-700">
            {paginatedSuggestions.length > 0 ? (
              paginatedSuggestions.map((sugg) => {
                const approved = approvedIds.includes(sugg.issue_id);
                return (
                  <tr 
                    key={sugg.issue_id} 
                    className={`transition-colors hover:bg-slate-50/50 ${approved ? 'bg-indigo-50/10' : ''}`}
                  >
                    <td className="px-4 py-3">
                      <input
                        type="checkbox"
                        checked={approved}
                        onChange={() => toggleApproval(sugg.issue_id)}
                        className="w-4 h-4 text-indigo-650 border-slate-350 rounded focus:ring-indigo-500"
                      />
                    </td>
                    <td className="px-4 py-3 text-slate-400 font-bold">
                      {sugg.row_index > 0 ? sugg.row_index : 'All'}
                    </td>
                    <td className="px-4 py-3 font-extrabold text-slate-800">{sugg.column}</td>
                    <td className="px-4 py-3 font-mono text-[11px] text-rose-600 bg-rose-50/30 rounded max-w-[150px] truncate" title={sugg.original_value}>
                      {sugg.original_value}
                    </td>
                    <td className="px-4 py-3 font-mono text-[11px] text-emerald-650 bg-emerald-50/30 rounded max-w-[150px] truncate" title={sugg.suggested_value}>
                      {sugg.suggested_value}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${getSeverityPill(sugg.severity)}`}>
                        {sugg.issue_type}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-extrabold text-indigo-600">{Math.round(sugg.confidence * 100)}%</td>
                    <td className="px-4 py-3 text-slate-500 font-semibold">{sugg.action}</td>
                  </tr>
                );
              })
            ) : (
              <tr>
                <td colSpan={8} className="px-4 py-8 text-center text-slate-400 font-semibold">
                  No issues or suggestions match search filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination controls */}
      <div className="border-t border-slate-100 pt-4 flex flex-col sm:flex-row justify-between items-center gap-3">
        <div className="text-[11px] text-slate-500 font-bold">
          Showing {filteredSuggestions.length > 0 ? (currentPage - 1) * pageSize + 1 : 0} - {Math.min(currentPage * pageSize, filteredSuggestions.length)} of {filteredSuggestions.length} items ({approvedIds.length} approved)
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
            disabled={currentPage === 1}
            className="px-3 py-1 rounded text-xs font-bold border border-slate-200 disabled:opacity-40 hover:bg-slate-50"
          >
            Previous
          </button>
          <span className="text-xs font-extrabold text-slate-700">
            Page {currentPage} of {totalPages}
          </span>
          <button
            onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
            disabled={currentPage === totalPages}
            className="px-3 py-1 rounded text-xs font-bold border border-slate-200 disabled:opacity-40 hover:bg-slate-50"
          >
            Next
          </button>
        </div>

        <button
          onClick={handleApplyChanges}
          disabled={isLoading || suggestions.length === 0}
          className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-700 disabled:bg-slate-200 text-white disabled:text-slate-400 px-6 py-2.5 rounded-lg text-xs font-bold tracking-wide shadow transition-all"
        >
          {isLoading ? (
            <>
              <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
              Applying...
            </>
          ) : (
            <>
              <ShieldCheck className="w-4 h-4" /> 
              {hasApplied ? 'Re-Apply Approved Changes' : 'Apply Approved Changes'}
            </>
          )}
        </button>
      </div>
    </div>
  );
};
export default IssueTable;

