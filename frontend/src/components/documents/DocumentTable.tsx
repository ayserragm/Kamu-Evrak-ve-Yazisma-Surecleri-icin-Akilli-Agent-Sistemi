import React from 'react';
import { useNavigate } from 'react-router-dom';
import { DocumentListItem } from '../../types/document';
import DataTable, { Column } from '../ui/DataTable';
import Badge from '../ui/Badge';
import Button from '../ui/Button';
import { formatDate, getDocumentTypeLabel } from '../../utils/formatters';
import { Eye, Paperclip } from 'lucide-react';

interface DocumentTableProps {
  documents: DocumentListItem[];
  isLoading: boolean;
  error: string | null;
  onRetry: () => void;
  onUploadClick?: () => void;
}

export const DocumentTable: React.FC<DocumentTableProps> = ({
  documents,
  isLoading,
  error,
  onRetry,
  onUploadClick,
}) => {
  const navigate = useNavigate();

  const columns: Column<DocumentListItem>[] = [
    {
      key: 'document_number',
      header: 'Evrak No / Takip ID',
      render: (doc) => (
        <div>
          <div className="font-semibold text-slate-900">
            {doc.document_number || `DOC-${doc.id}`}
          </div>
          <div className="text-[11px] text-slate-400 font-mono">
            {doc.correlation_id ? doc.correlation_id.substring(0, 8) : '—'}
          </div>
        </div>
      ),
    },
    {
      key: 'subject',
      header: 'Konu / Başlık',
      render: (doc) => (
        <div className="max-w-xs sm:max-w-sm">
          <div className="font-medium text-slate-800 truncate" title={doc.subject || 'Konu belirtilmedi'}>
            {doc.subject || 'Konu Belirtilmedi'}
          </div>
          <div className="text-[11px] text-slate-500 truncate">
            Gönderen: {doc.sender || 'Belirtilmedi'}
          </div>
        </div>
      ),
    },
    {
      key: 'document_type',
      header: 'Evrak Türü',
      render: (doc) => (
        <span className="inline-flex items-center rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
          {getDocumentTypeLabel(doc.document_type)}
        </span>
      ),
    },
    {
      key: 'current_workflow_state',
      header: 'Durum',
      render: (doc) => (
        <div className="space-y-1">
          <Badge status={doc.current_workflow_state} size="sm" />
          {doc.needs_human_review && (
            <div>
              <span className="inline-flex items-center text-[10px] font-semibold text-amber-700 bg-amber-100/60 rounded px-1.5 py-0.2">
                ⚠ Memur İncelemesi
              </span>
            </div>
          )}
        </div>
      ),
    },
    {
      key: 'created_at',
      header: 'Kayıt Tarihi',
      render: (doc) => (
        <div className="text-xs text-slate-600 whitespace-nowrap">
          {formatDate(doc.created_at)}
        </div>
      ),
    },
    {
      key: 'attachment_count',
      header: 'Ek',
      headerClassName: 'text-center',
      className: 'text-center',
      render: (doc) => (
        <span className="inline-flex items-center gap-1 text-xs text-slate-500 font-medium">
          <Paperclip className="h-3.5 w-3.5" />
          {doc.attachment_count}
        </span>
      ),
    },
    {
      key: 'actions',
      header: 'İşlem',
      className: 'text-right',
      render: (doc) => (
        <div className="flex items-center justify-end gap-1.5">
          <Button
            size="sm"
            variant="outline"
            leftIcon={<Eye className="h-3.5 w-3.5" />}
            onClick={() => navigate(`/documents/${doc.id}`)}
          >
            Detay
          </Button>
        </div>
      ),
    },
  ];

  return (
    <DataTable
      columns={columns}
      data={documents}
      keyExtractor={(d) => d.id}
      isLoading={isLoading}
      error={error}
      onRetry={onRetry}
      emptyMessage="Kayıtlı evrak bulunmuyor."
      emptyAction={
        onUploadClick ? (
          <Button size="sm" onClick={onUploadClick}>
            İlk Evrakı Yükle
          </Button>
        ) : undefined
      }
    />
  );
};

export default DocumentTable;
