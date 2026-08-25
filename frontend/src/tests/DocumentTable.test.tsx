import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import DocumentTable from '../components/documents/DocumentTable';
import { DocumentListItem } from '../types/document';

const mockDocuments: DocumentListItem[] = [
  {
    id: 1,
    correlation_id: 'corr-12345678',
    document_number: 'E-74523910-805.01.01-00000001',
    document_type: 'PETITION',
    source: 'upload',
    subject: 'İmar Planı Tadilat Talebi',
    sender: 'Ahmet Yılmaz',
    recipient: 'İmar ve Şehircilik Dairesi',
    current_workflow_state: 'COMPLETED',
    status: 'ACTIVE',
    needs_human_review: false,
    classification_confidence: 0.95,
    created_at: '2026-08-25T10:00:00Z',
    attachment_count: 1,
  },
  {
    id: 2,
    correlation_id: 'corr-87654321',
    document_number: 'E-74523910-805.01.01-00000002',
    document_type: 'OFFICIAL_LETTER',
    source: 'upload',
    subject: 'Protokol ve İhale Bilgilendirmesi',
    sender: 'Mali Hizmetler',
    recipient: 'Valilik Makamı',
    current_workflow_state: 'NEEDS_HUMAN_REVIEW',
    status: 'ACTIVE',
    needs_human_review: true,
    classification_confidence: 0.72,
    created_at: '2026-08-25T11:00:00Z',
    attachment_count: 2,
  },
];

describe('DocumentTable Component', () => {
  it('renders table headers and documents properly', () => {
    render(
      <BrowserRouter>
        <DocumentTable
          documents={mockDocuments}
          isLoading={false}
          error={null}
          onRetry={vi.fn()}
        />
      </BrowserRouter>
    );

    expect(screen.getByText('Evrak No / Takip ID')).toBeInTheDocument();
    expect(screen.getByText('Konu / Başlık')).toBeInTheDocument();
    expect(screen.getByText('İmar Planı Tadilat Talebi')).toBeInTheDocument();
    expect(screen.getByText('Protokol ve İhale Bilgilendirmesi')).toBeInTheDocument();
    expect(screen.getByText('Dilekçe / Başvuru')).toBeInTheDocument();
    expect(screen.getByText('Resmî Yazı')).toBeInTheDocument();
    expect(screen.getByText('Tamamlandı')).toBeInTheDocument();
    expect(screen.getByText('İnceleme Bekliyor')).toBeInTheDocument();
  });

  it('renders empty state when no documents are provided', () => {
    render(
      <BrowserRouter>
        <DocumentTable
          documents={[]}
          isLoading={false}
          error={null}
          onRetry={vi.fn()}
        />
      </BrowserRouter>
    );

    expect(screen.getByText('Kayıtlı evrak bulunmuyor.')).toBeInTheDocument();
  });
});
