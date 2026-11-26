import React, { useState } from 'react';
import { ArrowRight, Search } from 'lucide-react';
import type { DatasetPreviewResponse } from '../types';

interface DataTableProps {
  preview: DatasetPreviewResponse | null;
  columns: string[];
}

export const DataTable: React.FC<DataTableProps> = ({ preview, columns }) => {
  const [activeSubTab, setActiveSubTab] = useState<'original' | 'cleaned' | 'changed' | 'logs'>('cleaned');
  const [searchTerm, setSearchTerm] = useState('');
  const [page, setPage] = useState(1);
  const pageSize = 12;

  if (!preview) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-8 shadow-sm text-center text-slate-400 font-semibold">
        No preview data available. Complete the analysis to preview dataset.
      </div>
    );
  }

  const originalData = preview.original_preview;
  const cleanedData = preview.cleaned_preview;
  const changedRowIndices = preview.changed_rows; // 1-indexed row numbers matching change logs
  const changesLog = preview.changes_log;

  // Build a lookup map of changed cells for visual highlighting:
  // Key format: "rowIndex_columnName" -> old_value
  const changedCellsMap = new Map<string, string>();
  changesLog.forEach(log => {
    changedCellsMap.set(`${log.row_index}_${log.column}`, log.old_value);
  });

  // Get active dataset rows
  const getActiveRows = () => {
    switch (activeSubTab) {
      case 'original':
        return originalData;
      case 'cleaned':
        return cleanedData;
      case 'changed':
        // Filter rows where row_index is in changedRowIndices
        // originalData has indexes from 0 to N. The row_index is 1-indexed (e.g. index + 1)
        return cleanedData.filter((_, idx) => changedRowIndices.includes(idx + 1));
      default:
        return [];
    }
  };

  const activeRows = getActiveRows();

  // Search filtering
  const filteredRows = activeRows.filter(row => {
    return Object.values(row).some(val => 
      String(val).toLowerCase().includes(searchTerm.toLowerCase())
    );
  });

  // Pagination
  const totalPages = Math.max(1, Math.ceil(filteredRows.length / pageSize));
  const paginatedRows = filteredRows.slice((page - 1) * pageSize, page * pageSize);

  const handleTabChange = (tab: 'original' | 'cleaned' | 'changed' | 'logs') => {
    setActiveSubTab(tab);
    setPage(1); // Reset page on tab shift
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden space-y-4 p-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-100 pb-4">
        <div>
          <h3 className="text-sm font-extrabold text-slate-800 tracking-tight">Dataset Spreadsheet Preview</h3>
          <p className="text-[11px] text-slate-400 font-semibold mt-1">
            Displaying the first 50 rows of data. Modified values are highlighted in green.
          </p>
        </div>

        {/* Tab buttons */}
        <div className="flex bg-slate-100 p-0.5 rounded-lg border border-slate-200">
          <button
            onClick={() => handleTabChange('cleaned')}
            className={`px-3 py-1.5 rounded-md text-[10px] font-black transition-all ${
              activeSubTab === 'cleaned' ? 'bg-white text-indigo-650 shadow-sm' : 'text-slate-500 hover:text-slate-800'
            }`}
          >
            Cleaned Data
          </button>
          <button
            onClick={() => handleTabChange('original')}
            className={`px-3 py-1.5 rounded-md text-[10px] font-black transition-all ${
              activeSubTab === 'original' ? 'bg-white text-indigo-650 shadow-sm' : 'text-slate-500 hover:text-slate-800'
            }`}
          >
            Original Data
          </button>
          <button
            onClick={() => handleTabChange('changed')}
            className={`px-3 py-1.5 rounded-md text-[10px] font-black transition-all ${
              activeSubTab === 'changed' ? 'bg-white text-indigo-650 shadow-sm' : 'text-slate-500 hover:text-slate-800'
            }`}
          >
            Changed Rows ({changedRowIndices.length})
          </button>
          <button
            onClick={() => handleTabChange('logs')}
            className={`px-3 py-1.5 rounded-md text-[10px] font-black transition-all ${
              activeSubTab === 'logs' ? 'bg-white text-indigo-650 shadow-sm' : 'text-slate-500 hover:text-slate-800'
            }`}
          >
            Correction Logs
          </button>
        </div>
      </div>

      {activeSubTab !== 'logs' ? (
        <>
          {/* Table Search */}
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search values in preview..."
              value={searchTerm}
              onChange={(e) => { setSearchTerm(e.target.value); setPage(1); }}
              className="w-full pl-9 pr-4 py-2 border border-slate-200 rounded-lg text-xs focus:outline-none focus:border-indigo-500 font-medium"
            />
          </div>

          {/* Table Container */}
          <div className="overflow-x-auto border border-slate-100 rounded-lg max-h-[360px]">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 sticky top-0 z-10 font-bold text-slate-500 text-left uppercase tracking-wider">
                <tr>
                  <th className="px-4 py-2.5 w-16">Row</th>
                  {columns.map(col => (
                    <th key={col} className="px-4 py-2.5">{col}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-slate-100 font-medium text-slate-700">
                {paginatedRows.length > 0 ? (
                  paginatedRows.map((row, idx) => {
                    // original index inside cleanedData
                    const origIndex = activeSubTab === 'changed' 
                      ? cleanedData.findIndex(r => JSON.stringify(r) === JSON.stringify(row))
                      : (page - 1) * pageSize + idx;
                    const row1idx = origIndex + 1;
                    
                    return (
                      <tr key={idx} className="hover:bg-slate-50/40">
                        <td className="px-4 py-2 text-slate-450 font-bold bg-slate-50/50 border-r border-slate-100">
                          {row1idx}
                        </td>
                        {columns.map(col => {
                          const cellKey = `${row1idx}_${col}`;
                          const isChanged = activeSubTab === 'cleaned' && changedCellsMap.has(cellKey);
                          const oldValue = changedCellsMap.get(cellKey);
                          
                          return (
                            <td 
                              key={col} 
                              className={`px-4 py-2 transition-all ${
                                isChanged 
                                  ? 'bg-emerald-50 text-emerald-800 font-extrabold border-emerald-100' 
                                  : ''
                              }`}
                              title={isChanged ? `Original value: "${oldValue}"` : undefined}
                            >
                              {String(row[col] ?? '')}
                            </td>
                          );
                        })}
                      </tr>
                    );
                  })
                ) : (
                  <tr>
                    <td colSpan={columns.length + 1} className="px-4 py-8 text-center text-slate-400 font-semibold">
                      No rows match search filter.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {/* Pagination Footer */}
          <div className="flex items-center justify-between pt-2">
            <span className="text-[10px] text-slate-400 font-bold">
              Showing {(page - 1) * pageSize + 1} to {Math.min(filteredRows.length, page * pageSize)} of {filteredRows.length} rows
            </span>
            <div className="flex gap-1">
              <button
                disabled={page === 1}
                onClick={() => setPage(p => p - 1)}
                className="px-3 py-1 border border-slate-200 rounded-md text-[10px] font-bold text-slate-600 bg-white hover:bg-slate-50 disabled:bg-slate-100 disabled:text-slate-300"
              >
                Previous
              </button>
              <button
                disabled={page === totalPages}
                onClick={() => setPage(p => p + 1)}
                className="px-3 py-1 border border-slate-200 rounded-md text-[10px] font-bold text-slate-600 bg-white hover:bg-slate-50 disabled:bg-slate-100 disabled:text-slate-300"
              >
                Next
              </button>
            </div>
          </div>
        </>
      ) : (
        /* Correction logs sub-tab */
        <div className="overflow-x-auto border border-slate-100 rounded-lg max-h-[360px]">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 sticky top-0 z-10 font-bold text-slate-500 text-left uppercase tracking-wider">
              <tr>
                <th className="px-4 py-2.5">Row</th>
                <th className="px-4 py-2.5">Column</th>
                <th className="px-4 py-2.5">Original Value</th>
                <th className="px-4 py-2.5">Cleaned Value</th>
                <th className="px-4 py-2.5">Cleansing Rule Applied</th>
                <th className="px-4 py-2.5">Confidence</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-slate-100 font-medium text-slate-700">
              {changesLog.length > 0 ? (
                changesLog.map((log, idx) => (
                  <tr key={idx} className="hover:bg-slate-50/50">
                    <td className="px-4 py-2.5 text-slate-400 font-bold">{log.row_index}</td>
                    <td className="px-4 py-2.5 font-extrabold text-slate-800">{log.column}</td>
                    <td className="px-4 py-2.5 font-mono text-[11px] text-rose-600">{log.old_value}</td>
                    <td className="px-4 py-2.5 font-mono text-[11px] text-emerald-650 flex items-center gap-1.5">
                      <ArrowRight className="w-3.5 h-3.5 text-slate-300" />
                      {log.new_value}
                    </td>
                    <td className="px-4 py-2.5">{log.issue_type}</td>
                    <td className="px-4 py-2.5 font-bold text-indigo-600">{Math.round(log.confidence * 100)}%</td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-400 font-semibold">
                    No cleansing changes have been applied to the dataset yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
export default DataTable;
