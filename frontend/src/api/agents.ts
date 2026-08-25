import apiClient from './client';
import { DocumentAnalysis } from '../types/document';
import { DraftResult, ProcessResponse } from '../types/draft';
import { ProcessRequest } from '../types/ai';

export const agentsApi = {
  /**
   * Agent 1: Evrak Sınıflandırma ve İçerik Analizi
   */
  analyze: async (request: ProcessRequest): Promise<DocumentAnalysis> => {
    return apiClient.post<DocumentAnalysis>('/api/v1/agents/analyze', request);
  },

  /**
   * Agent 2: Resmî Yazı Taslaklama ve Birim Yönlendirme
   */
  draft: async (analysis: DocumentAnalysis, senderContext?: string): Promise<DraftResult> => {
    return apiClient.post<DraftResult>('/api/v1/agents/draft', analysis, {
      params: senderContext ? { sender_context: senderContext } : undefined
    });
  },

  /**
   * Agent 3: Uçtan Uca Çok Ajanlı İş Akışı ve Kalite Kapısı
   */
  process: async (request: ProcessRequest): Promise<ProcessResponse> => {
    return apiClient.post<ProcessResponse>('/api/v1/agents/process', request);
  },
};

export default agentsApi;
