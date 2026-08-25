import React from 'react';
import { WorkflowInstanceItem } from '../../types/draft';
import Card from '../ui/Card';
import { formatDate } from '../../utils/formatters';
import { GitCommit, CheckCircle2, Clock, AlertCircle } from 'lucide-react';

interface WorkflowTimelineProps {
  workflows: WorkflowInstanceItem[];
  currentState?: string;
}

export const WorkflowTimeline: React.FC<WorkflowTimelineProps> = ({
  workflows,
}) => {
  const standardSteps = [
    { key: 'RECEIVED', label: '1. Evrak Kaydı (Ingestion)' },
    { key: 'ANALYZING', label: '2. Agent 1: Sınıflandırma & Analiz' },
    { key: 'ROUTING', label: '3. Birim Yönlendirme (RoutingService)' },
    { key: 'DRAFTING', label: '4. Agent 2: Resmî Yazı Taslaklama' },
    { key: 'VALIDATING', label: '5. Kural & Kalite Doğrulama' },
    { key: 'COMPLETED', label: '6. İş Akışı Tamamlandı' },
  ];

  return (
    <Card
      title={
        <div className="flex items-center gap-2">
          <GitCommit className="h-5 w-5 text-kamu-800" />
          <span>İş Akışı Durum Çizelgesi (Workflow Timeline)</span>
        </div>
      }
    >
      {workflows.length === 0 ? (
        <div className="p-6 text-center text-xs text-slate-400">
          Bu evraka ait henüz aktif bir iş akışı yürütülmedi.
        </div>
      ) : (
        <div className="space-y-6">
          {workflows.map((wf) => (
            <div key={wf.workflow_id} className="space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-slate-100 text-xs">
                <div>
                  <span className="font-semibold text-slate-800">İş Akışı ID: </span>
                  <span className="font-mono text-slate-600">{wf.workflow_id}</span>
                </div>
                <div className="text-slate-500">
                  Başlangıç: {formatDate(wf.started_at)}
                </div>
              </div>

              {/* Standart Adım İlerlemesi */}
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2">
                {standardSteps.map((step, idx) => {
                  const isCompleted =
                    wf.current_state === 'COMPLETED' ||
                    wf.step_history?.some((h) => h.to_state.includes(step.key));
                  const isCurrent = wf.current_state.includes(step.key);

                  return (
                    <div
                      key={step.key}
                      className={`p-2.5 rounded-lg border text-center transition-all ${
                        isCompleted
                          ? 'bg-emerald-50/80 border-emerald-200 text-emerald-900'
                          : isCurrent
                          ? 'bg-kamu-50 border-kamu-300 text-kamu-900 font-semibold ring-2 ring-kamu-600/20'
                          : 'bg-slate-50 border-slate-200 text-slate-400'
                      }`}
                    >
                      <div className="flex items-center justify-center mb-1.5">
                        {isCompleted ? (
                          <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                        ) : isCurrent ? (
                          <Clock className="h-4 w-4 text-kamu-800 animate-spin" />
                        ) : (
                          <span className="h-4 w-4 rounded-full border border-slate-300 text-[10px] flex items-center justify-center">
                            {idx + 1}
                          </span>
                        )}
                      </div>
                      <div className="text-[11px] leading-tight font-medium">{step.label}</div>
                    </div>
                  );
                })}
              </div>

              {/* Geçmiş Adım Logları */}
              {wf.step_history && wf.step_history.length > 0 && (
                <div className="mt-4 rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs">
                  <div className="font-semibold text-slate-700 mb-2">Durum Geçişleri:</div>
                  <div className="space-y-1.5">
                    {wf.step_history.map((h, i) => (
                      <div key={i} className="flex items-center justify-between text-[11px] text-slate-600 font-mono">
                        <span>
                          {h.from_state} → <strong className="text-slate-800">{h.to_state}</strong>
                          {h.agent && <span className="text-kamu-700 ml-1">({h.agent})</span>}
                        </span>
                        <span className="text-slate-400">{formatDate(h.timestamp)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {wf.failure_reason && (
                <div className="flex items-center gap-2 rounded-lg bg-rose-50 border border-rose-200 p-3 text-xs text-rose-800">
                  <AlertCircle className="h-4 w-4 text-rose-600 shrink-0" />
                  <span>Hata Gerekçesi: {wf.failure_reason}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </Card>
  );
};

export default WorkflowTimeline;
