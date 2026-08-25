import React from 'react';
import Card from '../ui/Card';
import { UploadCloud, BookOpen, ClipboardCheck, Zap } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

interface QuickActionsWidgetProps {
  onUploadClick: () => void;
}

export const QuickActionsWidget: React.FC<QuickActionsWidgetProps> = ({
  onUploadClick,
}) => {
  const navigate = useNavigate();

  return (
    <Card
      title={
        <div className="flex items-center gap-2">
          <Zap className="h-5 w-5 text-kamu-800" />
          <span>Hızlı Kurumsal İşlemler</span>
        </div>
      }
    >
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
        <button
          onClick={onUploadClick}
          className="flex flex-col items-start p-4 rounded-xl border border-slate-200 hover:border-kamu-600 bg-slate-50/50 hover:bg-kamu-50/30 transition-all text-left group"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-kamu-800 text-white mb-2 group-hover:scale-105 transition-transform">
            <UploadCloud className="h-5 w-5" />
          </div>
          <div className="font-bold text-slate-900 text-xs">Yeni Evrak Yükle</div>
          <p className="text-[11px] text-slate-500 mt-1 leading-snug">
            PDF/Görsel yükle, OCR uygula ve 3 ajanlı iş akışına gönder.
          </p>
        </button>

        <button
          onClick={() => navigate('/reviews')}
          className="flex flex-col items-start p-4 rounded-xl border border-slate-200 hover:border-amber-600 bg-slate-50/50 hover:bg-amber-50/30 transition-all text-left group"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-amber-600 text-white mb-2 group-hover:scale-105 transition-transform">
            <ClipboardCheck className="h-5 w-5" />
          </div>
          <div className="font-bold text-slate-900 text-xs">İnceleme Kuyruğu (HITL)</div>
          <p className="text-[11px] text-slate-500 mt-1 leading-snug">
            Memur onayı ve revizyon bekleyen evrakları karara bağla.
          </p>
        </button>

        <button
          onClick={() => navigate('/rag-chat')}
          className="flex flex-col items-start p-4 rounded-xl border border-slate-200 hover:border-blue-600 bg-slate-50/50 hover:bg-blue-50/30 transition-all text-left group"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-700 text-white mb-2 group-hover:scale-105 transition-transform">
            <BookOpen className="h-5 w-5" />
          </div>
          <div className="font-bold text-slate-900 text-xs">Mevzuat RAG Asistanı</div>
          <p className="text-[11px] text-slate-500 mt-1 leading-snug">
            Resmî Yazışmalar Kılavuzu'ndan doğrulanmış kaynaklarla sorgula.
          </p>
        </button>
      </div>
    </Card>
  );
};

export default QuickActionsWidget;
