import React from 'react';
import { DocumentAnalysis } from '../../types/document';
import Card from '../ui/Card';
import { formatConfidence, getDocumentTypeLabel } from '../../utils/formatters';
import { Sparkles, AlertTriangle, BookOpen, Tag, CheckCircle2, ShieldAlert } from 'lucide-react';

interface AIAnalysisCardProps {
  analysis?: DocumentAnalysis | null;
  needsHumanReview?: boolean;
}

export const AIAnalysisCard: React.FC<AIAnalysisCardProps> = ({
  analysis,
  needsHumanReview,
}) => {
  if (!analysis) {
    return (
      <Card
        title={
          <div className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-kamu-800" />
            <span>AI Evrak Analizi (Agent 1)</span>
          </div>
        }
      >
        <div className="p-8 text-center text-xs text-slate-400">
          Bu evrak için henüz AI analizi yürütülmedi. "3 Ajanlı İş Akışını Başlat" butonu ile analizi gerçekleştirebilirsiniz.
        </div>
      </Card>
    );
  }

  return (
    <Card
      title={
        <div className="flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-amber-600" />
          <span>AI Evrak Analizi & Mevzuat Tespiti (Agent 1)</span>
        </div>
      }
      action={
        <span
          className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-semibold ${
            analysis.confidence === 'high'
              ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
              : analysis.confidence === 'medium'
              ? 'bg-blue-50 text-blue-700 border border-blue-200'
              : 'bg-amber-50 text-amber-700 border border-amber-200'
          }`}
        >
          Güven: {analysis.confidence.toUpperCase()}
        </span>
      }
    >
      <div className="space-y-5">
        {/* İnsan İncelemesi Uyarısı */}
        {needsHumanReview && (
          <div className="flex items-center gap-3 rounded-lg border border-amber-200 bg-amber-50/90 p-3.5 text-xs text-amber-900">
            <ShieldAlert className="h-5 w-5 text-amber-600 shrink-0" />
            <div>
              <span className="font-bold">⚠ İnsan İncelemesi Gerekli: </span>
              <span>Bu evrak mevzuat kuralları veya tespit edilen eksiklikler nedeniyle memur onayı gerektirmektedir.</span>
            </div>
          </div>
        )}

        {/* Temel Özet & Tür Güveni */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200">
            <div className="text-[11px] font-semibold text-slate-500 uppercase">Önerilen Evrak Türü</div>
            <div className="text-sm font-bold text-slate-900 mt-1 flex items-center justify-between">
              <span>{getDocumentTypeLabel(analysis.document_type)}</span>
              <span className="text-xs font-normal text-slate-500 font-mono">
                {formatConfidence(analysis.document_type_confidence)}
              </span>
            </div>
            {/* Güven Çubuğu */}
            <div className="w-full bg-slate-200 rounded-full h-1.5 mt-2 overflow-hidden">
              <div
                className="bg-kamu-800 h-1.5 rounded-full transition-all"
                style={{ width: `${analysis.document_type_confidence * 100}%` }}
              />
            </div>
          </div>

          <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200">
            <div className="text-[11px] font-semibold text-slate-500 uppercase">Aciliyet Durumu & Cevap İhtiyacı</div>
            <div className="text-sm font-bold text-slate-900 mt-1 flex items-center justify-between">
              <span className="capitalize">{analysis.urgency === 'urgent' ? 'Acil' : analysis.urgency === 'very_urgent' ? 'Çok Acil' : 'Normal'}</span>
              <span className="text-xs font-medium text-slate-600">
                {analysis.requires_official_reply ? 'Resmî Cevap Gerekli' : 'Bilgi Amaçlı'}
              </span>
            </div>
          </div>
        </div>

        {/* Kısa Özet */}
        {analysis.summary && (
          <div>
            <h4 className="text-xs font-bold text-slate-700 uppercase mb-1.5">Evrak Özeti</h4>
            <p className="text-xs sm:text-sm text-slate-700 bg-white p-3 rounded-lg border border-slate-200 leading-relaxed">
              {analysis.summary}
            </p>
          </div>
        )}

        {/* Çıkarılan Varlıklar (Extracted Entities) */}
        {analysis.extracted_entities && analysis.extracted_entities.length > 0 && (
          <div>
            <h4 className="text-xs font-bold text-slate-700 uppercase mb-2 flex items-center gap-1.5">
              <Tag className="h-3.5 w-3.5 text-kamu-800" />
              <span>Çıkarılan Yapısal Varlıklar ({analysis.extracted_entities.length})</span>
            </h4>
            <div className="flex flex-wrap gap-2">
              {analysis.extracted_entities.map((entity, i) => (
                <div
                  key={i}
                  className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs text-slate-800 shadow-2xs"
                >
                  <span className="font-semibold text-kamu-900 text-[10px] uppercase">{entity.entity_type}:</span>
                  <span>{entity.value}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Eksik Bilgiler (Missing Information) */}
        {analysis.missing_information && analysis.missing_information.length > 0 && (
          <div>
            <h4 className="text-xs font-bold text-rose-700 uppercase mb-2 flex items-center gap-1.5">
              <AlertTriangle className="h-3.5 w-3.5" />
              <span>Tespit Edilen Eksik Bilgiler ({analysis.missing_information.length})</span>
            </h4>
            <div className="space-y-2">
              {analysis.missing_information.map((item, i) => (
                <div
                  key={i}
                  className="rounded-lg border border-rose-200 bg-rose-50/70 p-3 text-xs text-rose-900"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-bold uppercase tracking-wider">{item.field}</span>
                    <span className="text-[10px] font-semibold bg-rose-200/60 rounded px-1.5 py-0.5 uppercase">
                      Önem: {item.severity}
                    </span>
                  </div>
                  <p className="mt-1 text-rose-800">{item.reason}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Uygulanabilir Mevzuat Kuralları */}
        {analysis.applicable_rules && analysis.applicable_rules.length > 0 && (
          <div>
            <h4 className="text-xs font-bold text-slate-700 uppercase mb-2 flex items-center gap-1.5">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
              <span>Dayanak Mevzuat Kuralları ({analysis.applicable_rules.length})</span>
            </h4>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {analysis.applicable_rules.map((rule, i) => (
                <div key={i} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-xs">
                  <div className="font-bold text-slate-900 flex items-center justify-between">
                    <span>{rule.rule_title}</span>
                    <span className="font-mono text-[10px] text-kamu-800 bg-kamu-100 px-1.5 py-0.5 rounded">
                      {rule.rule_id}
                    </span>
                  </div>
                  <p className="text-slate-600 text-[11px] mt-1">{rule.description}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* RAG Kaynak Referansları */}
        {analysis.sources && analysis.sources.length > 0 && (
          <div>
            <h4 className="text-xs font-bold text-slate-700 uppercase mb-2 flex items-center gap-1.5">
              <BookOpen className="h-3.5 w-3.5 text-blue-600" />
              <span>Resmî Kılavuz RAG Referansları</span>
            </h4>
            <div className="space-y-2">
              {analysis.sources.map((src, i) => (
                <div key={i} className="rounded-lg border border-blue-100 bg-blue-50/40 p-2.5 text-xs">
                  <div className="font-semibold text-blue-900">{src.section_title}</div>
                  {src.excerpt && (
                    <p className="text-[11px] text-slate-600 italic mt-1 bg-white/80 p-2 rounded border border-blue-100">
                      "{src.excerpt}"
                    </p>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </Card>
  );
};

export default AIAnalysisCard;
