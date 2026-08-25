import React, { useState, useRef } from 'react';
import Modal from '../ui/Modal';
import Button from '../ui/Button';
import Alert from '../ui/Alert';
import { UploadCloud, File, CheckCircle2, AlertCircle, Sparkles } from 'lucide-react';
import documentsApi from '../../api/documents';
import { DocumentUploadResponse } from '../../types/extraction';
import { formatBytes } from '../../utils/formatters';
import { useNavigate } from 'react-router-dom';

interface DocumentUploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

export const DocumentUploadModal: React.FC<DocumentUploadModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
}) => {
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [uploadResult, setUploadResult] = useState<DocumentUploadResponse | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selected = e.target.files[0];
      if (selected.size > 25 * 1024 * 1024) {
        setError('Dosya boyutu 25 MB sınırını aşamaz.');
        return;
      }
      setFile(selected);
      setError(null);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const selected = e.dataTransfer.files[0];
      if (selected.size > 25 * 1024 * 1024) {
        setError('Dosya boyutu 25 MB sınırını aşamaz.');
        return;
      }
      setFile(selected);
      setError(null);
    }
  };

  const handleUpload = async () => {
    if (!file) return;
    setIsUploading(true);
    setError(null);

    try {
      const res = await documentsApi.upload(file);
      setUploadResult(res);
      onSuccess();
    } catch (err: any) {
      setError(err.message || 'Evrak yüklenirken bir hata oluştu.');
    } finally {
      setIsUploading(false);
    }
  };

  const handleProcessE2E = async () => {
    if (!uploadResult) return;
    setIsProcessing(true);
    setError(null);

    try {
      await documentsApi.process(uploadResult.document_id, {
        sender_context: 'Genel Evrak ve Yazışma Dairesi',
      });
      onSuccess();
      handleClose();
      navigate(`/documents/${uploadResult.document_id}`);
    } catch (err: any) {
      setError(err.message || 'Evrak işlenirken hata oluştu.');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleClose = () => {
    setFile(null);
    setError(null);
    setUploadResult(null);
    onClose();
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      title="Yeni Resmî Evrak Yükle"
      maxWidth="lg"
      footer={
        <div className="flex items-center justify-end gap-2 w-full">
          <Button variant="outline" onClick={handleClose} disabled={isUploading || isProcessing}>
            {uploadResult ? 'Kapat' : 'İptal'}
          </Button>

          {!uploadResult ? (
            <Button
              onClick={handleUpload}
              disabled={!file || isUploading}
              isLoading={isUploading}
              leftIcon={<UploadCloud className="h-4 w-4" />}
            >
              Evrakı Yükle & OCR Uygula
            </Button>
          ) : (
            <Button
              onClick={handleProcessE2E}
              isLoading={isProcessing}
              leftIcon={<Sparkles className="h-4 w-4" />}
              className="bg-emerald-700 hover:bg-emerald-800 focus:ring-emerald-600"
            >
              3 Ajanlı İş Akışını Başlat
            </Button>
          )}
        </div>
      }
    >
      <div className="space-y-4">
        {error && (
          <Alert type="error" onClose={() => setError(null)}>
            {error}
          </Alert>
        )}

        {!uploadResult ? (
          <>
            {/* Dosya Bırakma Alanı */}
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
                file
                  ? 'border-kamu-800 bg-kamu-50/50'
                  : 'border-slate-300 hover:border-kamu-600 bg-slate-50/50 hover:bg-slate-50'
              }`}
            >
              <input
                ref={fileInputRef}
                type="file"
                className="hidden"
                accept=".pdf,.png,.jpg,.jpeg,.txt"
                onChange={handleFileChange}
              />
              <div className="flex flex-col items-center gap-3">
                <div className="flex h-12 w-12 items-center justify-center rounded-full bg-kamu-100 text-kamu-900">
                  <UploadCloud className="h-6 w-6" />
                </div>
                <div>
                  <div className="text-sm font-semibold text-slate-800">
                    Dosyayı buraya sürükleyin veya seçin
                  </div>
                  <p className="text-xs text-slate-500 mt-1">
                    Desteklenen formatlar: PDF, PNG, JPG, JPEG, TXT (Maks. 25 MB)
                  </p>
                </div>
              </div>
            </div>

            {/* Seçili Dosya Özeti */}
            {file && (
              <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-white p-3">
                <div className="flex items-center gap-3">
                  <File className="h-5 w-5 text-kamu-800" />
                  <div>
                    <div className="text-xs font-semibold text-slate-800">{file.name}</div>
                    <div className="text-[11px] text-slate-500">{formatBytes(file.size)}</div>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    setFile(null);
                  }}
                  className="text-xs text-rose-600 hover:underline"
                >
                  Kaldır
                </button>
              </div>
            )}
          </>
        ) : (
          /* Yükleme Başarılı Ekranı */
          <div className="space-y-4">
            <div className="flex items-center gap-3 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-emerald-900">
              <CheckCircle2 className="h-6 w-6 text-emerald-600 shrink-0" />
              <div>
                <h4 className="text-sm font-semibold">Evrak Başarıyla Yüklendi</h4>
                <p className="text-xs text-emerald-800 mt-0.5">
                  Metin çıkarımı ve OCR başarıyla tamamlandı. Doküman ID: #{uploadResult.document_id}
                </p>
              </div>
            </div>

            <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs space-y-2">
              <div className="flex justify-between">
                <span className="text-slate-500">Dosya Adı:</span>
                <span className="font-semibold text-slate-800">{uploadResult.filename}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Çıkarım Yöntemi:</span>
                <span className="font-mono text-slate-800">{uploadResult.extraction.extraction_method}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Sayfa / Karakter:</span>
                <span className="font-semibold text-slate-800">
                  {uploadResult.extraction.page_count} sayfa ({uploadResult.extraction.character_count} karakter)
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">OCR Devreye Girdi mi?:</span>
                <span className="font-semibold text-slate-800">
                  {uploadResult.extraction.ocr_used ? 'Evet' : 'Hayır (Doğrudan Metin)'}
                </span>
              </div>
            </div>

            {uploadResult.needs_human_review && (
              <div className="flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
                <AlertCircle className="h-4 w-4 text-amber-600 shrink-0" />
                <span>Bu evrak düşük güven veya okunamayan kısımlar nedeniyle inceleme gerektirebilir.</span>
              </div>
            )}
          </div>
        )}
      </div>
    </Modal>
  );
};

export default DocumentUploadModal;
