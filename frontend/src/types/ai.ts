export interface SourceInfo {
  source: string;
  section_number?: string | null;
  section_title?: string | null;
  page_start?: number | null;
  page_end?: number | null;
}

export interface AIRequest {
  prompt: string;
}

export interface AIResponse {
  response: string;
  sources: SourceInfo[];
  model?: string | null;
  done_reason?: string | null;
  is_grounded: boolean;
  confidence: 'high' | 'medium' | 'general' | 'unsupported' | string;
}

export interface ProcessRequest {
  document_text: string;
  document_id?: string | null;
  mode?: 'full' | 'analysis_only' | 'draft_only';
  sender_context?: string | null;
}
