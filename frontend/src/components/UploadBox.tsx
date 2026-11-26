import React, { useState, useRef } from 'react';
import { Upload, FileSpreadsheet, Trash2, Sparkles } from 'lucide-react';
import type { UploadResponse } from '../types';

interface UploadBoxProps {
  onUpload: (file: File) => void;
  uploadData: UploadResponse | null;
  onRemove: () => void;
  onRunAnalysis: () => void;
  isUploading: boolean;
  selectedSheet: string;
  setSelectedSheet: (sheet: string) => void;
}

export const UploadBox: React.FC<UploadBoxProps> = ({
  onUpload,
  uploadData,
  onRemove,
  onRunAnalysis,
  isUploading,
  selectedSheet,
  setSelectedSheet
}) => {
  const [dragActive, setDragActive] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      onUpload(e.dataTransfer.files[0]);
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      onUpload(e.target.files[0]);
    }
  };

  const formatSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <div className="bg-white border border-slate-200 rounded-2xl p-8 shadow-sm max-w-2xl mx-auto space-y-6">
      <div className="text-center space-y-2">
        <h3 className="text-lg font-extrabold text-slate-800 tracking-tight">Ingest Dataset</h3>
        <p className="text-xs text-slate-500 max-w-md mx-auto">
          Upload your unclean database or spreadsheet. Stage 1 profiling and Stage 2 semantic analysis will scan it concurrently.
        </p>
      </div>

      {!uploadData ? (
        <div
          onDragEnter={handleDrag}
          onDragOver={handleDrag}
          onDragLeave={handleDrag}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`border-2 border-dashed rounded-xl p-10 flex flex-col items-center justify-center gap-4 cursor-pointer transition-all duration-300 ${
            dragActive 
              ? 'border-indigo-500 bg-indigo-50/50 shadow-inner' 
              : 'border-slate-300 hover:border-indigo-400 bg-slate-50 hover:bg-slate-100/50'
          }`}
        >
          <input
            ref={fileInputRef}
            type="file"
            className="hidden"
            accept=".csv, .xlsx, .xls"
            onChange={handleChange}
            disabled={isUploading}
          />
          {isUploading ? (
            <div className="flex flex-col items-center gap-3">
              <div className="w-10 h-10 border-4 border-indigo-500 border-t-transparent rounded-full animate-spin"></div>
              <span className="text-xs font-semibold text-slate-600">Uploading and validating file structure...</span>
            </div>
          ) : (
            <>
              <div className="bg-white p-3 rounded-lg border border-slate-200 shadow-sm text-slate-500">
                <Upload className="w-6 h-6" />
              </div>
              <div className="text-center space-y-1">
                <span className="text-xs font-extrabold text-indigo-600 hover:underline">
                  Browse Files
                </span>
                <span className="text-xs text-slate-500 font-semibold block">
                  or drop CSV/Excel spreadsheet here
                </span>
              </div>
              <div className="text-[10px] text-slate-400 font-medium">
                Supports .csv, .xlsx, .xls (max 50MB)
              </div>
            </>
          )}
        </div>
      ) : (
        <div className="border border-slate-200 rounded-xl p-5 bg-slate-50/50 space-y-4">
          <div className="flex items-start gap-4">
            <div className="bg-indigo-50 text-indigo-600 p-3 rounded-lg border border-indigo-100">
              <FileSpreadsheet className="w-6 h-6" />
            </div>
            <div className="flex-1 min-w-0 space-y-1">
              <div className="text-xs font-extrabold text-slate-800 truncate" title={uploadData.filename}>
                {uploadData.filename}
              </div>
              <div className="flex flex-wrap gap-x-4 gap-y-1 text-[10px] text-slate-500 font-semibold">
                <span>Size: {formatSize(uploadData.filesize)}</span>
                <span>Rows: {uploadData.rows.toLocaleString()}</span>
                <span>Columns: {uploadData.columns.toLocaleString()}</span>
                {uploadData.detected_encoding !== 'n/a' && (
                  <span>Encoding: {uploadData.detected_encoding}</span>
                )}
              </div>
            </div>
            <button
              onClick={onRemove}
              className="text-slate-400 hover:text-rose-500 p-1 rounded-md transition-colors"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          </div>

          {/* Excel sheets selection if multiple exist */}
          {uploadData.sheet_names && uploadData.sheet_names.length > 1 && (
            <div className="border-t border-slate-200 pt-3 flex items-center justify-between">
              <label className="text-[10px] uppercase font-extrabold tracking-wider text-slate-500">
                Select Worksheet
              </label>
              <select
                value={selectedSheet}
                onChange={(e) => setSelectedSheet(e.target.value)}
                className="text-xs font-bold text-slate-700 bg-white border border-slate-200 rounded-lg px-3 py-1.5 focus:outline-none focus:border-indigo-500"
              >
                {(uploadData.sheet_names || uploadData.available_sheets || []).map((sheet: string) => (
                  <option key={sheet} value={sheet}>
                    {sheet}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="border-t border-slate-200 pt-4 flex gap-3">
            <button
              onClick={onRemove}
              className="flex-1 bg-white hover:bg-slate-100 border border-slate-300 text-slate-700 py-2.5 rounded-lg text-xs font-bold tracking-wide transition-colors"
            >
              Remove
            </button>
            <button
              onClick={onRunAnalysis}
              className="flex-1 flex items-center justify-center gap-2 bg-indigo-600 hover:bg-indigo-700 text-white py-2.5 rounded-lg text-xs font-bold tracking-wide transition-colors shadow-sm"
            >
              <Sparkles className="w-4 h-4" /> Run AI Analysis
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
export default UploadBox;
