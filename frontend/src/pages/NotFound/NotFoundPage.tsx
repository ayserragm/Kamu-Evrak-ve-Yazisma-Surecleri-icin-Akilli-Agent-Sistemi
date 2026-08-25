import React from 'react';
import { useNavigate } from 'react-router-dom';
import Button from '../../components/ui/Button';
import { FileQuestion, Home } from 'lucide-react';

export const NotFoundPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-[70vh] flex flex-col items-center justify-center text-center p-4">
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-kamu-100 text-kamu-900 mb-4 shadow-xs">
        <FileQuestion className="h-8 w-8 text-kamu-800" />
      </div>
      <h1 className="text-3xl font-bold tracking-tight text-slate-900">404 — Sayfa Bulunamadı</h1>
      <p className="mt-2 text-sm text-slate-500 max-w-md">
        Aradığınız resmî evrak yönetim sayfası veya kaynak sistemde bulunamadı ya da taşınmış olabilir.
      </p>
      <div className="mt-6">
        <Button
          size="md"
          leftIcon={<Home className="h-4 w-4" />}
          onClick={() => navigate('/dashboard')}
        >
          Ana Panele Dön
        </Button>
      </div>
    </div>
  );
};

export default NotFoundPage;
