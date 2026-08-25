import React from 'react';
import { TableSkeleton } from './Spinner';
import { AlertCircle, Inbox } from 'lucide-react';
import Button from './Button';

export interface Column<T> {
  key: string;
  header: React.ReactNode;
  render?: (item: T, index: number) => React.ReactNode;
  className?: string;
  headerClassName?: string;
}

interface DataTableProps<T> {
  columns: Column<T>[];
  data: T[];
  keyExtractor: (item: T) => string | number;
  isLoading?: boolean;
  error?: string | null;
  onRetry?: () => void;
  emptyMessage?: string;
  emptyAction?: React.ReactNode;
  className?: string;
}

export function DataTable<T>({
  columns,
  data,
  keyExtractor,
  isLoading = false,
  error = null,
  onRetry,
  emptyMessage = 'Kayıt bulunamadı.',
  emptyAction,
  className = '',
}: DataTableProps<T>) {
  if (isLoading) {
    return <TableSkeleton rows={6} cols={columns.length} />;
  }

  if (error) {
    return (
      <div className="p-8 text-center bg-white rounded-lg border border-rose-100 my-2">
        <div className="inline-flex items-center justify-center w-12 h-12 rounded-full bg-rose-100 text-rose-600 mb-3">
          <AlertCircle className="w-6 h-6" />
        </div>
        <h4 className="text-sm font-semibold text-slate-800 mb-1">Veriler Yüklenemedi</h4>
        <p className="text-xs text-slate-500 max-w-md mx-auto mb-4">{error}</p>
        {onRetry && (
          <Button size="sm" variant="secondary" onClick={onRetry}>
            Yeniden Dene
          </Button>
        )}
      </div>
    );
  }

  if (!data || data.length === 0) {
    return (
      <div className="p-12 text-center bg-white rounded-lg border border-slate-200/80 my-2">
        <div className="inline-flex items-center justify-center w-12 h-12 rounded-full bg-slate-100 text-slate-400 mb-3">
          <Inbox className="w-6 h-6" />
        </div>
        <h4 className="text-sm font-medium text-slate-700 mb-1">{emptyMessage}</h4>
        {emptyAction && <div className="mt-4">{emptyAction}</div>}
      </div>
    );
  }

  return (
    <div className={`overflow-x-auto rounded-lg border border-slate-200 bg-white ${className}`}>
      <table className="min-w-full divide-y divide-slate-200 text-left text-xs sm:text-sm">
        <thead className="bg-slate-50/80 text-slate-600 font-medium">
          <tr>
            {columns.map((col) => (
              <th
                key={col.key}
                scope="col"
                className={`px-4 py-3 text-xs uppercase tracking-wider font-semibold text-slate-600 ${
                  col.headerClassName || ''
                }`}
              >
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 bg-white">
          {data.map((item, index) => (
            <tr
              key={keyExtractor(item)}
              className="hover:bg-slate-50/70 transition-colors group"
            >
              {columns.map((col) => (
                <td
                  key={`${keyExtractor(item)}-${col.key}`}
                  className={`px-4 py-3.5 text-slate-700 align-middle ${col.className || ''}`}
                >
                  {col.render
                    ? col.render(item, index)
                    : (item as any)[col.key] !== undefined && (item as any)[col.key] !== null
                    ? String((item as any)[col.key])
                    : '—'}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default DataTable;
