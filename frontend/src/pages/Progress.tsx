import React from 'react';
import { ProgressCard } from '../components/ProgressCard';
import type { JobStatus } from '../types';

interface ProgressProps {
  jobStatus: JobStatus | null;
}

export const Progress: React.FC<ProgressProps> = ({ jobStatus }) => {
  return (
    <div className="py-20 px-6 max-w-2xl mx-auto space-y-6">
      <ProgressCard jobStatus={jobStatus} />
    </div>
  );
};
export default Progress;
