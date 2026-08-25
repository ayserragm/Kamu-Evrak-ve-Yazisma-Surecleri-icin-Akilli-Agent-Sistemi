import React, { useState } from 'react';
import Card from '../ui/Card';
import Button from '../ui/Button';
import { Copy, Check, AlignLeft, ShieldCheck } from 'lucide-react';

interface DocumentContentViewerProps {
  content?: string | null;
  title?: string;
  isMasked?: boolean;
}

export const DocumentContentViewer: React.FC<DocumentContentViewerProps> = ({
  content,
  title = 'Evrak Metin İçeriği',
  isMasked = true,
}) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    if (!content) return;
    navigator.clipboard.writeText(content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <Card
      title={
        <div className="flex items-center gap-2">
          <AlignLeft className="h-5 w-5 text-kamu-800" />
          <span>{title}</span>
        </div>
      }
      subtitle={
        isMasked ? (
          <span className="inline-flex items-center gap-1 text-emerald-700 font-medium">
            <ShieldCheck className="h-3.5 w-3.5" /> KVKK & PII Korumalı (Maskeli)
          </span>
        ) : undefined
      }
      action={
        content ? (
          <Button
            size="sm"
            variant="outline"
            leftIcon={copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
            onClick={handleCopy}
          >
            {copied ? 'Kopyalandı' : 'Metni Kopyala'}
          </Button>
        ) : undefined
      }
    >
      {content ? (
        <div className="rounded-lg border border-slate-200 bg-slate-50/60 p-4 sm:p-5 font-mono text-xs sm:text-sm text-slate-800 leading-relaxed whitespace-pre-wrap selection:bg-kamu-200 overflow-x-auto max-h-96">
          {content}
        </div>
      ) : (
        <div className="p-8 text-center text-xs text-slate-400">
          Bu evraka ait metin içeriği bulunamadı veya henüz metin çıkarımı yapılmadı.
        </div>
      )}
    </Card>
  );
};

export default DocumentContentViewer;
