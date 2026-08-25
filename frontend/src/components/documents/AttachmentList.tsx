import React from 'react';
import { AttachmentItem } from '../../types/document';
import Card from '../ui/Card';
import { formatBytes } from '../../utils/formatters';
import { File, Paperclip, ShieldCheck } from 'lucide-react';

interface AttachmentListProps {
  attachments: AttachmentItem[];
}

export const AttachmentList: React.FC<AttachmentListProps> = ({ attachments }) => {
  return (
    <Card
      title={
        <div className="flex items-center gap-2">
          <Paperclip className="h-5 w-5 text-kamu-800" />
          <span>Ekler ve Dosyalar ({attachments.length})</span>
        </div>
      }
    >
      {attachments.length === 0 ? (
        <div className="p-6 text-center text-xs text-slate-400">
          Bu evraka eklenmiş herhangi bir dosya bulunmuyor.
        </div>
      ) : (
        <div className="divide-y divide-slate-100">
          {attachments.map((att) => (
            <div key={att.id} className="py-3 first:pt-0 last:pb-0 flex items-center justify-between gap-4">
              <div className="flex items-center gap-3 min-w-0">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-kamu-50 text-kamu-900 shrink-0">
                  <File className="h-5 w-5" />
                </div>
                <div className="min-w-0">
                  <div className="text-xs font-semibold text-slate-800 truncate" title={att.filename}>
                    {att.filename}
                  </div>
                  <div className="flex items-center gap-2 text-[11px] text-slate-500 mt-0.5">
                    <span>{formatBytes(att.file_size_bytes)}</span>
                    <span>•</span>
                    <span>{att.page_count} sayfa</span>
                    <span>•</span>
                    <span className="font-mono text-[10px] text-slate-400">
                      {att.content_type}
                    </span>
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <span
                  className={`inline-flex items-center gap-1 text-[11px] font-medium px-2 py-0.5 rounded ${
                    att.ocr_status === 'COMPLETED'
                      ? 'bg-emerald-50 text-emerald-700'
                      : att.ocr_status === 'NOT_NEEDED'
                      ? 'bg-slate-100 text-slate-600'
                      : 'bg-amber-50 text-amber-700'
                  }`}
                >
                  <ShieldCheck className="h-3 w-3" />
                  OCR: {att.ocr_status}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
};

export default AttachmentList;
