export type TaskStatus =
  | 'PENDING'
  | 'OPEN'
  | 'IN_REVIEW'
  | 'CLAIMED'
  | 'APPROVED'
  | 'REJECTED'
  | 'REVISION_REQUESTED'
  | 'CANCELLED';

export type TaskSeverity = 'low' | 'medium' | 'high' | 'critical';

export interface TaskSummaryResponse {
  task_id: number;
  document_id: number;
  workflow_id?: string | null;
  status: TaskStatus | string;
  reason: string;
  severity: TaskSeverity | string;
  assigned_to?: string | null;
  reviewer_id?: string | null;
  created_at: string;
  claimed_at?: string | null;
  resolved_at?: string | null;
}

export interface TaskDetailResponse {
  task_id: number;
  document_id: number;
  workflow_id?: string | null;
  status: string;
  reason: string;
  severity: string;
  assigned_to?: string | null;
  reviewer_id?: string | null;
  resolution_note?: string | null;
  created_at: string;
  claimed_at?: string | null;
  resolved_at?: string | null;
  document: Record<string, any>;
  attachments: Array<Record<string, any>>;
  analysis?: Record<string, any> | null;
  routing?: Record<string, any> | null;
  draft?: Record<string, any> | null;
  workflow?: Record<string, any> | null;
  audit_summary: Array<Record<string, any>>;
}

export interface TaskClaimRequest {
  assigned_to: string;
}

export interface TaskApproveRequest {
  reviewer_id: string;
  reviewer_note?: string | null;
}

export interface TaskRejectRequest {
  reviewer_id: string;
  reason: string;
}

export interface TaskRevisionRequest {
  reviewer_id: string;
  note: string;
  requested_changes?: Record<string, any> | null;
}

export interface DraftEditRequest {
  reviewer_id: string;
  subject?: string | null;
  body?: string | null;
  recipient?: string | null;
  recipient_department?: string | null;
  signatory_title?: string | null;
  references?: string[] | null;
  attachments?: string[] | null;
  distribution?: string[] | null;
}
