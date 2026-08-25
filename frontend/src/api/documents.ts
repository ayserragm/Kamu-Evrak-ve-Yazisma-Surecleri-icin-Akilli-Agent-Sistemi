import apiClient from './client';
import {
  DocumentListItem,
  DocumentDetail,
  AttachmentItem
} from '../types/document';
import {
  DocumentUploadResponse,
  ProcessIngestedRequest
} from '../types/extraction';
import {
  ProcessResponse,
  WorkflowInstanceItem,
  AuditLogItem
} from '../types/draft';

export interface ListDocumentsParams {
  status?: string;
  workflow_state?: string;
  document_type?: string;
  needs_human_review?: boolean;
  skip?: number;
  limit?: number;
}

export const documentsApi = {
  /**
   * Evrak listesini filtrelerle birlikte getirir.
   */
  list: async (params?: ListDocumentsParams): Promise<DocumentListItem[]> => {
    return apiClient.get<DocumentListItem[]>('/api/v1/documents/', { params });
  },

  /**
   * Belirli bir evrakın detaylarını getirir (KVKK maskeli).
   */
  getById: async (documentId: number): Promise<DocumentDetail> => {
    return apiClient.get<DocumentDetail>(`/api/v1/documents/${documentId}`);
  },

  /**
   * Yeni dosya yükler (PDF, Görsel, Metin) ve metin/OCR çıkarımı yapar.
   */
  upload: async (file: File): Promise<DocumentUploadResponse> => {
    return apiClient.upload<DocumentUploadResponse>('/api/v1/documents/upload', file);
  },

  /**
   * Yüklenmiş evrakı 3 ajanlı orkestrasyon iş akışına gönderir.
   */
  process: async (documentId: number, req?: ProcessIngestedRequest): Promise<ProcessResponse> => {
    return apiClient.post<ProcessResponse>(`/api/v1/documents/${documentId}/process`, req);
  },

  /**
   * Evraka ait ek dosyaları listeler.
   */
  getAttachments: async (documentId: number): Promise<AttachmentItem[]> => {
    return apiClient.get<AttachmentItem[]>(`/api/v1/documents/${documentId}/attachments`);
  },

  /**
   * Evrakın iş akışı adımlarını ve durum geçişlerini listeler.
   */
  getWorkflow: async (documentId: number): Promise<WorkflowInstanceItem[]> => {
    return apiClient.get<WorkflowInstanceItem[]>(`/api/v1/documents/${documentId}/workflow`);
  },

  /**
   * Evrakın kronolojik denetim izi (Audit Trail) kayıtlarını getirir.
   */
  getAuditTrail: async (documentId: number): Promise<AuditLogItem[]> => {
    return apiClient.get<AuditLogItem[]>(`/api/v1/documents/${documentId}/audit`);
  },

  /**
   * Evrakı güvenli şekilde arşivler (Soft-delete).
   */
  archive: async (documentId: number): Promise<{ message: string; status: string }> => {
    return apiClient.delete<{ message: string; status: string }>(`/api/v1/documents/${documentId}`);
  },
};

export default documentsApi;
