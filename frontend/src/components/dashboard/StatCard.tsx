import React from 'react';

interface StatCardProps {
  title: string;
  value: string | number;
  icon: React.ReactNode;
  description?: string;
  trend?: string;
  variant?: 'default' | 'amber' | 'emerald' | 'rose' | 'blue';
  onClick?: () => void;
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  icon,
  description,
  variant = 'default',
  onClick,
}) => {
  const variantStyles = {
    default: {
      border: 'border-slate-200',
      iconBg: 'bg-kamu-50 text-kamu-900',
    },
    amber: {
      border: 'border-amber-200/80 bg-amber-50/20',
      iconBg: 'bg-amber-100 text-amber-800',
    },
    emerald: {
      border: 'border-emerald-200/80 bg-emerald-50/20',
      iconBg: 'bg-emerald-100 text-emerald-800',
    },
    rose: {
      border: 'border-rose-200/80 bg-rose-50/20',
      iconBg: 'bg-rose-100 text-rose-800',
    },
    blue: {
      border: 'border-blue-200/80 bg-blue-50/20',
      iconBg: 'bg-blue-100 text-blue-800',
    },
  };

  const current = variantStyles[variant];

  return (
    <div
      onClick={onClick}
      className={`rounded-xl border bg-white p-5 shadow-2xs transition-all hover:shadow-sm ${
        current.border
      } ${onClick ? 'cursor-pointer hover:border-kamu-500' : ''}`}
    >
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
          {title}
        </span>
        <div className={`flex h-10 w-10 items-center justify-center rounded-lg ${current.iconBg}`}>
          {icon}
        </div>
      </div>
      <div className="mt-3">
        <div className="text-2xl font-bold tracking-tight text-slate-900">{value}</div>
        {description && (
          <p className="mt-1 text-xs text-slate-500">{description}</p>
        )}
      </div>
    </div>
  );
};

export default StatCard;
