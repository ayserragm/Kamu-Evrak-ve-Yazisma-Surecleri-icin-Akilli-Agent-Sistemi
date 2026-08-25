import React from 'react';
import { AuditLogItem } from '../../types/draft';
import Card from '../ui/Card';
import { formatDate } from '../../utils/formatters';
import { Shield, User, Clock, Terminal } from 'lucide-react';

interface AuditTrailViewerProps {
  logs: AuditLogItem[];
}

export const AuditTrailViewer: React.FC<AuditTrailViewerProps> = ({ logs }) => {
  return (
    <Card
      title={
        <div className="flex items-center gap-2">
          <Shield className="h-5 w-5 text-kamu-800" />
          <span>Resmî Denetim İzi (Audit Trail)</span>
        </div>
      }
      subtitle="5070 Sayılı Elektronik İmza ve Resmî Yazışma Kanunu Uyarınca Değiştirilemez Denetim Günlüğü"
    >
      {logs.length === 0 ? (
        <div className="p-6 text-center text-xs text-slate-400">
          Bu evraka ait denetim kaydı bulunmuyor.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-slate-200">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-slate-600 font-semibold">
              <tr>
                <th className="px-3 py-2.5 text-left">Olay Türü</th>
                <th className="px-3 py-2.5 text-left">Aktör</th>
                <th className="px-3 py-2.5 text-left">Zaman Damgası</th>
                <th className="px-3 py-2.5 text-left">Ayrıntılar (KVKK Maskeli)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {logs.map((log) => (
                <tr key={log.id} className="hover:bg-slate-50/70">
                  <td className="px-3 py-2.5 font-mono font-semibold text-slate-900 whitespace-nowrap">
                    <span className="inline-flex items-center gap-1 rounded bg-slate-100 px-2 py-0.5 text-[11px] text-slate-700">
                      <Terminal className="h-3 w-3 text-slate-500" />
                      {log.event_type}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-slate-700 whitespace-nowrap">
                    <span className="inline-flex items-center gap-1">
                      <User className="h-3 w-3 text-slate-400" />
                      {log.actor}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-slate-500 whitespace-nowrap">
                    <span className="inline-flex items-center gap-1">
                      <Clock className="h-3 w-3 text-slate-400" />
                      {formatDate(log.created_at)}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-slate-600 font-mono text-[11px]">
                    <div className="max-h-20 overflow-y-auto bg-slate-50 rounded p-1.5 border border-slate-100">
                      {typeof log.details === 'object'
                        ? JSON.stringify(log.details)
                        : String(log.details)}
                    </div>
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

export default AuditTrailViewer;
