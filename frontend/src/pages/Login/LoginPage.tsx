import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import Input from '../../components/ui/Input';
import Button from '../../components/ui/Button';
import Alert from '../../components/ui/Alert';
import { FileText, Shield, Lock, User, CheckCircle2 } from 'lucide-react';

export const LoginPage: React.FC = () => {
  const [username, setUsername] = useState('uzman_memur');
  const [password, setPassword] = useState('******');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!username.trim()) {
      setError('Kullanıcı adı boş bırakılamaz.');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      await login(username, password);
      navigate('/dashboard');
    } catch {
      setError('Giriş yapılırken bir sorun oluştu.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col justify-center py-12 sm:px-6 lg:px-8 bg-gradient-to-b from-kamu-950 via-slate-900 to-slate-950 text-slate-100 selection:bg-amber-500 selection:text-slate-900">
      <div className="sm:mx-auto sm:w-full sm:max-w-md text-center">
        {/* Kurum Amblemi */}
        <div className="inline-flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-tr from-kamu-900 to-kamu-800 border border-kamu-700 shadow-xl mb-4">
          <FileText className="h-9 w-9 text-amber-300" />
        </div>
        <h2 className="text-2xl font-bold tracking-tight text-white">
          T.C. KAMU AI AGENT SİSTEMİ
        </h2>
        <p className="mt-1.5 text-xs text-slate-400">
          Kamu Evrak ve Resmî Yazışma Süreçleri İçin Akıllı Ajan Yönetim Paneli
        </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md px-4">
        <div className="bg-white py-8 px-6 shadow-2xl rounded-2xl sm:px-10 border border-slate-200/80 text-slate-800">
          {/* Demo / Geliştirme Bilgilendirme Kutusu */}
          <div className="mb-6 rounded-lg bg-amber-50/90 border border-amber-200 p-3.5 text-xs text-amber-900">
            <div className="flex items-center gap-2 font-bold mb-1">
              <Shield className="h-4 w-4 text-amber-600" />
              <span>Geliştirici / Demo Modu (Faz 5.1)</span>
            </div>
            <p className="text-[11px] text-amber-800 leading-relaxed">
              Sistem mevcut backend API'lerine doğrudan bağlıdır. Giriş butonuna tıklayarak yönetim paneline hemen erişebilirsiniz.
            </p>
          </div>

          {error && (
            <Alert type="error" className="mb-4" onClose={() => setError(null)}>
              {error}
            </Alert>
          )}

          <form className="space-y-4" onSubmit={handleSubmit}>
            <Input
              label="Kullanıcı Adı / Sicil No"
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              leftIcon={<User className="h-4 w-4" />}
              placeholder="uzman_memur"
              required
            />

            <Input
              label="Parola"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              leftIcon={<Lock className="h-4 w-4" />}
              placeholder="••••••••"
              required
            />

            <div className="pt-2">
              <Button
                type="submit"
                className="w-full"
                size="lg"
                isLoading={isLoading}
                leftIcon={<CheckCircle2 className="h-4 w-4" />}
              >
                Sisteme Giriş Yap
              </Button>
            </div>
          </form>
        </div>

        <div className="mt-6 text-center text-[11px] text-slate-500">
          5070 Sayılı Elektronik İmza Kanunu ve Resmî Yazışma Yönetmeliği Uyumlu Altyapı
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
