import apiClient from './client';
import {
  TaskSummaryResponse,
  TaskDetailResponse,
  TaskClaimRequest,
  TaskApproveRequest,
  TaskRejectRequest,
  TaskRevisionRequest,
  DraftEditRequest
} from '../types/tasks';

export interface ListTasksParams {
  status?: string;
  severity?: string;
  document_id?: number;
  assigned_to?: string;
  skip?: number;
  limit?: number;
}

export const tasksApi = {
  /**
   * Memur inceleme görevlerini listeler.
   */
  list: async (params?: ListTasksParams): Promise<TaskSummaryResponse[]> => {
    return apiClient.get<TaskSummaryResponse[]>('/api/v1/tasks/', { params });
  },

  /**
   * Belirli bir görevin detaylarını ve evrak/taslak verilerini getirir.
   */
  getById: async (taskId: number): Promise<TaskDetailResponse> => {
    return apiClient.get<TaskDetailResponse>(`/api/v1/tasks/${taskId}`);
  },

  /**
   * Görevi memurun üzerine atar (Claim).
   */
  claim: async (taskId: number, req: TaskClaimRequest): Promise<TaskSummaryResponse> => {
    return apiClient.post<TaskSummaryResponse>(`/api/v1/tasks/${taskId}/claim`, req);
  },

  /**
   * Görevi onaylar ve iş akışını tamamlar.
   */
  approve: async (taskId: number, req: TaskApproveRequest): Promise<TaskSummaryResponse> => {
    return apiClient.post<TaskSummaryResponse>(`/api/v1/tasks/${taskId}/approve`, req);
  },

  /**
   * Görevi gerekçe belirterek reddeder.
   */
  reject: async (taskId: number, req: TaskRejectRequest): Promise<TaskSummaryResponse> => {
    return apiClient.post<TaskSummaryResponse>(`/api/v1/tasks/${taskId}/reject`, req);
  },

  /**
   * Taslak veya analiz için revizyon / düzeltme talebi oluşturur.
   */
  requestRevision: async (taskId: number, req: TaskRevisionRequest): Promise<TaskSummaryResponse> => {
    return apiClient.post<TaskSummaryResponse>(`/api/v1/tasks/${taskId}/request-revision`, req);
  },

  /**
   * Memurun taslak alanlarını düzenlemesi ve kural doğrulamasını yeniden işletmesi.
   */
  editDraft: async (taskId: number, req: DraftEditRequest): Promise<{
    success: boolean;
    message: string;
    draft_id: number;
    subject?: string;
    closing_phrase?: string;
    recipient?: string;
    updated_at?: string;
  }> => {
    return apiClient.post(`/api/v1/tasks/${taskId}/edit-draft`, req);
  },
};

export default tasksApi;
