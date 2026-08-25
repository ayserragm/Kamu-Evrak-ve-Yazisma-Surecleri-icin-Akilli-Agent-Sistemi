import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import DocumentInfoCard from '../components/documents/DocumentInfoCard';
import DocumentContentViewer from '../components/documents/DocumentContentViewer';
import { DocumentDetail } from '../types/document';

const mockDetail: DocumentDetail = {
  id: 42,
  correlation_id: 'test-corr-id-999',
  document_number: 'E-74523910-805.01.01-00000042',
  document_type: 'PETITION',
  source: 'upload',
  subject: 'Kültür Merkezi Tahsis Talebi',
  sender: 'Mehmet Demir',
  recipient: 'Kültür ve Sosyal İşler Dairesi',
  sanitized_text: 'İlçemiz sınırları içerisindeki kültür merkezinin tahsisini arz ederim.',
  current_workflow_state: 'COMPLETED',
  status: 'ACTIVE',
  needs_human_review: false,
  classification_confidence: 0.98,
  created_at: '2026-08-25T14:30:00Z',
  attachments: [],
};

describe('DocumentDetail Components', () => {
  it('renders DocumentInfoCard correctly', () => {
    render(<DocumentInfoCard document={mockDetail} />);

    expect(screen.getByText('Evrak Temel Bilgileri')).toBeInTheDocument();
    expect(screen.getByText('E-74523910-805.01.01-00000042')).toBeInTheDocument();
    expect(screen.getByText('Dilekçe / Başvuru')).toBeInTheDocument();
    expect(screen.getByText('Mehmet Demir')).toBeInTheDocument();
    expect(screen.getByText('Kültür ve Sosyal İşler Dairesi')).toBeInTheDocument();
  });

  it('renders DocumentContentViewer with masked badge and sanitized text', () => {
    render(<DocumentContentViewer content={mockDetail.sanitized_text} />);

    expect(screen.getByText('Evrak Metin İçeriği')).toBeInTheDocument();
    expect(screen.getByText(/İlçemiz sınırları içerisindeki kültür merkezinin/)).toBeInTheDocument();
    expect(screen.getByText(/KVKK & PII Korumalı/)).toBeInTheDocument();
  });
});
