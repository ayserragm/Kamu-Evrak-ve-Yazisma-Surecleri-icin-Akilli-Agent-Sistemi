import { DocumentAnalysis, RuleReference, SourceReference } from './document';

export type WorkflowState =
  | 'RECEIVED'
  | 'ANALYZING'
  | 'ANALYZED'
  | 'VALIDATING_ANALYSIS'
  | 'ROUTING'
  | 'DRAFTING'
  | 'VALIDATING_DRAFT'
  | 'COMPLETED'
  | 'NEEDS_CLARIFICATION'
  | 'NEEDS_HUMAN_REVIEW'
  | 'ABSTAINED'
  | 'FAILED';

export interface RoutingRecommendation {
  department: string;
  reason: string;
  confidence: number;
  supporting_entities: string[];
  requires_human_confirmation: boolean;
}

export interface DraftResult {
  draft_type: string;
  sender?: string | null;
  recipient?: string | null;
  recipient_department?: string | null;
  subject?: string | null;
  body: string;
  closing_phrase?: string | null;
  signatory_title?: string | null;
  attachments: string[];
  references: string[];
  distribution: string[];
  routing_recommendation?: RoutingRecommendation | null;
  applied_rules: RuleReference[];
  validation_errors: string[];
  validation_warnings: string[];
  is_valid: boolean;
  is_grounded: boolean;
  confidence: 'high' | 'medium' | 'general' | 'unsupported';
  sources: SourceReference[];
}

export interface AgentExecutionTrace {
  agent_name: string;
  status: string;
  duration_ms: number;
  confidence: string;
  warnings: string[];
}

export interface ProcessResponse {
  workflow_id: string;
  status: WorkflowState;
  analysis?: DocumentAnalysis | null;
  routing?: RoutingRecommendation | null;
  draft?: DraftResult | null;
  validation_passed: boolean;
  is_grounded: boolean;
  confidence: 'high' | 'medium' | 'general' | 'unsupported';
  needs_human_review: boolean;
  review_reasons: string[];
  sources: SourceReference[];
  execution_traces: AgentExecutionTrace[];
  duration_total_ms: number;
}

export interface WorkflowInstanceItem {
  workflow_id: string;
  current_state: string;
  previous_state?: string | null;
  started_at: string;
  completed_at?: string | null;
  failure_reason?: string | null;
  step_history?: Array<{
    step: string;
    from_state: string;
    to_state: string;
    timestamp: string;
    agent?: string;
  }>;
}

export interface AuditLogItem {
  id: number;
  event_type: string;
  actor: string;
  details: Record<string, any>;
  created_at: string;
}
