import React from 'react';
import { UploadBox } from '../components/UploadBox';
import type { UploadResponse } from '../types';

interface UploadProps {
  onUpload: (file: File) => void;
  uploadData: UploadResponse | null;
  onRemove: () => void;
  onRunAnalysis: () => void;
  isUploading: boolean;
  selectedSheet: string;
  setSelectedSheet: (sheet: string) => void;
}

export const Upload: React.FC<UploadProps> = ({
  onUpload,
  uploadData,
  onRemove,
  onRunAnalysis,
  isUploading,
  selectedSheet,
  setSelectedSheet
}) => {
  return (
    <div className="py-12 px-6 max-w-4xl mx-auto space-y-6">
      <div className="text-center space-y-3">
        <div className="text-xs uppercase font-extrabold tracking-wider text-indigo-650">
          Migration Intelligence Suite
        </div>
        <h2 className="text-3xl font-black text-slate-900 tracking-tight">
          AI-Powered Data Profiling & Cleansing
        </h2>
        <p className="text-xs text-slate-500 font-semibold max-w-lg mx-auto">
          Start by uploading your database file (CSV or Excel). We will automatically scan and flag inconsistencies before you migrate to your new platform.
        </p>
      </div>

      <UploadBox
        onUpload={onUpload}
        uploadData={uploadData}
        onRemove={onRemove}
        onRunAnalysis={onRunAnalysis}
        isUploading={isUploading}
        selectedSheet={selectedSheet}
        setSelectedSheet={setSelectedSheet}
      />
    </div>
  );
};
export default Upload;
