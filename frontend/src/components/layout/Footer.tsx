import React from 'react';

export const Footer: React.FC = () => {
  return (
    <footer className="border-t border-slate-200 bg-white py-3 px-6 text-center text-xs text-slate-500">
      <div className="flex flex-col sm:flex-row items-center justify-between gap-2 max-w-7xl mx-auto">
        <div>
          <span className="font-semibold text-slate-700">Kamu AI Agent</span> — T.C. Resmî Yazışma Süreçleri İçin Akıllı Ajan ve Karar Destek Sistemi
        </div>
        <div className="flex items-center gap-4 text-[11px] text-slate-400">
          <span>Faz 1 – 4.3 Backend Aktif</span>
          <span>•</span>
          <span>Faz 5.1 Frontend</span>
          <span>•</span>
          <span>Güvenli & KVKK Uyumlu</span>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
