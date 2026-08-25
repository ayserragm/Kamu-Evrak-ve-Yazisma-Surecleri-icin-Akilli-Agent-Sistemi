import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import DocumentInfoCard from '../../components/documents/DocumentInfoCard';
import DocumentContentViewer from '../../components/documents/DocumentContentViewer';
import AttachmentList from '../../components/documents/AttachmentList';
import AIAnalysisCard from '../../components/analysis/AIAnalysisCard';
import RoutingCard from '../../components/analysis/RoutingCard';
import DraftPreviewCard from '../../components/analysis/DraftPreviewCard';
import WorkflowTimeline from '../../components/documents/WorkflowTimeline';
import AuditTrailViewer from '../../components/documents/AuditTrailViewer';
import Tabs, { TabItem } from '../../components/ui/Tabs';
import Button from '../../components/ui/Button';
import Alert from '../../components/ui/Alert';
import Spinner from '../../components/ui/Spinner';
import documentsApi from '../../api/documents';
import { DocumentDetail } from '../../types/document';
import { WorkflowInstanceItem, AuditLogItem, ProcessResponse } from '../../types/draft';
import { ArrowLeft, Sparkles, RefreshCw, Archive } from 'lucide-react';

export const DocumentDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [document, setDocument] = useState<DocumentDetail | null>(null);
  const [workflows, setWorkflows] = useState<WorkflowInstanceItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [processResult, setProcessResult] = useState<ProcessResponse | null>(null);

  const [isLoading, setIsLoading] = useState(true);
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState('overview');

  const fetchDocumentData = useCallback(async () => {
    if (!id) return;
    const docId = parseInt(id, 10);
    if (isNaN(docId)) {
      setError('Geçersiz evrak numarası.');
      setIsLoading(false);
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const [docRes, wfRes, auditRes] = await Promise.all([
        documentsApi.getById(docId),
        documentsApi.getWorkflow(docId).catch(() => []),
        documentsApi.getAuditTrail(docId).catch(() => []),
      ]);

      setDocument(docRes);
      setWorkflows(wfRes || []);
      setAuditLogs(auditRes || []);
    } catch (err: any) {
      setError(err.message || 'Evrak detayları yüklenemedi.');
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchDocumentData();
  }, [fetchDocumentData]);

  const handleProcessWorkflow = async () => {
    if (!document) return;
    setIsProcessing(true);
    setError(null);
    setSuccessMessage(null);

    try {
      const result = await documentsApi.process(document.id, {
        sender_context: 'Genel Evrak ve Yazışma Dairesi',
      });
      setProcessResult(result);
      setSuccessMessage('3 Ajanlı iş akışı ve kalite kapıları başarıyla tamamlandı.');
      fetchDocumentData();
    } catch (err: any) {
      setError(err.message || 'İş akışı yürütülürken bir hata oluştu.');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleArchive = async () => {
    if (!document) return;
    if (!window.confirm('Bu evrakı arşivlemek istediğinize emin misiniz?')) return;

    try {
      await documentsApi.archive(document.id);
      setSuccessMessage('Evrak başarıyla arşivlendi.');
      fetchDocumentData();
    } catch (err: any) {
      setError(err.message || 'Arşivleme sırasında hata oluştu.');
    }
  };

  if (isLoading) {
    return <Spinner size="lg" text="Evrak detayları ve analiz kayıtları yükleniyor..." className="py-24" />;
  }

  if (error || !document) {
    return (
      <div className="space-y-4">
        <Button
          variant="outline"
          size="sm"
          leftIcon={<ArrowLeft className="h-4 w-4" />}
          onClick={() => navigate('/documents')}
        >
          Evrak Listesine Dön
        </Button>
        <Alert type="error">{error || 'Evrak bulunamadı.'}</Alert>
      </div>
    );
  }

  const tabs: TabItem[] = [
    { id: 'overview', label: 'Genel Bakış & Metin' },
    { id: 'analysis', label: 'AI Analizi & Yönlendirme' },
    { id: 'draft', label: 'Resmî Yazı Taslağı' },
    { id: 'workflow', label: 'İş Akışı & Zaman Çizelgesi' },
    { id: 'audit', label: 'Denetim İzi (Audit)' },
  ];

  return (
    <div className="space-y-6">
      {/* Üst Bar: Geri Dönüş ve Eylemler */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <Button
            variant="outline"
            size="sm"
            leftIcon={<ArrowLeft className="h-4 w-4" />}
            onClick={() => navigate('/documents')}
          >
            Evrak Listesi
          </Button>
          <div>
            <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2">
              <span>Evrak Detayı: {document.document_number || `DOC-${document.id}`}</span>
            </h1>
            <p className="text-xs text-slate-500 font-mono mt-0.5">
              Korelasyon ID: {document.correlation_id}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            leftIcon={<RefreshCw className="h-4 w-4" />}
            onClick={fetchDocumentData}
          >
            Yenile
          </Button>

          <Button
            variant="danger"
            size="sm"
            leftIcon={<Archive className="h-4 w-4" />}
            onClick={handleArchive}
          >
            Arşivle
          </Button>

          <Button
            size="sm"
            onClick={handleProcessWorkflow}
            isLoading={isProcessing}
            leftIcon={<Sparkles className="h-4 w-4" />}
            className="bg-emerald-700 hover:bg-emerald-800"
          >
            3 Ajanlı İş Akışını Başlat
          </Button>
        </div>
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

      {/* Evrak Temel Bilgi Kartı */}
      <DocumentInfoCard document={document} />

      {/* Sekmeli Detay Gezintisi */}
      <Tabs tabs={tabs} activeTab={activeTab} onChange={setActiveTab} />

      {/* Sekme İçerikleri */}
      {activeTab === 'overview' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-6">
            <DocumentContentViewer content={document.sanitized_text} />
          </div>
          <div className="space-y-6">
            <AttachmentList attachments={document.attachments || []} />
          </div>
        </div>
      )}

      {activeTab === 'analysis' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-6">
            <AIAnalysisCard
              analysis={processResult?.analysis}
              needsHumanReview={document.needs_human_review}
            />
          </div>
          <div className="space-y-6">
            <RoutingCard routing={processResult?.routing} />
          </div>
        </div>
      )}

      {activeTab === 'draft' && (
        <div className="space-y-6">
          <DraftPreviewCard
            draft={processResult?.draft}
            onEditClick={() => navigate('/reviews')}
          />
        </div>
      )}

      {activeTab === 'workflow' && (
        <div className="space-y-6">
          <WorkflowTimeline
            workflows={workflows}
            currentState={document.current_workflow_state}
          />
        </div>
      )}

      {activeTab === 'audit' && (
        <div className="space-y-6">
          <AuditTrailViewer logs={auditLogs} />
        </div>
      )}
    </div>
  );
};

export default DocumentDetailPage;
