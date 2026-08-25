"""Initial Phase 4 Persistence Schema

Revision ID: 001_phase4_init
Revises: 
Create Date: 2026-08-22 22:15:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '001_phase4_init'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. documents (Legacy Faz 1)
    op.create_table(
        'documents',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('document_type', sa.String(length=100), nullable=True),
        sa.Column('target_unit', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    # 2. document_records (Faz 4 Ana Evrak Tablosu)
    op.create_table(
        'document_records',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('correlation_id', sa.String(length=64), nullable=False),
        sa.Column('document_number', sa.String(length=100), nullable=True),
        sa.Column('document_type', sa.String(length=50), nullable=False),
        sa.Column('source', sa.String(length=50), nullable=False),
        sa.Column('raw_text', sa.Text(), nullable=False),
        sa.Column('sanitized_text', sa.Text(), nullable=False),
        sa.Column('subject', sa.String(length=255), nullable=True),
        sa.Column('sender', sa.String(length=255), nullable=True),
        sa.Column('recipient', sa.String(length=255), nullable=True),
        sa.Column('current_workflow_state', sa.String(length=50), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('needs_human_review', sa.Boolean(), nullable=False),
        sa.Column('classification_confidence', sa.Float(), nullable=False),
        sa.Column('urgency', sa.String(length=20), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('retention_metadata', sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_document_records_correlation_id'), 'document_records', ['correlation_id'], unique=False)
    op.create_index(op.f('ix_document_records_created_at'), 'document_records', ['created_at'], unique=False)
    op.create_index(op.f('ix_document_records_current_workflow_state'), 'document_records', ['current_workflow_state'], unique=False)
    op.create_index(op.f('ix_document_records_document_number'), 'document_records', ['document_number'], unique=False)
    op.create_index(op.f('ix_document_records_document_type'), 'document_records', ['document_type'], unique=False)
    op.create_index(op.f('ix_document_records_needs_human_review'), 'document_records', ['needs_human_review'], unique=False)
    op.create_index(op.f('ix_document_records_status'), 'document_records', ['status'], unique=False)

    # 3. workflow_instances
    op.create_table(
        'workflow_instances',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('document_id', sa.Integer(), nullable=False),
        sa.Column('workflow_id', sa.String(length=64), nullable=False),
        sa.Column('current_state', sa.String(length=50), nullable=False),
        sa.Column('previous_state', sa.String(length=50), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('failure_reason', sa.Text(), nullable=True),
        sa.Column('review_required', sa.Boolean(), nullable=False),
        sa.Column('step_history', sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(['document_id'], ['document_records.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_workflow_instances_current_state'), 'workflow_instances', ['current_state'], unique=False)
    op.create_index(op.f('ix_workflow_instances_document_id'), 'workflow_instances', ['document_id'], unique=False)
    op.create_index(op.f('ix_workflow_instances_workflow_id'), 'workflow_instances', ['workflow_id'], unique=True)

    # 4. analysis_records
    op.create_table(
        'analysis_records',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('document_id', sa.Integer(), nullable=False),
        sa.Column('document_type', sa.String(length=50), nullable=False),
        sa.Column('document_type_confidence', sa.Float(), nullable=False),
        sa.Column('confidence_tier', sa.String(length=20), nullable=False),
        sa.Column('subject', sa.String(length=255), nullable=True),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('sender', sa.String(length=255), nullable=True),
        sa.Column('sender_tier', sa.String(length=50), nullable=True),
        sa.Column('recipient', sa.String(length=255), nullable=True),
        sa.Column('recipient_tier', sa.String(length=50), nullable=True),
        sa.Column('extracted_entities', sa.JSON(), nullable=True),
        sa.Column('missing_information', sa.JSON(), nullable=True),
        sa.Column('detected_actions', sa.JSON(), nullable=True),
        sa.Column('applicable_rules', sa.JSON(), nullable=True),
        sa.Column('sources', sa.JSON(), nullable=True),
        sa.Column('recommended_department', sa.String(length=100), nullable=True),
        sa.Column('urgency', sa.String(length=20), nullable=False),
        sa.Column('is_grounded', sa.Boolean(), nullable=False),
        sa.Column('warnings', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['document_records.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_analysis_records_document_id'), 'analysis_records', ['document_id'], unique=False)

    # 5. draft_records
    op.create_table(
        'draft_records',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('document_id', sa.Integer(), nullable=False),
        sa.Column('draft_type', sa.String(length=50), nullable=False),
        sa.Column('sender', sa.String(length=255), nullable=False),
        sa.Column('recipient', sa.String(length=255), nullable=False),
        sa.Column('recipient_department', sa.String(length=100), nullable=True),
        sa.Column('subject', sa.String(length=255), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('closing_phrase', sa.String(length=50), nullable=False),
        sa.Column('signatory_title', sa.String(length=100), nullable=True),
        sa.Column('references', sa.JSON(), nullable=True),
        sa.Column('attachments', sa.JSON(), nullable=True),
        sa.Column('distribution', sa.JSON(), nullable=True),
        sa.Column('routing_recommendation', sa.JSON(), nullable=True),
        sa.Column('applied_rules', sa.JSON(), nullable=True),
        sa.Column('validation_errors', sa.JSON(), nullable=True),
        sa.Column('validation_warnings', sa.JSON(), nullable=True),
        sa.Column('is_valid', sa.Boolean(), nullable=False),
        sa.Column('is_grounded', sa.Boolean(), nullable=False),
        sa.Column('confidence', sa.String(length=20), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['document_records.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_draft_records_document_id'), 'draft_records', ['document_id'], unique=False)
    op.create_index(op.f('ix_draft_records_status'), 'draft_records', ['status'], unique=False)

    # 6. agent_execution_records
    op.create_table(
        'agent_execution_records',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('document_id', sa.Integer(), nullable=True),
        sa.Column('correlation_id', sa.String(length=64), nullable=False),
        sa.Column('agent_name', sa.String(length=100), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('duration_ms', sa.Integer(), nullable=False),
        sa.Column('confidence', sa.String(length=20), nullable=False),
        sa.Column('warnings', sa.JSON(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['document_records.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_agent_execution_records_correlation_id'), 'agent_execution_records', ['correlation_id'], unique=False)
    op.create_index(op.f('ix_agent_execution_records_document_id'), 'agent_execution_records', ['document_id'], unique=False)
    op.create_index(op.f('ix_agent_execution_records_timestamp'), 'agent_execution_records', ['timestamp'], unique=False)

    # 7. audit_logs
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('document_id', sa.Integer(), nullable=True),
        sa.Column('correlation_id', sa.String(length=64), nullable=True),
        sa.Column('event_type', sa.String(length=100), nullable=False),
        sa.Column('actor', sa.String(length=100), nullable=False),
        sa.Column('details', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['document_records.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_audit_logs_correlation_id'), 'audit_logs', ['correlation_id'], unique=False)
    op.create_index(op.f('ix_audit_logs_created_at'), 'audit_logs', ['created_at'], unique=False)
    op.create_index(op.f('ix_audit_logs_document_id'), 'audit_logs', ['document_id'], unique=False)
    op.create_index(op.f('ix_audit_logs_event_type'), 'audit_logs', ['event_type'], unique=False)

    # 8. human_review_tasks
    op.create_table(
        'human_review_tasks',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('document_id', sa.Integer(), nullable=False),
        sa.Column('workflow_instance_id', sa.Integer(), nullable=True),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('severity', sa.String(length=20), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('assigned_to', sa.String(length=100), nullable=True),
        sa.Column('claimed_at', sa.DateTime(), nullable=True),
        sa.Column('resolved_at', sa.DateTime(), nullable=True),
        sa.Column('resolution_note', sa.Text(), nullable=True),
        sa.Column('reviewer_id', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['document_records.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['workflow_instance_id'], ['workflow_instances.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_human_review_tasks_created_at'), 'human_review_tasks', ['created_at'], unique=False)
    op.create_index(op.f('ix_human_review_tasks_document_id'), 'human_review_tasks', ['document_id'], unique=False)
    op.create_index(op.f('ix_human_review_tasks_severity'), 'human_review_tasks', ['severity'], unique=False)
    op.create_index(op.f('ix_human_review_tasks_status'), 'human_review_tasks', ['status'], unique=False)
    op.create_index(op.f('ix_human_review_tasks_workflow_instance_id'), 'human_review_tasks', ['workflow_instance_id'], unique=False)

    # 9. attachment_records
    op.create_table(
        'attachment_records',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('document_id', sa.Integer(), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('content_type', sa.String(length=100), nullable=False),
        sa.Column('file_size_bytes', sa.Integer(), nullable=False),
        sa.Column('checksum_sha256', sa.String(length=64), nullable=False),
        sa.Column('storage_path', sa.String(length=500), nullable=False),
        sa.Column('page_count', sa.Integer(), nullable=True),
        sa.Column('extracted_text', sa.Text(), nullable=True),
        sa.Column('ocr_status', sa.String(length=50), nullable=False),
        sa.Column('classification_metadata', sa.JSON(), nullable=True),
        sa.Column('uploaded_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['document_records.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_attachment_records_document_id'), 'attachment_records', ['document_id'], unique=False)
    op.create_index(op.f('ix_attachment_records_uploaded_at'), 'attachment_records', ['uploaded_at'], unique=False)


def downgrade() -> None:
    op.drop_table('attachment_records')
    op.drop_table('human_review_tasks')
    op.drop_table('audit_logs')
    op.drop_table('agent_execution_records')
    op.drop_table('draft_records')
    op.drop_table('analysis_records')
    op.drop_table('workflow_instances')
    op.drop_table('document_records')
    op.drop_table('documents')
