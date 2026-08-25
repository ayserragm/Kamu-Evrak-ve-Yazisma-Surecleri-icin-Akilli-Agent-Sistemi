import React from 'react';
import { DocumentDetail } from '../../types/document';
import Card from '../ui/Card';
import Badge from '../ui/Badge';
import { formatDate, getDocumentTypeLabel, formatConfidence } from '../../utils/formatters';
import { Building2, Calendar, FileText, Hash, Send, User } from 'lucide-react';

interface DocumentInfoCardProps {
  document: DocumentDetail;
  onProcess?: () => void;
  isProcessing?: boolean;
}

export const DocumentInfoCard: React.FC<DocumentInfoCardProps> = ({
  document,
}) => {
  return (
    <Card
      title={
        <div className="flex items-center gap-2">
          <FileText className="h-5 w-5 text-kamu-800" />
          <span>Evrak Temel Bilgileri</span>
        </div>
      }
      action={<Badge status={document.current_workflow_state} />}
    >
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
        {/* Evrak No */}
        <div className="flex items-start gap-2.5 p-3 rounded-lg bg-slate-50 border border-slate-100">
          <Hash className="h-4 w-4 text-slate-400 mt-0.5" />
          <div>
            <div className="text-[11px] text-slate-500 font-medium">Evrak / Takip Numarası</div>
            <div className="text-xs font-bold text-slate-900 mt-0.5">
              {document.document_number || `DOC-${document.id}`}
            </div>
            <div className="text-[10px] text-slate-400 font-mono mt-0.5">
              {document.correlation_id}
            </div>
          </div>
        </div>

        {/* Evrak Türü */}
        <div className="flex items-start gap-2.5 p-3 rounded-lg bg-slate-50 border border-slate-100">
          <FileText className="h-4 w-4 text-slate-400 mt-0.5" />
          <div>
            <div className="text-[11px] text-slate-500 font-medium">Evrak Türü & Güven</div>
            <div className="text-xs font-semibold text-slate-900 mt-0.5">
              {getDocumentTypeLabel(document.document_type)}
            </div>
            <div className="text-[11px] text-slate-500 mt-0.5">
              Güven: <span className="font-semibold">{formatConfidence(document.classification_confidence)}</span>
            </div>
          </div>
        </div>

        {/* Kayıt Tarihi */}
        <div className="flex items-start gap-2.5 p-3 rounded-lg bg-slate-50 border border-slate-100">
          <Calendar className="h-4 w-4 text-slate-400 mt-0.5" />
          <div>
            <div className="text-[11px] text-slate-500 font-medium">Kayıt / Yükleme Tarihi</div>
            <div className="text-xs font-semibold text-slate-900 mt-0.5">
              {formatDate(document.created_at)}
            </div>
            <div className="text-[11px] text-slate-500 mt-0.5">
              Kaynak: <span className="capitalize">{document.source}</span>
            </div>
          </div>
        </div>

        {/* Gönderen */}
        <div className="flex items-start gap-2.5 p-3 rounded-lg bg-slate-50 border border-slate-100">
          <User className="h-4 w-4 text-slate-400 mt-0.5" />
          <div>
            <div className="text-[11px] text-slate-500 font-medium">Gönderen (KVKK Maskeli)</div>
            <div className="text-xs font-semibold text-slate-900 mt-0.5">
              {document.sender || 'Belirtilmedi'}
            </div>
          </div>
        </div>

        {/* Muhatap */}
        <div className="flex items-start gap-2.5 p-3 rounded-lg bg-slate-50 border border-slate-100">
          <Building2 className="h-4 w-4 text-slate-400 mt-0.5" />
          <div>
            <div className="text-[11px] text-slate-500 font-medium">Muhatap Kurum/Makam</div>
            <div className="text-xs font-semibold text-slate-900 mt-0.5">
              {document.recipient || 'İlgili Makam'}
            </div>
          </div>
        </div>

        {/* İnceleme Gereksinimi */}
        <div className="flex items-start gap-2.5 p-3 rounded-lg bg-slate-50 border border-slate-100">
          <Send className="h-4 w-4 text-slate-400 mt-0.5" />
          <div>
            <div className="text-[11px] text-slate-500 font-medium">İnsan İncelemesi (HITL)</div>
            <div className="mt-0.5">
              {document.needs_human_review ? (
                <span className="text-xs font-bold text-amber-700">⚠ Gerekli (İnceleme Kuyruğunda)</span>
              ) : (
                <span className="text-xs font-medium text-emerald-700">Otomatik Doğrulandı</span>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Konu */}
      <div className="mt-4 pt-3 border-t border-slate-100">
        <span className="text-xs font-semibold text-slate-700">Konu: </span>
        <span className="text-xs text-slate-900">{document.subject || 'Konu belirtilmedi.'}</span>
      </div>
    </Card>
  );
};

export default DocumentInfoCard;
