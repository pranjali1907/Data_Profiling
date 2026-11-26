import React from 'react';
import type { LucideIcon } from 'lucide-react';

interface KpiCardProps {
  title: string;
  value: string | number;
  subtext: string;
  icon: LucideIcon;
  color?: 'indigo' | 'emerald' | 'amber' | 'rose' | 'slate';
}

export const KpiCard: React.FC<KpiCardProps> = ({ 
  title, 
  value, 
  subtext, 
  icon: Icon,
  color = 'slate' 
}) => {
  const getColorClasses = () => {
    switch (color) {
      case 'indigo':
        return {
          bg: 'bg-indigo-50 border-indigo-100',
          text: 'text-indigo-600',
          indicator: 'text-indigo-500'
        };
      case 'emerald':
        return {
          bg: 'bg-emerald-50 border-emerald-100',
          text: 'text-emerald-600',
          indicator: 'text-emerald-500'
        };
      case 'amber':
        return {
          bg: 'bg-amber-50 border-amber-100',
          text: 'text-amber-600',
          indicator: 'text-amber-500'
        };
      case 'rose':
        return {
          bg: 'bg-rose-50 border-rose-100',
          text: 'text-rose-600',
          indicator: 'text-rose-500'
        };
      default:
        return {
          bg: 'bg-slate-50 border-slate-100',
          text: 'text-slate-600',
          indicator: 'text-slate-400'
        };
    }
  };

  const style = getColorClasses();

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm flex items-start justify-between min-w-0 transition-transform hover:-translate-y-0.5 hover:shadow-md duration-300">
      <div className="space-y-3 min-w-0">
        <span className="text-[10px] uppercase font-extrabold tracking-wider text-slate-500 block">
          {title}
        </span>
        <div className="text-2xl font-black text-slate-900 tracking-tight leading-none truncate">
          {value}
        </div>
        <div className="text-[10px] text-slate-500 font-semibold truncate">
          {subtext}
        </div>
      </div>
      <div className={`p-3 rounded-lg border ${style.bg} ${style.text}`}>
        <Icon className="w-5 h-5" />
      </div>
    </div>
  );
};
export default KpiCard;
