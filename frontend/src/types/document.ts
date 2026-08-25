export type DocumentType =
  | 'PETITION'
  | 'OFFICIAL_LETTER'
  | 'REQUEST'
  | 'RESPONSE'
  | 'NOTIFICATION'
  | 'REFERRAL'
  | 'COMPLAINT'
  | 'INFORMATION_REQUEST'
  | 'REPORT'
  | 'INVITATION'
  | 'OTHER'
  | 'UNKNOWN';

export type EntityType =
  | 'PERSON'
  | 'INSTITUTION'
  | 'DEPARTMENT'
  | 'DATE'
  | 'DOCUMENT_NUMBER'
  | 'SUBJECT'
  | 'LOCATION'
  | 'LEGAL_REFERENCE'
  | 'OTHER';

export interface ExtractedEntity {
  entity_type: EntityType;
  value: string;
  confidence: number;
  source_text?: string | null;
}

export interface MissingInformation {
  field: string;
  reason: string;
  severity: 'low' | 'medium' | 'high';
  required_for_drafting: boolean;
}

export interface RuleReference {
  rule_id: string;
  rule_title: string;
  description: string;
  is_mandatory: boolean;
}

export interface SourceReference {
  chunk_id: string;
  section_title: string;
  relevance_score: number;
  excerpt?: string | null;
}

export interface DocumentAnalysis {
  document_type: DocumentType;
  document_type_confidence: number;
  subject?: string | null;
  summary: string;
  sender?: string | null;
  sender_tier?: string | null;
  recipient?: string | null;
  recipient_tier?: string | null;
  referenced_institutions: string[];
  extracted_entities: ExtractedEntity[];
  detected_actions: string[];
  missing_information: MissingInformation[];
  applicable_rules: RuleReference[];
  recommended_department?: string | null;
  urgency: 'normal' | 'urgent' | 'very_urgent';
  requires_official_reply: boolean;
  requires_draft: boolean;
  is_grounded: boolean;
  confidence: 'high' | 'medium' | 'general' | 'unsupported';
  sources: SourceReference[];
  warnings: string[];
}

export interface AttachmentItem {
  id: number;
  document_id?: number;
  filename: string;
  content_type: string;
  file_size_bytes: number;
  checksum_sha256?: string;
  ocr_status: string;
  page_count: number;
  uploaded_at?: string;
}

export interface DocumentListItem {
  id: number;
  correlation_id: string;
  document_number?: string | null;
  document_type: string;
  source: string;
  subject?: string | null;
  sender?: string | null;
  recipient?: string | null;
  current_workflow_state: string;
  status: string;
  needs_human_review: boolean;
  classification_confidence: number;
  created_at: string;
  attachment_count: number;
}

export interface DocumentDetail {
  id: number;
  correlation_id: string;
  document_number?: string | null;
  document_type: string;
  source: string;
  subject?: string | null;
  sender?: string | null;
  recipient?: string | null;
  sanitized_text?: string | null;
  current_workflow_state: string;
  status: string;
  needs_human_review: boolean;
  classification_confidence: number;
  created_at: string;
  attachments: AttachmentItem[];
}
