import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import Card from '../../components/ui/Card';
import Button from '../../components/ui/Button';
import Badge from '../../components/ui/Badge';
import Alert from '../../components/ui/Alert';
import Modal from '../../components/ui/Modal';
import Input, { Textarea } from '../../components/ui/Input';
import Spinner from '../../components/ui/Spinner';
import tasksApi from '../../api/tasks';
import { TaskDetailResponse } from '../../types/tasks';
import { useAuth } from '../../context/AuthContext';
import { formatDate } from '../../utils/formatters';
import {
  ArrowLeft,
  CheckCircle2,
  XCircle,
  RotateCcw,
  Edit3,
  UserCheck,
  ShieldAlert,
  FileText,
  Building2,
} from 'lucide-react';

export const ReviewDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [task, setTask] = useState<TaskDetailResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  // Modallar
  const [isApproveModalOpen, setIsApproveModalOpen] = useState(false);
  const [isRejectModalOpen, setIsRejectModalOpen] = useState(false);
  const [isRevisionModalOpen, setIsRevisionModalOpen] = useState(false);
  const [isEditDraftModalOpen, setIsEditDraftModalOpen] = useState(false);

  // Form State'leri
  const [reviewerNote, setReviewerNote] = useState('');
  const [rejectReason, setRejectReason] = useState('');
  const [revisionNote, setRevisionNote] = useState('');

  // Draft Edit Form
  const [draftSubject, setDraftSubject] = useState('');
  const [draftBody, setDraftBody] = useState('');
  const [draftRecipient, setDraftRecipient] = useState('');
  const [draftSignatory, setDraftSignatory] = useState('');

  const [isSubmitting, setIsSubmitting] = useState(false);

  const fetchTaskDetail = useCallback(async () => {
    if (!id) return;
    const taskId = parseInt(id, 10);
    if (isNaN(taskId)) {
      setError('Geçersiz görev ID.');
      setIsLoading(false);
      return;
    }

    setIsLoading(true);
    setError(null);
    try {
      const res = await tasksApi.getById(taskId);
      setTask(res);
      if (res.draft) {
        setDraftSubject(res.draft.subject || '');
        setDraftBody(res.draft.body || '');
        setDraftRecipient(res.draft.recipient || '');
        setDraftSignatory(res.draft.signatory_title || '');
      }
    } catch (err: any) {
      setError(err.message || 'Görev detayları alınamadı.');
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchTaskDetail();
  }, [fetchTaskDetail]);

  const handleClaim = async () => {
    if (!task) return;
    setIsSubmitting(true);
    try {
      await tasksApi.claim(task.task_id, {
        assigned_to: user?.name || 'Uzman Memur',
      });
      setSuccessMessage('Görev üzerinize atandı.');
      fetchTaskDetail();
    } catch (err: any) {
      setError(err.message || 'Görev sahiplenirken hata oluştu.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleApprove = async () => {
    if (!task) return;
    setIsSubmitting(true);
    try {
      await tasksApi.approve(task.task_id, {
        reviewer_id: user?.name || 'Uzman Memur',
        reviewer_note: reviewerNote || undefined,
      });
      setIsApproveModalOpen(false);
      setSuccessMessage('Evrak ve taslak başarıyla onaylandı.');
      fetchTaskDetail();
    } catch (err: any) {
      setError(err.message || 'Onaylama sırasında hata oluştu.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleReject = async () => {
    if (!task || !rejectReason.trim()) return;
    setIsSubmitting(true);
    try {
      await tasksApi.reject(task.task_id, {
        reviewer_id: user?.name || 'Uzman Memur',
        reason: rejectReason,
      });
      setIsRejectModalOpen(false);
      setSuccessMessage('Evrak gerekçe belirtilerek reddedildi.');
      fetchTaskDetail();
    } catch (err: any) {
      setError(err.message || 'Ret işlemi sırasında hata oluştu.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleRequestRevision = async () => {
    if (!task || !revisionNote.trim()) return;
    setIsSubmitting(true);
    try {
      await tasksApi.requestRevision(task.task_id, {
        reviewer_id: user?.name || 'Uzman Memur',
        note: revisionNote,
      });
      setIsRevisionModalOpen(false);
      setSuccessMessage('Revizyon talebi sisteme iletildi.');
      fetchTaskDetail();
    } catch (err: any) {
      setError(err.message || 'Revizyon talebi sırasında hata oluştu.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleEditDraft = async () => {
    if (!task) return;
    setIsSubmitting(true);
    try {
      await tasksApi.editDraft(task.task_id, {
        reviewer_id: user?.name || 'Uzman Memur',
        subject: draftSubject || undefined,
        body: draftBody || undefined,
        recipient: draftRecipient || undefined,
        signatory_title: draftSignatory || undefined,
      });
      setIsEditDraftModalOpen(false);
      setSuccessMessage('Taslak güncellendi ve kural motoru tarafından yeniden doğrulandı.');
      fetchTaskDetail();
    } catch (err: any) {
      setError(err.message || 'Taslak düzenlenirken hata oluştu.');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoading) {
    return <Spinner size="lg" text="Görev ve evrak detayları yükleniyor..." className="py-24" />;
  }

  if (error || !task) {
    return (
      <div className="space-y-4">
        <Button
          variant="outline"
          size="sm"
          leftIcon={<ArrowLeft className="h-4 w-4" />}
          onClick={() => navigate('/reviews')}
        >
          Kuyruğa Dön
        </Button>
        <Alert type="error">{error || 'Görev bulunamadı.'}</Alert>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Üst Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <Button
            variant="outline"
            size="sm"
            leftIcon={<ArrowLeft className="h-4 w-4" />}
            onClick={() => navigate('/reviews')}
          >
            İnceleme Kuyruğu
          </Button>
          <div>
            <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2">
              <span>Görev #{task.task_id} — Karar Arayüzü</span>
              <Badge status={task.status} />
            </h1>
            <p className="text-xs text-slate-500 mt-0.5">
              İlişkili Evrak ID: #{task.document_id} • Oluşturulma: {formatDate(task.created_at)}
            </p>
          </div>
        </div>

        {/* Karar Eylemleri */}
        <div className="flex flex-wrap items-center gap-2">
          {!task.assigned_to && (
            <Button
              variant="secondary"
              size="sm"
              leftIcon={<UserCheck className="h-4 w-4" />}
              onClick={handleClaim}
              isLoading={isSubmitting}
            >
              Görevi Üzerime Al
            </Button>
          )}

          <Button
            variant="outline"
            size="sm"
            leftIcon={<Edit3 className="h-4 w-4" />}
            onClick={() => setIsEditDraftModalOpen(true)}
          >
            Taslağı Düzenle
          </Button>

          <Button
            variant="outline"
            size="sm"
            leftIcon={<RotateCcw className="h-4 w-4" />}
            onClick={() => setIsRevisionModalOpen(true)}
          >
            Revizyon İste
          </Button>

          <Button
            variant="danger"
            size="sm"
            leftIcon={<XCircle className="h-4 w-4" />}
            onClick={() => setIsRejectModalOpen(true)}
          >
            Reddet
          </Button>

          <Button
            size="sm"
            leftIcon={<CheckCircle2 className="h-4 w-4" />}
            onClick={() => setIsApproveModalOpen(true)}
            className="bg-emerald-700 hover:bg-emerald-800"
          >
            Onayla & Tamamla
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

      {/* İnceleme Gerekçesi Kartı */}
      <div className="rounded-xl border border-amber-200 bg-amber-50/80 p-4 text-xs text-amber-950 flex items-start gap-3">
        <ShieldAlert className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
        <div className="flex-1">
          <div className="font-bold text-sm">İnceleme Nedeni / Gerekçesi</div>
          <p className="mt-1 leading-relaxed">{task.reason}</p>
          <div className="mt-2 flex items-center gap-4 text-[11px] text-amber-900">
            <span>Öncelik Seviyesi: <strong className="uppercase font-semibold">{task.severity}</strong></span>
            <span>Atanan Memur: <strong className="font-semibold">{task.assigned_to || 'Atama Bekliyor'}</strong></span>
          </div>
        </div>
      </div>

      {/* Evrak Bilgileri ve Taslak Karşılaştırma */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Sol: Gelen Evrak ve Metin */}
        <Card
          title={
            <div className="flex items-center gap-2">
              <FileText className="h-5 w-5 text-kamu-800" />
              <span>Gelen Evrak Bilgisi (KVKK Maskeli)</span>
            </div>
          }
        >
          <div className="space-y-3 text-xs">
            <div>
              <span className="font-semibold text-slate-500 block">Konu:</span>
              <span className="text-slate-900 font-medium">{task.document?.subject || 'Belirtilmedi'}</span>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <span className="font-semibold text-slate-500 block">Gönderen:</span>
                <span className="text-slate-900 font-medium">{task.document?.sender || 'Belirtilmedi'}</span>
              </div>
              <div>
                <span className="font-semibold text-slate-500 block">Muhatap:</span>
                <span className="text-slate-900 font-medium">{task.document?.recipient || 'Belirtilmedi'}</span>
              </div>
            </div>

            <div className="pt-2">
              <span className="font-semibold text-slate-500 block mb-1">Evrak Metni:</span>
              <div className="bg-slate-50 p-3 rounded-lg border border-slate-200 font-mono text-xs max-h-64 overflow-y-auto whitespace-pre-wrap">
                {task.document?.sanitized_text || 'Metin içeriği bulunmuyor.'}
              </div>
            </div>
          </div>
        </Card>

        {/* Sağ: Üretilen Resmî Yazı Taslağı */}
        <Card
          title={
            <div className="flex items-center gap-2">
              <Building2 className="h-5 w-5 text-kamu-800" />
              <span>Resmî Yazı Taslağı (Agent 2)</span>
            </div>
          }
          action={
            <span className="text-xs font-semibold text-slate-700 bg-slate-100 px-2 py-0.5 rounded">
              Kapanış: {task.draft?.closing_phrase || '—'}
            </span>
          }
        >
          <div className="space-y-3 text-xs">
            <div>
              <span className="font-semibold text-slate-500 block">Taslak Konusu:</span>
              <span className="text-slate-900 font-medium">{task.draft?.subject || '—'}</span>
            </div>
            <div>
              <span className="font-semibold text-slate-500 block">Muhatap Makam:</span>
              <span className="text-slate-900 font-medium">{task.draft?.recipient || '—'}</span>
            </div>
            <div>
              <span className="font-semibold text-slate-500 block mb-1">Resmî Metin:</span>
              <div className="bg-slate-50 p-3 rounded-lg border border-slate-200 font-sans text-xs max-h-64 overflow-y-auto whitespace-pre-wrap leading-relaxed">
                {task.draft?.body || 'Taslak metni oluşturulmadı.'}
              </div>
            </div>
          </div>
        </Card>
      </div>

      {/* Onaylama Modalı */}
      <Modal
        isOpen={isApproveModalOpen}
        onClose={() => setIsApproveModalOpen(false)}
        title="Evrakı ve Taslağı Onayla"
        footer={
          <div className="flex items-center gap-2">
            <Button variant="outline" onClick={() => setIsApproveModalOpen(false)}>
              Vazgeç
            </Button>
            <Button
              onClick={handleApprove}
              isLoading={isSubmitting}
              className="bg-emerald-700 hover:bg-emerald-800"
            >
              Onayı Kaydet
            </Button>
          </div>
        }
      >
        <div className="space-y-3 text-xs">
          <p className="text-slate-600">
            Evrakı onayladığınızda iş akışı <strong>COMPLETED</strong> durumuna geçirilecek ve resmî yazı süreci tamamlanacaktır.
          </p>
          <Textarea
            label="Onay Notu / İdari Açıklama (Opsiyonel)"
            value={reviewerNote}
            onChange={(e) => setReviewerNote(e.target.value)}
            placeholder="Mevzuata uygunluğu incelenerek onaylanmıştır..."
            rows={3}
          />
        </div>
      </Modal>

      {/* Ret Modalı */}
      <Modal
        isOpen={isRejectModalOpen}
        onClose={() => setIsRejectModalOpen(false)}
        title="Evrakı Reddet"
        footer={
          <div className="flex items-center gap-2">
            <Button variant="outline" onClick={() => setIsRejectModalOpen(false)}>
              Vazgeç
            </Button>
            <Button
              variant="danger"
              onClick={handleReject}
              disabled={!rejectReason.trim()}
              isLoading={isSubmitting}
            >
              Reddet
            </Button>
          </div>
        }
      >
        <div className="space-y-3 text-xs">
          <p className="text-slate-600">
            Evrakı reddettiğinizde iş akışı sonlandırılacaktır. Ret gerekçesinin belirtilmesi zorunludur.
          </p>
          <Textarea
            label="Ret Gerekçesi *"
            value={rejectReason}
            onChange={(e) => setRejectReason(e.target.value)}
            placeholder="Evrak kapsamı ve talebi idaremiz görev alanına girmemektedir..."
            rows={3}
            required
          />
        </div>
      </Modal>

      {/* Revizyon Modalı */}
      <Modal
        isOpen={isRevisionModalOpen}
        onClose={() => setIsRevisionModalOpen(false)}
        title="Revizyon Talep Et"
        footer={
          <div className="flex items-center gap-2">
            <Button variant="outline" onClick={() => setIsRevisionModalOpen(false)}>
              Vazgeç
            </Button>
            <Button
              onClick={handleRequestRevision}
              disabled={!revisionNote.trim()}
              isLoading={isSubmitting}
            >
              Revizyon Talebi Gönder
            </Button>
          </div>
        }
      >
        <div className="space-y-3 text-xs">
          <p className="text-slate-600">
            Taslak veya analiz için düzeltme talep edildiğinde görev durumu <strong>REVISION_REQUESTED</strong> olarak güncellenir.
          </p>
          <Textarea
            label="Revizyon ve Düzeltme Notu *"
            value={revisionNote}
            onChange={(e) => setRevisionNote(e.target.value)}
            placeholder="Muhatap birimin veya ilgi tutulan evrakın güncellenmesi gerekmektedir..."
            rows={3}
            required
          />
        </div>
      </Modal>

      {/* Taslak Düzenleme Modalı */}
      <Modal
        isOpen={isEditDraftModalOpen}
        onClose={() => setIsEditDraftModalOpen(false)}
        title="Taslak Alanlarını Düzenle & Kural Motorunu Çalıştır"
        maxWidth="2xl"
        footer={
          <div className="flex items-center gap-2">
            <Button variant="outline" onClick={() => setIsEditDraftModalOpen(false)}>
              Vazgeç
            </Button>
            <Button
              onClick={handleEditDraft}
              isLoading={isSubmitting}
              className="bg-kamu-800 hover:bg-kamu-900"
            >
              Kaydet & Yeniden Doğrula
            </Button>
          </div>
        }
      >
        <div className="space-y-4 text-xs">
          <Alert type="info">
            Taslak alanlarını değiştirdiğinizde hiyerarşi ve yönlendirme kuralları backend HierarchyService tarafından otomatik olarak yeniden doğrulanacaktır.
          </Alert>

          <Input
            label="Yazı Konusu"
            value={draftSubject}
            onChange={(e) => setDraftSubject(e.target.value)}
          />

          <Input
            label="Muhatap Makam"
            value={draftRecipient}
            onChange={(e) => setDraftRecipient(e.target.value)}
          />

          <Input
            label="İmza Yetkilisi Unvanı"
            value={draftSignatory}
            onChange={(e) => setDraftSignatory(e.target.value)}
          />

          <Textarea
            label="Resmî Yazı Metni Gövdesi"
            value={draftBody}
            onChange={(e) => setDraftBody(e.target.value)}
            rows={6}
          />
        </div>
      </Modal>
    </div>
  );
};

export default ReviewDetailPage;
