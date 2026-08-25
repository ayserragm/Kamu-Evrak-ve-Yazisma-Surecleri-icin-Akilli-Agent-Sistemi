import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import AppRoutes from '../routes';
import { AuthProvider } from '../context/AuthContext';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: false },
  },
});

describe('Application Routing', () => {
  it('renders login page on /login route', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <MemoryRouter initialEntries={['/login']}>
            <AppRoutes />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    expect(screen.getByText('T.C. KAMU AI AGENT SİSTEMİ')).toBeInTheDocument();
    expect(screen.getByText('Sisteme Giriş Yap')).toBeInTheDocument();
  });

  it('renders settings page on /settings route', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <MemoryRouter initialEntries={['/settings']}>
            <AppRoutes />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    expect(screen.getByText('Sistem & Mimari Yapılandırması')).toBeInTheDocument();
    expect(screen.getByText('FastAPI Sunucu Durumu')).toBeInTheDocument();
  });

  it('renders 404 page on unknown routes', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <MemoryRouter initialEntries={['/bilinmeyen-sayfa-999']}>
            <AppRoutes />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    expect(screen.getByText('404 — Sayfa Bulunamadı')).toBeInTheDocument();
  });
});
