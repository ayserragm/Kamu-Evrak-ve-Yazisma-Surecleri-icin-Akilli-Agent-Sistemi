import React, { useState, useEffect, useCallback } from 'react';
import StatCard from '../../components/dashboard/StatCard';
import RecentDocumentsWidget from '../../components/dashboard/RecentDocumentsWidget';
import PendingTasksWidget from '../../components/dashboard/PendingTasksWidget';
import QuickActionsWidget from '../../components/dashboard/QuickActionsWidget';
import DocumentUploadModal from '../../components/documents/DocumentUploadModal';
import Alert from '../../components/ui/Alert';
import { Files, Clock, CheckCircle2, AlertTriangle, Archive, RefreshCw } from 'lucide-react';
import Button from '../../components/ui/Button';
import documentsApi from '../../api/documents';
import tasksApi from '../../api/tasks';
import { DocumentListItem } from '../../types/document';
import { TaskSummaryResponse } from '../../types/tasks';

export const DashboardPage: React.FC = () => {
  const [documents, setDocuments] = useState<DocumentListItem[]>([]);
  const [tasks, setTasks] = useState<TaskSummaryResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);

  const fetchData = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [docsRes, tasksRes] = await Promise.all([
        documentsApi.list({ limit: 50 }),
        tasksApi.list({ limit: 50 }),
      ]);
      setDocuments(docsRes || []);
      setTasks(tasksRes || []);
    } catch (err: any) {
      setError(err.message || 'Veriler yüklenirken bir sorun oluştu.');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Dinamik İstatistik Hesaplamaları (Backend gerçek verilerinden)
  const totalDocuments = documents.length;
  const pendingProcessing = documents.filter((d) =>
    ['RECEIVED', 'ANALYZING', 'ROUTING', 'DRAFTING'].includes(d.current_workflow_state)
  ).length;
  const pendingReviews = tasks.filter((t) =>
    ['PENDING', 'OPEN', 'IN_REVIEW', 'CLAIMED', 'REVISION_REQUESTED'].includes(t.status)
  ).length;
  const completedDocuments = documents.filter((d) => d.current_workflow_state === 'COMPLETED' || d.status === 'APPROVED').length;
  const archivedOrRejected = documents.filter((d) => d.status === 'ARCHIVED' || d.status === 'REJECTED').length;

  return (
    <div className="space-y-6">
      {/* Sayfa Başlığı ve Yenileme Butonu */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-slate-900">
            Yönetim Gösterge Paneli
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
            Gelen resmî evraklar, 3 ajanlı iş akışları ve memur inceleme kuyruğu genel görünümü
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            leftIcon={<RefreshCw className={`h-4 w-4 ${isLoading ? 'animate-spin' : ''}`} />}
            onClick={fetchData}
            disabled={isLoading}
          >
            Yenile
          </Button>
          <Button
            size="sm"
            onClick={() => setIsUploadModalOpen(true)}
            className="bg-kamu-800 hover:bg-kamu-900"
          >
            Yeni Evrak Yükle
          </Button>
        </div>
      </div>

      {error && (
        <Alert type="error" onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* KPI İstatistik Kartları */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard
          title="Toplam Evrak"
          value={totalDocuments}
          icon={<Files className="h-5 w-5" />}
          description="Sistemdeki tüm kayıtlar"
          variant="default"
        />
        <StatCard
          title="İşlem Bekleyen"
          value={pendingProcessing}
          icon={<Clock className="h-5 w-5" />}
          description="Pipeline'da işlenenler"
          variant="blue"
        />
        <StatCard
          title="İnceleme Bekleyen"
          value={pendingReviews}
          icon={<AlertTriangle className="h-5 w-5" />}
          description="HITL memur onayı gerekenler"
          variant="amber"
        />
        <StatCard
          title="Tamamlanan"
          value={completedDocuments}
          icon={<CheckCircle2 className="h-5 w-5" />}
          description="Doğrulanıp sonuçlananlar"
          variant="emerald"
        />
        <StatCard
          title="Arşivlenen / Ret"
          value={archivedOrRejected}
          icon={<Archive className="h-5 w-5" />}
          description="Arşiv veya reddedilenler"
          variant="default"
        />
      </div>

      {/* Hızlı İşlemler */}
      <QuickActionsWidget onUploadClick={() => setIsUploadModalOpen(true)} />

      {/* Alt Grid: Son Evraklar & Bekleyen Görevler */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <RecentDocumentsWidget documents={documents} isLoading={isLoading} />
        <PendingTasksWidget tasks={tasks} isLoading={isLoading} />
      </div>

      {/* Evrak Yükleme Modalı */}
      <DocumentUploadModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        onSuccess={fetchData}
      />
    </div>
  );
};

export default DashboardPage;
