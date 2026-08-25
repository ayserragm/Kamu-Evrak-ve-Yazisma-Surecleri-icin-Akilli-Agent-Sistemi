import apiClient from './client';
import { AIRequest, AIResponse } from '../types/ai';

export const aiApi = {
  /**
   * Resmî Yazışmalar Kılavuzu RAG bilgi tabanında arama yapar ve LLM yanıtı döner.
   */
  chat: async (request: AIRequest): Promise<AIResponse> => {
    return apiClient.post<AIResponse>('/ai/chat', request);
  },

  /**
   * Backend sistem sağlık kontrolü.
   */
  healthCheck: async (): Promise<{ status: string }> => {
    return apiClient.get<{ status: string }>('/health');
  },
};

export default aiApi;
