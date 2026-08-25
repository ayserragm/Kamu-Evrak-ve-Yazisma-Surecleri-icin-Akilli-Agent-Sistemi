import React, { useState } from 'react';
import { DraftResult } from '../../types/draft';
import Card from '../ui/Card';
import Button from '../ui/Button';
import { FileEdit, Copy, Check, ShieldCheck, Scale, AlertCircle } from 'lucide-react';

interface DraftPreviewCardProps {
  draft?: DraftResult | null;
  onEditClick?: () => void;
}

export const DraftPreviewCard: React.FC<DraftPreviewCardProps> = ({
  draft,
  onEditClick,
}) => {
  const [copied, setCopied] = useState(false);

  if (!draft) {
    return (
      <Card
        title={
          <div className="flex items-center gap-2">
            <FileEdit className="h-5 w-5 text-kamu-800" />
            <span>Resmî Yazı Taslağı (Agent 2)</span>
          </div>
        }
      >
        <div className="p-8 text-center text-xs text-slate-400">
          Bu evrak için henüz resmî yazı taslağı oluşturulmadı.
        </div>
      </Card>
    );
  }

  const handleCopyFullText = () => {
    const fullText = `T.C.\n${draft.sender || 'ANKARA VALİLİĞİ'}\n\nSayı: [OTOMATİK]\nKonu: ${draft.subject || ''}\n\nMUHATAP: ${draft.recipient || ''}\n\n${draft.body}\n\n${draft.closing_phrase || ''}\n\n${draft.signatory_title || 'İmza Yetkilisi'}`;
    navigator.clipboard.writeText(fullText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <Card
      title={
        <div className="flex items-center gap-2">
          <FileEdit className="h-5 w-5 text-kamu-800" />
          <span>Resmî Yazı Taslağı (Agent 2 — Resmî Yazışma Yönetmeliği Uyumlu)</span>
        </div>
      }
      action={
        <div className="flex items-center gap-2">
          {onEditClick && (
            <Button size="sm" variant="secondary" onClick={onEditClick}>
              Taslağı Düzenle
            </Button>
          )}
          <Button
            size="sm"
            variant="outline"
            leftIcon={copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
            onClick={handleCopyFullText}
          >
            {copied ? 'Kopyalandı' : 'Kopyala'}
          </Button>
        </div>
      }
    >
      <div className="space-y-6">
        {/* Deterministik Hiyerarşi & Kural Açıklaması */}
        <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2">
            <Scale className="h-4 w-4 text-kamu-800 shrink-0" />
            <div>
              <span className="font-semibold text-slate-800">Deterministik Kapanış İfadesi: </span>
              <strong className="text-kamu-950 font-bold bg-white px-2 py-0.5 rounded border border-slate-300">
                {draft.closing_phrase || 'Belirtilmedi'}
              </strong>
            </div>
          </div>
          <div className="text-[11px] text-slate-500 font-medium flex items-center gap-1">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
            <span>HierarchyService / Resmî Yazışma Yön. Madde 13.1</span>
          </div>
        </div>

        {/* Resmî Belge Önizleme Kağıdı */}
        <div className="bg-white border-2 border-slate-300 rounded-lg p-6 sm:p-8 shadow-xs font-serif text-slate-900 space-y-6 relative">
          {/* Başlık Alanı */}
          <div className="text-center space-y-1">
            <div className="text-xs font-bold tracking-widest text-slate-800">T.C.</div>
            <div className="text-sm font-bold tracking-wider text-slate-900 uppercase">
              {draft.sender || 'ANKARA VALİLİĞİ'}
            </div>
            <div className="text-xs text-slate-600">İl Yazı İşleri Müdürlüğü</div>
          </div>

          {/* Sayı ve Konu */}
          <div className="flex justify-between items-start text-xs pt-4 border-t border-slate-200">
            <div>
              <span className="font-bold">Sayı : </span>
              <span className="font-mono text-slate-600">E-74523910-805.01.01-00000000</span>
            </div>
            <div>
              <span className="font-bold">Tarih: </span>
              <span>{new Date().toLocaleDateString('tr-TR')}</span>
            </div>
          </div>

          <div className="text-xs">
            <span className="font-bold">Konu: </span>
            <span className="font-medium text-slate-800">{draft.subject || '—'}</span>
          </div>

          {/* İlgi Belgeler */}
          {draft.references && draft.references.length > 0 && (
            <div className="text-xs space-y-1">
              <span className="font-bold">İlgi : </span>
              <ul className="list-none pl-6 text-slate-700 space-y-0.5">
                {draft.references.map((ref, idx) => (
                  <li key={idx}>
                    {String.fromCharCode(97 + idx)}) {ref}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Muhatap */}
          <div className="text-center py-4">
            <div className="text-sm font-bold tracking-wide uppercase text-slate-900">
              {draft.recipient || 'İLGİLİ MAKAMINA'}
            </div>
            {draft.recipient_department && (
              <div className="text-xs text-slate-600 mt-0.5">{draft.recipient_department}</div>
            )}
          </div>

          {/* Metin Gövdesi */}
          <div className="text-xs sm:text-sm leading-relaxed text-justify indent-8 space-y-3 whitespace-pre-wrap font-sans">
            {draft.body}
          </div>

          {/* Kapanış İfadesi */}
          <div className="text-right pt-4 text-xs sm:text-sm font-semibold font-sans">
            {draft.closing_phrase}
          </div>

          {/* İmza Bloğu */}
          <div className="text-right pt-6 pr-4 space-y-1 font-sans">
            <div className="text-xs font-bold">[İmza]</div>
            <div className="text-xs text-slate-700 font-medium">
              {draft.signatory_title || 'Vali a.'}
            </div>
            <div className="text-[11px] text-slate-500">Vali Yardımcısı</div>
          </div>

          {/* Ekler ve Dağıtım */}
          {(draft.attachments?.length > 0 || draft.distribution?.length > 0) && (
            <div className="pt-8 border-t border-slate-200 grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs font-sans">
              {draft.attachments?.length > 0 && (
                <div>
                  <span className="font-bold block mb-1">EKLER:</span>
                  <ul className="list-decimal pl-4 text-slate-600 space-y-0.5 text-[11px]">
                    {draft.attachments.map((att, i) => (
                      <li key={i}>{att}</li>
                    ))}
                  </ul>
                </div>
              )}
              {draft.distribution?.length > 0 && (
                <div>
                  <span className="font-bold block mb-1">DAĞITIM:</span>
                  <ul className="list-disc pl-4 text-slate-600 space-y-0.5 text-[11px]">
                    {draft.distribution.map((dist, i) => (
                      <li key={i}>{dist}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Doğrulama Uyarıları (varsa) */}
        {draft.validation_warnings && draft.validation_warnings.length > 0 && (
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900 space-y-1">
            <div className="font-bold flex items-center gap-1.5">
              <AlertCircle className="h-4 w-4 text-amber-600" />
              <span>Kalite Kapısı Uyarıları:</span>
            </div>
            <ul className="list-disc pl-5 text-[11px] space-y-0.5">
              {draft.validation_warnings.map((w, i) => (
                <li key={i}>{w}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </Card>
  );
};

export default DraftPreviewCard;
