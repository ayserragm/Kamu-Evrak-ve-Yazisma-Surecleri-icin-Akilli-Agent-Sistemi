/**
 * Frontend güvenlik yardımcıları.
 * Not: Asıl güvenlik ve PII maskeleme backend'dedir.
 * Bu yardımcılar frontend tarafında güvenli gösterim ve UI kaçışlarını yönetir.
 */

export function sanitizePlainText(text?: string | null): string {
  if (!text) return '';
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

export function truncateText(text?: string | null, maxLength: number = 100): string {
  if (!text) return '';
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength) + '...';
}
