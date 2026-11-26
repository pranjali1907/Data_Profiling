import React from 'react';
import { FileDown, FileSpreadsheet, FileText, CheckCircle2, ArrowRight } from 'lucide-react';
import { api } from '../services/api';

interface ReportsProps {
  jobId: string | null;
  datasetName: string | null;
  changesCount: number;
}

export const Reports: React.FC<ReportsProps> = ({ jobId, datasetName, changesCount }) => {
  if (!jobId) return null;

  const csvUrl = api.getDownloadCsvUrl(jobId);
  const excelUrl = api.getDownloadExcelUrl(jobId);
  const reportUrl = api.getDownloadReportUrl(jobId);

  return (
    <div className="p-8 max-w-4xl mx-auto space-y-8">
      <div>
        <h2 className="text-xl font-black text-slate-800 tracking-tight">Reports & Downloads</h2>
        <p className="text-xs text-slate-500 mt-1">
          Export your final cleaned datasets and download structural quality reports.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Card 1: Cleaned CSV */}
        <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm flex flex-col justify-between h-56 transition-transform hover:-translate-y-0.5 hover:shadow-md duration-300">
          <div className="space-y-3">
            <div className="bg-slate-50 border border-slate-100 text-slate-650 p-2.5 rounded-lg w-max">
              <FileDown className="w-5 h-5" />
            </div>
            <h3 className="text-xs font-black text-slate-800 tracking-wide uppercase">Cleaned CSV Dataset</h3>
            <p className="text-[10px] text-slate-500 leading-normal font-semibold">
              Delimited text file containing all accepted AI-assisted cleansing changes. Ready for standard DB ingestion.
            </p>
          </div>
          <a
            href={csvUrl}
            className="w-full text-center bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-[11px] py-2 rounded-lg block transition-colors tracking-wide"
          >
            Download CSV
          </a>
        </div>

        {/* Card 2: Cleaned Excel */}
        <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm flex flex-col justify-between h-56 transition-transform hover:-translate-y-0.5 hover:shadow-md duration-300">
          <div className="space-y-3">
            <div className="bg-emerald-50 border border-emerald-100 text-emerald-600 p-2.5 rounded-lg w-max">
              <FileSpreadsheet className="w-5 h-5" />
            </div>
            <h3 className="text-xs font-black text-slate-800 tracking-wide uppercase">Cleaned Excel Sheet</h3>
            <p className="text-[10px] text-slate-500 leading-normal font-semibold">
              Excel Workbook (.xlsx) with formatting, column names, and resolved cell types standardizations applied.
            </p>
          </div>
          <a
            href={excelUrl}
            className="w-full text-center bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-[11px] py-2 rounded-lg block transition-colors tracking-wide"
          >
            Download Excel
          </a>
        </div>

        {/* Card 3: Profiling Text Report */}
        <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm flex flex-col justify-between h-56 transition-transform hover:-translate-y-0.5 hover:shadow-md duration-300">
          <div className="space-y-3">
            <div className="bg-amber-50 border border-amber-100 text-amber-600 p-2.5 rounded-lg w-max">
              <FileText className="w-5 h-5" />
            </div>
            <h3 className="text-xs font-black text-slate-800 tracking-wide uppercase">Data Quality Report</h3>
            <p className="text-[10px] text-slate-500 leading-normal font-semibold">
              Plain text document outlining missing percentages, card-anomalies, AI-roles, and quality score indicators.
            </p>
          </div>
          <a
            href={reportUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="w-full text-center bg-slate-800 hover:bg-slate-900 text-white font-bold text-[11px] py-2 rounded-lg block transition-colors tracking-wide"
          >
            View Text Report
          </a>
        </div>
      </div>

      <div className="border border-slate-100 rounded-xl p-5 bg-slate-50/50 space-y-3 text-xs font-semibold text-slate-700">
        <h4 className="font-extrabold text-slate-800 flex items-center gap-1.5">
          <CheckCircle2 className="w-4 h-4 text-emerald-650" /> Cleaning Summary Log
        </h4>
        <div className="flex justify-between items-center bg-white p-3 rounded-lg border border-slate-200">
          <div>
            <span className="text-slate-450 block text-[9px] uppercase font-bold">Modifications Applied</span>
            <span className="font-extrabold text-slate-800">{changesCount} cell corrections</span>
          </div>
          <ArrowRight className="w-4 h-4 text-slate-350" />
          <div className="text-right">
            <span className="text-slate-455 block text-[9px] uppercase font-bold">Source File</span>
            <span className="font-extrabold text-slate-800 truncate max-w-xs inline-block">{datasetName}</span>
          </div>
        </div>
      </div>
    </div>
  );
};
export default Reports;
