import React from 'react';
import { getWorkflowStateLabel } from '../../utils/formatters';

export type BadgeVariant =
  | 'completed'
  | 'pending'
  | 'review'
  | 'danger'
  | 'warning'
  | 'info'
  | 'neutral'
  | 'abstained';

interface BadgeProps {
  children?: React.ReactNode;
  status?: string;
  variant?: BadgeVariant;
  size?: 'sm' | 'md';
  className?: string;
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  status,
  variant,
  size = 'md',
  className = '',
}) => {
  // Durum kodundan otomatik varyant ve metin tespiti
  let computedVariant: BadgeVariant = variant || 'neutral';
  let label = children;

  if (status) {
    const s = status.toUpperCase();
    label = label || getWorkflowStateLabel(s);

    if (['COMPLETED', 'APPROVED', 'ACTIVE'].includes(s)) {
      computedVariant = 'completed';
    } else if (['NEEDS_HUMAN_REVIEW', 'IN_REVIEW', 'CLAIMED', 'REVISION_REQUESTED'].includes(s)) {
      computedVariant = 'review';
    } else if (['FAILED', 'REJECTED'].includes(s)) {
      computedVariant = 'danger';
    } else if (['NEEDS_CLARIFICATION', 'PENDING', 'OPEN'].includes(s)) {
      computedVariant = 'warning';
    } else if (['ANALYZING', 'ROUTING', 'DRAFTING', 'VALIDATING_ANALYSIS', 'VALIDATING_DRAFT'].includes(s)) {
      computedVariant = 'info';
    } else if (['ABSTAINED'].includes(s)) {
      computedVariant = 'abstained';
    } else if (['ARCHIVED', 'RECEIVED', 'ANALYZED'].includes(s)) {
      computedVariant = 'neutral';
    }
  }

  const variantStyles: Record<BadgeVariant, string> = {
    completed: 'bg-emerald-50 text-emerald-700 border-emerald-200 ring-emerald-600/20',
    pending: 'bg-yellow-50 text-yellow-800 border-yellow-200 ring-yellow-600/20',
    review: 'bg-amber-50 text-amber-800 border-amber-300 ring-amber-600/20 font-semibold',
    danger: 'bg-rose-50 text-rose-700 border-rose-200 ring-rose-600/10',
    warning: 'bg-yellow-50 text-yellow-800 border-yellow-200 ring-yellow-600/20',
    info: 'bg-blue-50 text-blue-700 border-blue-200 ring-blue-600/10',
    neutral: 'bg-slate-100 text-slate-700 border-slate-200 ring-slate-600/10',
    abstained: 'bg-purple-50 text-purple-700 border-purple-200 ring-purple-600/10',
  };

  const sizeStyles = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-1 text-xs sm:text-xs font-medium',
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md border ring-1 ring-inset ${variantStyles[computedVariant]} ${sizeStyles[size]} ${className}`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          computedVariant === 'completed' ? 'bg-emerald-500' :
          computedVariant === 'review' ? 'bg-amber-500 animate-pulse' :
          computedVariant === 'danger' ? 'bg-rose-500' :
          computedVariant === 'warning' ? 'bg-yellow-500' :
          computedVariant === 'info' ? 'bg-blue-500 animate-spin' :
          computedVariant === 'abstained' ? 'bg-purple-500' : 'bg-slate-400'
        }`}
      />
      {label}
    </span>
  );
};

export default Badge;
