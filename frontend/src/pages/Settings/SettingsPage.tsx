import React, { useState, useEffect } from 'react';
import Card from '../../components/ui/Card';
import Button from '../../components/ui/Button';
import aiApi from '../../api/ai';
import { Settings, Server, ShieldCheck, Cpu, RefreshCw, CheckCircle2 } from 'lucide-react';

export const SettingsPage: React.FC = () => {
  const [backendStatus, setBackendStatus] = useState<string>('Bilinmiyor');
  const [isChecking, setIsChecking] = useState(false);

  const checkHealth = async () => {
    setIsChecking(true);
    try {
      const res = await aiApi.healthCheck();
      setBackendStatus(res.status === 'ok' ? 'Çalışıyor (OK)' : res.status);
    } catch {
      setBackendStatus('Bağlantı Kurulamadı');
    } finally {
      setIsChecking(false);
    }
  };

  useEffect(() => {
    checkHealth();
  }, []);

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div>
        <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-slate-900 flex items-center gap-2">
          <Settings className="h-6 w-6 text-kamu-800" />
          <span>Sistem & Mimari Yapılandırması</span>
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
          Kamu AI Agent backend servis durumu, çoklu ajan hattı ve kural motoru ayarları
        </p>
      </div>

      {/* Backend Sağlık Durumu */}
      <Card
        title={
          <div className="flex items-center gap-2">
            <Server className="h-5 w-5 text-kamu-800" />
            <span>Backend API Bağlantısı & Sağlık Durumu</span>
          </div>
        }
        action={
          <Button
            variant="outline"
            size="sm"
            leftIcon={<RefreshCw className={`h-3.5 w-3.5 ${isChecking ? 'animate-spin' : ''}`} />}
            onClick={checkHealth}
            disabled={isChecking}
          >
            Kontrol Et
          </Button>
        }
      >
        <div className="flex items-center justify-between p-4 rounded-lg bg-slate-50 border border-slate-200 text-xs">
          <div>
            <div className="font-semibold text-slate-800">FastAPI Sunucu Durumu</div>
            <div className="text-slate-500 text-[11px] mt-0.5">
              Uç Nokta: <code className="bg-slate-200/80 px-1 py-0.5 rounded">http://localhost:8000/health</code>
            </div>
          </div>
          <div>
            <span
              className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold ${
                backendStatus.includes('OK') || backendStatus.includes('Çalışıyor')
                  ? 'bg-emerald-100 text-emerald-800'
                  : 'bg-rose-100 text-rose-800'
              }`}
            >
              <CheckCircle2 className="h-4 w-4" />
              {backendStatus}
            </span>
          </div>
        </div>
      </Card>

      {/* Çok Ajanlı Sistem ve Kurallar */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
        <Card
          title={
            <div className="flex items-center gap-2">
              <Cpu className="h-5 w-5 text-kamu-800" />
              <span>3 Ajanlı Mimari (Faz 3)</span>
            </div>
          }
        >
          <div className="space-y-3 text-xs">
            <div className="p-2.5 rounded bg-slate-50 border border-slate-100">
              <span className="font-bold text-slate-900 block">Agent 1 — ClassificationAgent</span>
              <span className="text-slate-500 text-[11px]">Evrak türü sınıflandırma, varlık ve eksik bilgi çıkarımı.</span>
            </div>
            <div className="p-2.5 rounded bg-slate-50 border border-slate-100">
              <span className="font-bold text-slate-900 block">Agent 2 — DraftingAgent</span>
              <span className="text-slate-500 text-[11px]">Resmî yazı taslağı oluşturma ve birim yönlendirme.</span>
            </div>
            <div className="p-2.5 rounded bg-slate-50 border border-slate-100">
              <span className="font-bold text-slate-900 block">Agent 3 — OrchestratorAgent</span>
              <span className="text-slate-500 text-[11px]">Kalite kapıları (Quality Gates) ve uçtan uca akış yönetimi.</span>
            </div>
          </div>
        </Card>

        <Card
          title={
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-kamu-800" />
              <span>Deterministik Kural Motoru</span>
            </div>
          }
        >
          <div className="space-y-3 text-xs">
            <div className="p-2.5 rounded bg-slate-50 border border-slate-100">
              <span className="font-bold text-slate-900 block">HierarchyService</span>
              <span className="text-slate-500 text-[11px]">Madde 13.1 uyarınca matematiksel Arz/Rica kararı.</span>
            </div>
            <div className="p-2.5 rounded bg-slate-50 border border-slate-100">
              <span className="font-bold text-slate-900 block">RoutingService</span>
              <span className="text-slate-500 text-[11px]">Kurumsal teşkilat şemasına göre birim eşleştirme.</span>
            </div>
            <div className="p-2.5 rounded bg-slate-50 border border-slate-100">
              <span className="font-bold text-slate-900 block">MaskingService (KVKK)</span>
              <span className="text-slate-500 text-[11px]">TCKN, telefon ve kişisel veri maskeleme.</span>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
};

export default SettingsPage;
