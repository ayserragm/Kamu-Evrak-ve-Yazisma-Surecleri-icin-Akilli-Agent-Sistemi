import React from 'react';
import { Menu, ShieldCheck, User, LogOut, FileText } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useNavigate } from 'react-router-dom';

interface TopBarProps {
  onToggleSidebar: () => void;
}

export const TopBar: React.FC<TopBarProps> = ({ onToggleSidebar }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <header className="sticky top-0 z-30 flex h-16 w-full items-center justify-between border-b border-slate-200 bg-white/95 px-4 sm:px-6 backdrop-blur-xs">
      {/* Sol: Hamburger + Kurum Başlığı */}
      <div className="flex items-center gap-3">
        <button
          onClick={onToggleSidebar}
          className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-700 lg:hidden"
          aria-label="Menüyü Aç/Kapat"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-kamu-900 text-white shadow-xs">
            <FileText className="h-5 w-5 text-amber-300" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-bold tracking-tight text-kamu-950">
                T.C. KAMU AI AGENT
              </span>
              <span className="rounded bg-kamu-100 px-1.5 py-0.5 text-[10px] font-semibold text-kamu-800 tracking-wide">
                FAZ 5.1
              </span>
            </div>
            <p className="hidden text-[11px] text-slate-500 sm:block">
              3 Ajanlı Kamu Evrak ve Resmî Yazışma Karar Destek Sistemi
            </p>
          </div>
        </div>
      </div>

      {/* Sağ: Durum, Demo Uyarısı, Kullanıcı */}
      <div className="flex items-center gap-3 sm:gap-4">
        {/* Demo/Dev Mode Rozeti */}
        <div className="hidden items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-800 md:flex">
          <ShieldCheck className="h-3.5 w-3.5 text-amber-600" />
          <span>Demo / Geliştirme Modu</span>
        </div>

        {/* Kullanıcı Menüsü */}
        <div className="flex items-center gap-3 border-l border-slate-200 pl-3 sm:pl-4">
          <div className="hidden text-right sm:block">
            <div className="text-xs font-semibold text-slate-800">{user?.name || 'Memur'}</div>
            <div className="text-[11px] text-slate-500">{user?.title || 'Karar İnceleme'}</div>
          </div>

          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-slate-100 text-slate-600 border border-slate-200">
            <User className="h-4 w-4" />
          </div>

          <button
            onClick={handleLogout}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-rose-600 transition-colors"
            title="Güvenli Çıkış"
            aria-label="Çıkış Yap"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </header>
  );
};

export default TopBar;
