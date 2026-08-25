export interface ExtractionResult {
  success: boolean;
  text: string;
  source_type: 'pdf' | 'scanned_pdf' | 'image' | 'text' | 'unknown';
  extraction_method: 'pdf_text' | 'ocr' | 'direct_text' | 'fallback' | 'failed';
  page_count: number;
  character_count: number;
  ocr_used: boolean;
  confidence: number;
  warnings: string[];
  error?: string | null;
  metadata: Record<string, any>;
}

export interface DocumentUploadResponse {
  document_id: number;
  attachment_id: number;
  correlation_id: string;
  filename: string;
  file_type: string;
  file_size: number;
  status: string;
  extraction: ExtractionResult;
  workflow_state: string;
  needs_human_review: boolean;
}

export interface ProcessIngestedRequest {
  sender_context?: string | null;
}
