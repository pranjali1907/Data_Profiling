import React from 'react';
import { DataTable } from '../components/DataTable';
import type { DatasetPreviewResponse } from '../types';

interface PreviewProps {
  preview: DatasetPreviewResponse | null;
  columns: string[] | null;
}

export const Preview: React.FC<PreviewProps> = ({ preview, columns }) => {
  if (!preview || !columns) return null;

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-6">
      <DataTable preview={preview} columns={columns} />
    </div>
  );
};
export default Preview;
