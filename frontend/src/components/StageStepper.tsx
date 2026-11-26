import React from 'react';
import { 
  Database, 
  Sparkles, 
  Network, 
  ShieldCheck, 
  CheckCircle2, 
  ChevronRight, 
  ChevronLeft
} from 'lucide-react';

interface StageStepperProps {
  currentStage: 'profiling' | 'classification' | 'schema' | 'gate';
  onNavigate: (stage: string) => void;
  hasAppliedCleansing?: boolean;
  hasSavedSchema?: boolean;
  migrationScore?: number;
}

export const StageStepper: React.FC<StageStepperProps> = ({
  currentStage,
  onNavigate,
  hasAppliedCleansing = false,
  hasSavedSchema = false,
  migrationScore = 0
}) => {
  const stages = [
    {
      id: 'profiling',
      stepNumber: 1,
      name: 'Stage 1: Data Profiling',
      shortName: 'Profiling',
      icon: Database,
      isCompleted: true // If user has loaded analysis, Stage 1 is complete
    },
    {
      id: 'classification',
      stepNumber: 2,
      name: 'Stage 2: AI Cleansing',
      shortName: 'AI Cleansing',
      icon: Sparkles,
      isCompleted: hasAppliedCleansing
    },
    {
      id: 'schema',
      stepNumber: 3,
      name: 'Stage 3: Schema Mapping',
      shortName: 'Schema Mapping',
      icon: Network,
      isCompleted: hasSavedSchema || hasAppliedCleansing
    },
    {
      id: 'gate',
      stepNumber: 4,
      name: 'Stage 4: Migration Gate',
      shortName: 'Migration Gate',
      icon: ShieldCheck,
      isCompleted: migrationScore >= 90
    }
  ];

  const currentIndex = stages.findIndex(s => s.id === currentStage);
  const prevStage = currentIndex > 0 ? stages[currentIndex - 1] : null;
  const nextStage = currentIndex < stages.length - 1 ? stages[currentIndex + 1] : null;

  return (
    <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-sm mb-6">
      <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
        {/* Stage Pills */}
        <div className="flex items-center gap-1 sm:gap-2 overflow-x-auto w-full sm:w-auto pb-1 sm:pb-0">
          {stages.map((stage, idx) => {
            const Icon = stage.icon;
            const isActive = stage.id === currentStage;
            const isDone = stage.isCompleted;

            return (
              <React.Fragment key={stage.id}>
                <button
                  type="button"
                  onClick={() => onNavigate(stage.id)}
                  className={`flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-bold transition-all cursor-pointer whitespace-nowrap ${
                    isActive
                      ? 'bg-indigo-600 text-white shadow-md shadow-indigo-150 ring-2 ring-indigo-300'
                      : isDone
                      ? 'bg-emerald-50 text-emerald-700 hover:bg-emerald-100 border border-emerald-200'
                      : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                  }`}
                >
                  {isDone && !isActive ? (
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
                  ) : (
                    <Icon className={`w-3.5 h-3.5 shrink-0 ${isActive ? 'text-white' : 'text-slate-500'}`} />
                  )}
                  <span>{stage.name}</span>
                </button>

                {idx < stages.length - 1 && (
                  <ChevronRight className="w-3.5 h-3.5 text-slate-300 shrink-0 hidden sm:block" />
                )}
              </React.Fragment>
            );
          })}
        </div>

        {/* Previous / Next Quick Actions */}
        <div className="flex items-center gap-2 shrink-0 w-full sm:w-auto justify-end border-t sm:border-t-0 pt-2 sm:pt-0 border-slate-100">
          {prevStage && (
            <button
              type="button"
              onClick={() => onNavigate(prevStage.id)}
              className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-extrabold text-slate-600 hover:text-slate-900 bg-slate-100 hover:bg-slate-200 transition-colors cursor-pointer"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
              <span>Back</span>
            </button>
          )}

          {nextStage && (
            <button
              type="button"
              onClick={() => onNavigate(nextStage.id)}
              className="flex items-center gap-1 px-3.5 py-1.5 rounded-lg text-xs font-extrabold text-white bg-indigo-600 hover:bg-indigo-700 shadow-sm transition-colors cursor-pointer"
            >
              <span>Next: {nextStage.shortName}</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          )}

          {currentStage === 'gate' && (
            <button
              type="button"
              onClick={() => onNavigate('preview')}
              className="flex items-center gap-1 px-3.5 py-1.5 rounded-lg text-xs font-extrabold text-white bg-emerald-600 hover:bg-emerald-700 shadow-sm transition-colors cursor-pointer"
            >
              <span>View Data Preview</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
