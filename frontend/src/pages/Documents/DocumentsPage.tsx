import React, { useState, useEffect, useCallback } from 'react';
import DocumentTable from '../../components/documents/DocumentTable';
import DocumentUploadModal from '../../components/documents/DocumentUploadModal';
import Input from '../../components/ui/Input';
import Button from '../../components/ui/Button';
import Alert from '../../components/ui/Alert';
import { Search, Filter, UploadCloud, RefreshCw } from 'lucide-react';
import documentsApi from '../../api/documents';
import { DocumentListItem } from '../../types/document';

export const DocumentsPage: React.FC = () => {
  const [documents, setDocuments] = useState<DocumentListItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filtreler
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedWorkflowState, setSelectedWorkflowState] = useState<string>('');
  const [selectedDocType, setSelectedDocType] = useState<string>('');
  const [onlyNeedsReview, setOnlyNeedsReview] = useState<boolean>(false);

  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);

  const fetchDocuments = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params: any = {
        limit: 100,
      };
      if (selectedWorkflowState) params.workflow_state = selectedWorkflowState;
      if (selectedDocType) params.document_type = selectedDocType;
      if (onlyNeedsReview) params.needs_human_review = true;

      const res = await documentsApi.list(params);
      setDocuments(res || []);
    } catch (err: any) {
      setError(err.message || 'Evrak listesi alınırken bir hata oluştu.');
    } finally {
      setIsLoading(false);
    }
  }, [selectedWorkflowState, selectedDocType, onlyNeedsReview]);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  // Frontend içi anlık arama (Konu, Gönderen, Evrak No veya Correlation ID)
  const filteredDocuments = documents.filter((doc) => {
    if (!searchTerm.trim()) return true;
    const term = searchTerm.toLowerCase();
    return (
      (doc.subject && doc.subject.toLowerCase().includes(term)) ||
      (doc.sender && doc.sender.toLowerCase().includes(term)) ||
      (doc.document_number && doc.document_number.toLowerCase().includes(term)) ||
      (doc.correlation_id && doc.correlation_id.toLowerCase().includes(term))
    );
  });

  return (
    <div className="space-y-6">
      {/* Başlık ve Eylemler */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-slate-900">
            Gelen Evrak ve Yazışma Kayıtları
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
            Kuruma intikal eden dilekçeler, resmî yazılar ve çok modlu ekler
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            leftIcon={<RefreshCw className={`h-4 w-4 ${isLoading ? 'animate-spin' : ''}`} />}
            onClick={fetchDocuments}
            disabled={isLoading}
          >
            Yenile
          </Button>
          <Button
            size="sm"
            leftIcon={<UploadCloud className="h-4 w-4" />}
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

      {/* Filtre ve Arama Çubuğu */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {/* Arama */}
          <div className="lg:col-span-2">
            <Input
              type="text"
              placeholder="Konu, gönderen veya evrak no ile ara..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              leftIcon={<Search className="h-4 w-4" />}
            />
          </div>

          {/* İş Akışı Durumu Filtresi */}
          <div>
            <select
              value={selectedWorkflowState}
              onChange={(e) => setSelectedWorkflowState(e.target.value)}
              className="block w-full rounded-lg border border-slate-300 bg-white py-2 px-3 text-xs sm:text-sm text-slate-700 focus:border-kamu-700 focus:outline-none focus:ring-2 focus:ring-kamu-700"
            >
              <option value="">Tüm Durumlar</option>
              <option value="RECEIVED">Kayıt (RECEIVED)</option>
              <option value="ANALYZING">Analiz Ediliyor</option>
              <option value="COMPLETED">Tamamlandı (COMPLETED)</option>
              <option value="NEEDS_HUMAN_REVIEW">İnceleme Bekliyor</option>
              <option value="ABSTAINED">Çekilme (ABSTAINED)</option>
              <option value="FAILED">Başarısız (FAILED)</option>
            </select>
          </div>

          {/* Evrak Türü Filtresi */}
          <div>
            <select
              value={selectedDocType}
              onChange={(e) => setSelectedDocType(e.target.value)}
              className="block w-full rounded-lg border border-slate-300 bg-white py-2 px-3 text-xs sm:text-sm text-slate-700 focus:border-kamu-700 focus:outline-none focus:ring-2 focus:ring-kamu-700"
            >
              <option value="">Tüm Evrak Türleri</option>
              <option value="PETITION">Dilekçe / Başvuru</option>
              <option value="OFFICIAL_LETTER">Resmî Yazı</option>
              <option value="REQUEST">Talep / İstek</option>
              <option value="RESPONSE">Cevap Yazısı</option>
              <option value="NOTIFICATION">Bildirim / Duyuru</option>
              <option value="COMPLAINT">Şikayet / İhbar</option>
            </select>
          </div>
        </div>

        {/* Alt Hızlı Filtre Butonları */}
        <div className="flex items-center justify-between pt-2 border-t border-slate-100 text-xs">
          <div className="flex items-center gap-2">
            <Filter className="h-3.5 w-3.5 text-slate-400" />
            <span className="text-slate-500 font-medium">Hızlı Filtre:</span>
            <button
              onClick={() => setOnlyNeedsReview((prev) => !prev)}
              className={`px-2.5 py-1 rounded-md transition-colors text-xs font-semibold ${
                onlyNeedsReview
                  ? 'bg-amber-100 text-amber-900 border border-amber-300'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              ⚠ Sadece İnceleme Bekleyenler
            </button>
          </div>

          <div className="text-slate-500">
            Toplam <strong className="text-slate-800">{filteredDocuments.length}</strong> evrak listeleniyor
          </div>
        </div>
      </div>

      {/* Evrak Tablosu */}
      <DocumentTable
        documents={filteredDocuments}
        isLoading={isLoading}
        error={error}
        onRetry={fetchDocuments}
        onUploadClick={() => setIsUploadModalOpen(true)}
      />

      {/* Evrak Yükleme Modalı */}
      <DocumentUploadModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        onSuccess={fetchDocuments}
      />
    </div>
  );
};

export default DocumentsPage;
