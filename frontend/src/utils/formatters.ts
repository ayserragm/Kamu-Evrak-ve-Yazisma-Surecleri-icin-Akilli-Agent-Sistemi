/**
 * Tarihi Türkiye saat ve format standardına göre biçimlendirir.
 */
export function formatDate(isoString?: string | null): string {
  if (!isoString) return '—';
  try {
    const date = new Date(isoString);
    if (isNaN(date.getTime())) return isoString;
    return new Intl.DateTimeFormat('tr-TR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    }).format(date);
  } catch {
    return isoString;
  }
}

/**
 * Bayt cinsinden dosya boyutunu okunabilir formata dönüştürür.
 */
export function formatBytes(bytes: number, decimals: number = 2): string {
  if (!bytes || bytes === 0) return '0 B';
  const k = 1024;
  const dm = decimals < 0 ? 0 : decimals;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(dm))} ${sizes[i]}`;
}

/**
 * Backend Evrak Türü enum değerlerini resmî Türkçe etiketlere çevirir.
 */
export const DOCUMENT_TYPE_LABELS: Record<string, string> = {
  PETITION: 'Dilekçe / Başvuru',
  OFFICIAL_LETTER: 'Resmî Yazı',
  REQUEST: 'Talep / İstek',
  RESPONSE: 'Cevap Yazısı',
  NOTIFICATION: 'Bildirim / Duyuru',
  REFERRAL: 'Havale / Üst Yazı',
  COMPLAINT: 'Şikayet / İhbar',
  INFORMATION_REQUEST: 'Bilgi Edinme',
  REPORT: 'Rapor / Tutanak',
  INVITATION: 'Davet / Çağrı',
  OTHER: 'Diğer',
  UNKNOWN: 'Belirsiz',
};

export function getDocumentTypeLabel(type?: string | null): string {
  if (!type) return 'Belirtilmedi';
  return DOCUMENT_TYPE_LABELS[type.toUpperCase()] || type;
}

/**
 * İş Akışı ve Evrak Durumları için Türkçe etiketler.
 */
export const WORKFLOW_STATE_LABELS: Record<string, string> = {
  RECEIVED: 'Alındı / Kayıt',
  ANALYZING: 'Analiz Ediliyor',
  ANALYZED: 'Analiz Edildi',
  VALIDATING_ANALYSIS: 'Analiz Doğrulanıyor',
  ROUTING: 'Yönlendiriliyor',
  DRAFTING: 'Taslak Hazırlanıyor',
  VALIDATING_DRAFT: 'Taslak Doğrulanıyor',
  COMPLETED: 'Tamamlandı',
  NEEDS_CLARIFICATION: 'Açıklama Bekliyor',
  NEEDS_HUMAN_REVIEW: 'İnceleme Bekliyor',
  ABSTAINED: 'Çekilme (Mevzuat Dışı)',
  FAILED: 'Başarısız',
  ACTIVE: 'Aktif',
  ARCHIVED: 'Arşivlendi',
  APPROVED: 'Onaylandı',
  REJECTED: 'Reddedildi',
  REVISION_REQUESTED: 'Revizyon İstendi',
  CLAIMED: 'İşleme Alındı',
  IN_REVIEW: 'İnceleniyor',
  PENDING: 'Beklemede',
  OPEN: 'Açık',
};

export function getWorkflowStateLabel(state?: string | null): string {
  if (!state) return 'Bilinmiyor';
  return WORKFLOW_STATE_LABELS[state.toUpperCase()] || state;
}

/**
 * Güven yüzdesini formatlar.
 */
export function formatConfidence(score?: number | null): string {
  if (score === undefined || score === null) return '%—';
  return `%${Math.round(score * 100)}`;
}
