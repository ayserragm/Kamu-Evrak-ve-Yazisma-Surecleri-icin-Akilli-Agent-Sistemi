import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import DataTable, { Column } from '../../components/ui/DataTable';
import Badge from '../../components/ui/Badge';
import Button from '../../components/ui/Button';
import Alert from '../../components/ui/Alert';
import tasksApi from '../../api/tasks';
import { TaskSummaryResponse } from '../../types/tasks';
import { formatDate } from '../../utils/formatters';
import { useAuth } from '../../context/AuthContext';
import { ClipboardCheck, UserCheck, Eye, RefreshCw } from 'lucide-react';

export const ReviewQueuePage: React.FC = () => {
  const [tasks, setTasks] = useState<TaskSummaryResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const [statusFilter, setStatusFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');

  const { user } = useAuth();
  const navigate = useNavigate();

  const fetchTasks = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params: any = { limit: 100 };
      if (statusFilter) params.status = statusFilter;
      if (severityFilter) params.severity = severityFilter;

      const res = await tasksApi.list(params);
      setTasks(res || []);
    } catch (err: any) {
      setError(err.message || 'İnceleme görevleri yüklenirken hata oluştu.');
    } finally {
      setIsLoading(false);
    }
  }, [statusFilter, severityFilter]);

  useEffect(() => {
    fetchTasks();
  }, [fetchTasks]);

  const handleClaim = async (taskId: number) => {
    try {
      await tasksApi.claim(taskId, {
        assigned_to: user?.name || 'Uzman Memur',
      });
      setSuccessMessage(`Görev #${taskId} başarıyla üzerinize alındı.`);
      fetchTasks();
    } catch (err: any) {
      setError(err.message || 'Görev sahiplenirken hata oluştu.');
    }
  };

  const columns: Column<TaskSummaryResponse>[] = [
    {
      key: 'task_id',
      header: 'Görev ID / Evrak ID',
      render: (task) => (
        <div>
          <div className="font-bold text-slate-900">Görev #{task.task_id}</div>
          <div className="text-[11px] text-slate-500">Evrak ID: #{task.document_id}</div>
        </div>
      ),
    },
    {
      key: 'reason',
      header: 'İnceleme Gerekçesi',
      render: (task) => (
        <div className="max-w-xs sm:max-w-md">
          <div className="font-medium text-slate-800 line-clamp-2" title={task.reason}>
            {task.reason}
          </div>
        </div>
      ),
    },
    {
      key: 'severity',
      header: 'Öncelik / Seviye',
      render: (task) => {
        const sev = (task.severity || 'medium').toLowerCase();
        return (
          <span
            className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-semibold uppercase ${
              sev === 'critical'
                ? 'bg-rose-100 text-rose-800 border border-rose-200'
                : sev === 'high'
                ? 'bg-amber-100 text-amber-800 border border-amber-200'
                : sev === 'medium'
                ? 'bg-blue-50 text-blue-700 border border-blue-200'
                : 'bg-slate-100 text-slate-700'
            }`}
          >
            {sev}
          </span>
        );
      },
    },
    {
      key: 'status',
      header: 'Durum',
      render: (task) => <Badge status={task.status} size="sm" />,
    },
    {
      key: 'assigned_to',
      header: 'Atanan Memur',
      render: (task) => (
        <div className="text-xs text-slate-700">
          {task.assigned_to ? (
            <span className="font-medium text-slate-900">{task.assigned_to}</span>
          ) : (
            <span className="text-slate-400 italic">Atama Yok</span>
          )}
        </div>
      ),
    },
    {
      key: 'created_at',
      header: 'Oluşturulma',
      render: (task) => (
        <div className="text-xs text-slate-500 whitespace-nowrap">{formatDate(task.created_at)}</div>
      ),
    },
    {
      key: 'actions',
      header: 'İşlemler',
      className: 'text-right',
      render: (task) => (
        <div className="flex items-center justify-end gap-1.5">
          {!task.assigned_to && (
            <Button
              size="sm"
              variant="secondary"
              leftIcon={<UserCheck className="h-3.5 w-3.5" />}
              onClick={() => handleClaim(task.task_id)}
            >
              Üzerime Al
            </Button>
          )}
          <Button
            size="sm"
            variant="outline"
            leftIcon={<Eye className="h-3.5 w-3.5" />}
            onClick={() => navigate(`/reviews/${task.task_id}`)}
          >
            İncele
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Başlık */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-slate-900 flex items-center gap-2">
            <ClipboardCheck className="h-6 w-6 text-amber-600" />
            <span>Memur İnceleme Kuyruğu (Human-in-the-loop)</span>
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
            Düşük güven, eksik bilgi veya deterministik kural uyuşmazlığı nedeniyle onaya düşen evraklar
          </p>
        </div>

        <Button
          variant="outline"
          size="sm"
          leftIcon={<RefreshCw className={`h-4 w-4 ${isLoading ? 'animate-spin' : ''}`} />}
          onClick={fetchTasks}
          disabled={isLoading}
        >
          Yenile
        </Button>
      </div>

      {successMessage && (
        <Alert type="success" onClose={() => setSuccessMessage(null)}>
          {successMessage}
        </Alert>
      )}

      {error && (
        <Alert type="error" onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* Filtreler */}
      <div className="flex flex-wrap items-center gap-3 bg-white p-4 rounded-xl border border-slate-200 text-xs">
        <div>
          <label className="block text-slate-500 font-semibold mb-1">Durum Filtresi:</label>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white py-1.5 px-3 text-xs text-slate-700"
          >
            <option value="">Tümü</option>
            <option value="PENDING">Beklemede (PENDING)</option>
            <option value="IN_REVIEW">İnceleniyor (IN_REVIEW)</option>
            <option value="CLAIMED">Sahiplenildi (CLAIMED)</option>
            <option value="APPROVED">Onaylandı (APPROVED)</option>
            <option value="REJECTED">Reddedildi (REJECTED)</option>
          </select>
        </div>

        <div>
          <label className="block text-slate-500 font-semibold mb-1">Öncelik:</label>
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white py-1.5 px-3 text-xs text-slate-700"
          >
            <option value="">Tümü</option>
            <option value="critical">Kritik</option>
            <option value="high">Yüksek</option>
            <option value="medium">Orta</option>
            <option value="low">Düşük</option>
          </select>
        </div>
      </div>

      {/* Görev Tablosu */}
      <DataTable
        columns={columns}
        data={tasks}
        keyExtractor={(t) => t.task_id}
        isLoading={isLoading}
        error={error}
        onRetry={fetchTasks}
        emptyMessage="İnceleme bekleyen görev bulunmuyor."
      />
    </div>
  );
};

export default ReviewQueuePage;
