import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Files,
  ClipboardCheck,
  BookOpen,
  Settings,
  X,
  Bot
} from 'lucide-react';

interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ isOpen, onClose }) => {
  const navItems = [
    {
      name: 'Dashboard',
      path: '/dashboard',
      icon: <LayoutDashboard className="h-4 w-4 shrink-0" />,
    },
    {
      name: 'Gelen Evraklar',
      path: '/documents',
      icon: <Files className="h-4 w-4 shrink-0" />,
    },
    {
      name: 'İnceleme Bekleyenler (HITL)',
      path: '/reviews',
      icon: <ClipboardCheck className="h-4 w-4 shrink-0" />,
    },
    {
      name: 'Mevzuat & RAG Asistanı',
      path: '/rag-chat',
      icon: <BookOpen className="h-4 w-4 shrink-0" />,
    },
    {
      name: 'Sistem & Ayarlar',
      path: '/settings',
      icon: <Settings className="h-4 w-4 shrink-0" />,
    },
  ];

  return (
    <>
      {/* Mobil Karartma Perdesi */}
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-900/50 backdrop-blur-2xs lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      {/* Sidebar Konteyneri */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-200 bg-kamu-950 text-slate-300 transition-transform duration-200 ease-in-out lg:static lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Mobil Kapat Butonu & Başlık */}
        <div className="flex h-16 items-center justify-between px-5 border-b border-kamu-900 lg:hidden">
          <div className="flex items-center gap-2 text-white font-bold text-sm">
            <Bot className="h-5 w-5 text-amber-300" />
            <span>KAMU AI AGENT</span>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-md text-slate-400 hover:text-white hover:bg-kamu-900"
            aria-label="Kapat"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Kurumsal Modül Başlığı */}
        <div className="px-5 py-4">
          <div className="text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
            Yönetim Modülleri
          </div>
        </div>

        {/* Navigasyon Linkleri */}
        <nav className="flex-1 space-y-1 px-3 py-1">
          {navItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={() => {
                if (window.innerWidth < 1024) onClose();
              }}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3.5 py-2.5 text-xs sm:text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-kamu-800 text-white shadow-xs font-semibold'
                    : 'text-slate-300 hover:bg-kamu-900 hover:text-white'
                }`
              }
            >
              {item.icon}
              <span className="truncate">{item.name}</span>
            </NavLink>
          ))}
        </nav>

        {/* Alt Ajan Durum Bilgisi */}
        <div className="p-4 border-t border-kamu-900/80 bg-kamu-900/40">
          <div className="flex items-center gap-2 mb-2">
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-ping" />
            <span className="text-[11px] font-semibold text-slate-200">3 Ajanlı Pipeline Aktif</span>
          </div>
          <p className="text-[10px] text-slate-400 leading-tight">
            ClassificationAgent • DraftingAgent • OrchestratorAgent
          </p>
        </div>
      </aside>
    </>
  );
};

export default Sidebar;
