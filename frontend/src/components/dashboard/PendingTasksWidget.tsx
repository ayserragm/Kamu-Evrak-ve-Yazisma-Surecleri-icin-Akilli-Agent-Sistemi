import React from 'react';
import { useNavigate } from 'react-router-dom';
import { TaskSummaryResponse } from '../../types/tasks';
import Card from '../ui/Card';
import Badge from '../ui/Badge';
import Button from '../ui/Button';
import { formatDate } from '../../utils/formatters';
import { ArrowRight, ClipboardCheck } from 'lucide-react';

interface PendingTasksWidgetProps {
  tasks: TaskSummaryResponse[];
  isLoading: boolean;
}

export const PendingTasksWidget: React.FC<PendingTasksWidgetProps> = ({
  tasks,
  isLoading,
}) => {
  const navigate = useNavigate();

  return (
    <Card
      title={
        <div className="flex items-center gap-2">
          <ClipboardCheck className="h-5 w-5 text-amber-600" />
          <span>İnceleme Bekleyen Görevler (HITL)</span>
        </div>
      }
      action={
        <Button
          size="sm"
          variant="ghost"
          rightIcon={<ArrowRight className="h-4 w-4" />}
          onClick={() => navigate('/reviews')}
        >
          Kuyruğa Git
        </Button>
      }
    >
      {isLoading ? (
        <div className="p-8 text-center text-xs text-slate-400 animate-pulse">
          Görevler yükleniyor...
        </div>
      ) : tasks.length === 0 ? (
        <div className="p-8 text-center text-xs text-slate-400">
          İnceleme bekleyen görev bulunmuyor.
        </div>
      ) : (
        <div className="divide-y divide-slate-100">
          {tasks.slice(0, 4).map((task) => (
            <div
              key={task.task_id}
              className="py-3 first:pt-0 last:pb-0 flex items-center justify-between gap-3 text-xs"
            >
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-slate-900">
                    Görev #{task.task_id} (Evrak #{task.document_id})
                  </span>
                  <Badge status={task.status} size="sm" />
                </div>
                <p className="text-[11px] text-slate-600 truncate mt-0.5" title={task.reason}>
                  {task.reason}
                </p>
                <div className="flex items-center gap-2 text-[10px] text-slate-400 mt-1">
                  <span>Öncelik: <strong className="text-slate-600 uppercase">{task.severity}</strong></span>
                  <span>•</span>
                  <span>{formatDate(task.created_at)}</span>
                </div>
              </div>

              <Button
                size="sm"
                variant="outline"
                onClick={() => navigate(`/reviews/${task.task_id}`)}
              >
                Karar Ver
              </Button>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
};

export default PendingTasksWidget;
