import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import Badge from '../components/ui/Badge';

describe('Badge Component', () => {
  it('renders correctly with default children', () => {
    render(<Badge>Test Etiketi</Badge>);
    expect(screen.getByText('Test Etiketi')).toBeInTheDocument();
  });

  it('computes correct label and styling from status COMPLETED', () => {
    render(<Badge status="COMPLETED" />);
    expect(screen.getByText('Tamamlandı')).toBeInTheDocument();
  });

  it('computes correct label and styling from status NEEDS_HUMAN_REVIEW', () => {
    render(<Badge status="NEEDS_HUMAN_REVIEW" />);
    expect(screen.getByText('İnceleme Bekliyor')).toBeInTheDocument();
  });

  it('computes correct label and styling from status FAILED', () => {
    render(<Badge status="FAILED" />);
    expect(screen.getByText('Başarısız')).toBeInTheDocument();
  });

  it('computes correct label and styling from status ABSTAINED', () => {
    render(<Badge status="ABSTAINED" />);
    expect(screen.getByText('Çekilme (Mevzuat Dışı)')).toBeInTheDocument();
  });
});
