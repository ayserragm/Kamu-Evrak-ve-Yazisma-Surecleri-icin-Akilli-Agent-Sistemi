import React from 'react';
import { RoutingRecommendation } from '../../types/draft';
import Card from '../ui/Card';
import { formatConfidence } from '../../utils/formatters';
import { Compass, Building2, CheckCircle2, UserCheck } from 'lucide-react';

interface RoutingCardProps {
  routing?: RoutingRecommendation | null;
}

export const RoutingCard: React.FC<RoutingCardProps> = ({ routing }) => {
  if (!routing) {
    return (
      <Card
        title={
          <div className="flex items-center gap-2">
            <Compass className="h-5 w-5 text-kamu-800" />
            <span>Birim Yönlendirme Önerisi</span>
          </div>
        }
      >
        <div className="p-6 text-center text-xs text-slate-400">
          Henüz birim yönlendirmesi yapılmadı.
        </div>
      </Card>
    );
  }

  return (
    <Card
      title={
        <div className="flex items-center gap-2">
          <Compass className="h-5 w-5 text-kamu-800" />
          <span>Birim Yönlendirme Önerisi (RoutingService)</span>
        </div>
      }
      action={
        <span className="inline-flex items-center gap-1 rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
          Güven: {formatConfidence(routing.confidence)}
        </span>
      }
    >
      <div className="space-y-4 text-xs">
        <div className="p-4 rounded-lg bg-kamu-50/60 border border-kamu-200">
          <div className="flex items-center gap-2 text-kamu-950 font-bold text-sm">
            <Building2 className="h-4 w-4 text-kamu-800" />
            <span>{routing.department}</span>
          </div>
          <p className="mt-2 text-slate-700 leading-relaxed text-xs">
            {routing.reason}
          </p>
        </div>

        {routing.supporting_entities && routing.supporting_entities.length > 0 && (
          <div>
            <span className="font-semibold text-slate-700 block mb-1.5">Kararı Destekleyen Anahtar Varlıklar:</span>
            <div className="flex flex-wrap gap-1.5">
              {routing.supporting_entities.map((item, i) => (
                <span key={i} className="inline-flex items-center gap-1 rounded bg-slate-100 px-2 py-0.5 text-[11px] text-slate-700">
                  <CheckCircle2 className="h-3 w-3 text-kamu-700" />
                  {item}
                </span>
              ))}
            </div>
          </div>
        )}

        {routing.requires_human_confirmation && (
          <div className="flex items-center gap-2 rounded-lg bg-amber-50 border border-amber-200 p-2.5 text-amber-800">
            <UserCheck className="h-4 w-4 text-amber-600 shrink-0" />
            <span>Bu yönlendirme düşük güven veya çoklu birim eşleşmesi nedeniyle personel onayı gerektirmektedir.</span>
          </div>
        )}
      </div>
    </Card>
  );
};

export default RoutingCard;
