import React from 'react';
import { useNavigate } from 'react-router-dom';
import { DocumentListItem } from '../../types/document';
import Card from '../ui/Card';
import Badge from '../ui/Badge';
import Button from '../ui/Button';
import { formatDate, getDocumentTypeLabel } from '../../utils/formatters';
import { ArrowRight, Files, Eye } from 'lucide-react';

interface RecentDocumentsWidgetProps {
  documents: DocumentListItem[];
  isLoading: boolean;
}

export const RecentDocumentsWidget: React.FC<RecentDocumentsWidgetProps> = ({
  documents,
  isLoading,
}) => {
  const navigate = useNavigate();

  return (
    <Card
      title={
        <div className="flex items-center gap-2">
          <Files className="h-5 w-5 text-kamu-800" />
          <span>Son Gelen Evraklar</span>
        </div>
      }
      action={
        <Button
          size="sm"
          variant="ghost"
          rightIcon={<ArrowRight className="h-4 w-4" />}
          onClick={() => navigate('/documents')}
        >
          Tümünü Gör
        </Button>
      }
    >
      {isLoading ? (
        <div className="p-8 text-center text-xs text-slate-400 animate-pulse">
          Evraklar yükleniyor...
        </div>
      ) : documents.length === 0 ? (
        <div className="p-8 text-center text-xs text-slate-400">
          Henüz kayıtlı evrak bulunmuyor.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-100 text-xs">
            <thead>
              <tr className="text-left text-slate-500 font-semibold">
                <th className="pb-2">Evrak No</th>
                <th className="pb-2">Konu</th>
                <th className="pb-2">Tür</th>
                <th className="pb-2">Durum</th>
                <th className="pb-2">Tarih</th>
                <th className="pb-2 text-right">İşlem</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50">
              {documents.slice(0, 5).map((doc) => (
                <tr key={doc.id} className="hover:bg-slate-50/60 transition-colors">
                  <td className="py-2.5 font-semibold text-slate-900 whitespace-nowrap">
                    {doc.document_number || `DOC-${doc.id}`}
                  </td>
                  <td className="py-2.5 text-slate-700 max-w-[200px] truncate" title={doc.subject || ''}>
                    {doc.subject || 'Konu belirtilmedi'}
                  </td>
                  <td className="py-2.5 text-slate-600 whitespace-nowrap">
                    {getDocumentTypeLabel(doc.document_type)}
                  </td>
                  <td className="py-2.5 whitespace-nowrap">
                    <Badge status={doc.current_workflow_state} size="sm" />
                  </td>
                  <td className="py-2.5 text-slate-500 whitespace-nowrap">
                    {formatDate(doc.created_at)}
                  </td>
                  <td className="py-2.5 text-right whitespace-nowrap">
                    <Button
                      size="sm"
                      variant="ghost"
                      leftIcon={<Eye className="h-3 w-3" />}
                      onClick={() => navigate(`/documents/${doc.id}`)}
                    >
                      İncele
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
};

export default RecentDocumentsWidget;
