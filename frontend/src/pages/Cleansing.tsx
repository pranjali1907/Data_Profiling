import React from 'react';
import { IssueTable } from '../components/IssueTable';
import type { CleansingSuggestion } from '../types';

interface CleansingProps {
  suggestions: CleansingSuggestion[] | null;
  onApply: (approvedIds: string[], rejectedIds: string[]) => void;
  isLoading: boolean;
  hasApplied: boolean;
}

export const Cleansing: React.FC<CleansingProps> = ({ 
  suggestions, 
  onApply, 
  isLoading,
  hasApplied
}) => {
  if (!suggestions) return null;

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-6">
      <IssueTable 
        suggestions={suggestions} 
        onApply={onApply} 
        isLoading={isLoading}
        hasApplied={hasApplied}
      />
    </div>
  );
};
export default Cleansing;
