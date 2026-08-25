import React, { useState } from 'react';
import Card from '../../components/ui/Card';
import Button from '../../components/ui/Button';
import Input from '../../components/ui/Input';
import Alert from '../../components/ui/Alert';
import aiApi from '../../api/ai';
import { AIResponse } from '../../types/ai';
import { BookOpen, Send, Sparkles, ShieldCheck, Bot, User } from 'lucide-react';

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  responseObj?: AIResponse;
}

export const RAGChatPage: React.FC = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: 'assistant',
      content:
        'Merhaba! Resmî Yazışmalarda Uygulanacak Usul ve Esaslar Hakkında Yönetmelik ve Kılavuz hakkında sorularınızı sorabilirsiniz. Yanıtlarım doğrulanmış resmî mevzuat kaynaklarına dayandırılmaktadır.',
    },
  ]);
  const [inputPrompt, setInputPrompt] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputPrompt.trim() || isLoading) return;

    const userMessage = inputPrompt.trim();
    setInputPrompt('');
    setError(null);

    setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
    setIsLoading(true);

    try {
      const res = await aiApi.chat({ prompt: userMessage });
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.response,
          responseObj: res,
        },
      ]);
    } catch (err: any) {
      setError(err.message || 'Mevzuat asistanı ile iletişim kurulurken bir hata oluştu.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Başlık */}
      <div>
        <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-slate-900 flex items-center gap-2">
          <BookOpen className="h-6 w-6 text-kamu-800" />
          <span>Resmî Kılavuz ve Mevzuat RAG Asistanı</span>
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
          Resmî Yazışmalar Kılavuzu bilgi tabanından semantik arama ve doğrulanmış kaynaklı mevzuat danışmanı
        </p>
      </div>

      {error && (
        <Alert type="error" onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* Sohbet Alanı */}
      <Card bodyClassName="p-4 sm:p-6 space-y-4 min-h-[450px] max-h-[600px] overflow-y-auto bg-slate-50/50">
        {messages.map((msg, index) => (
          <div
            key={index}
            className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            {msg.role === 'assistant' && (
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-kamu-800 text-white shrink-0 shadow-2xs">
                <Bot className="h-4 w-4 text-amber-300" />
              </div>
            )}

            <div
              className={`max-w-2xl rounded-2xl p-4 text-xs sm:text-sm leading-relaxed shadow-2xs ${
                msg.role === 'user'
                  ? 'bg-kamu-800 text-white rounded-br-none'
                  : 'bg-white border border-slate-200 text-slate-800 rounded-bl-none'
              }`}
            >
              <div className="whitespace-pre-wrap">{msg.content}</div>

              {/* RAG Kaynak Referansları */}
              {msg.responseObj?.sources && msg.responseObj.sources.length > 0 && (
                <div className="mt-3 pt-2.5 border-t border-slate-100 text-xs">
                  <div className="flex items-center gap-1 font-semibold text-slate-700 mb-1.5">
                    <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
                    <span>Doğrulanmış Kılavuz Kaynakları:</span>
                  </div>
                  <div className="space-y-1">
                    {msg.responseObj.sources.map((src, i) => (
                      <div
                        key={i}
                        className="rounded bg-slate-50 border border-slate-200/80 p-2 text-[11px] text-slate-600"
                      >
                        <span className="font-semibold text-slate-800">
                          {src.section_title || src.source}
                        </span>
                        {src.page_start && (
                          <span className="ml-2 text-slate-400">
                            (Sayfa: {src.page_start}
                            {src.page_end ? `-${src.page_end}` : ''})
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {msg.role === 'user' && (
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-200 text-slate-700 shrink-0">
                <User className="h-4 w-4" />
              </div>
            )}
          </div>
        ))}

        {isLoading && (
          <div className="flex gap-3 justify-start">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-kamu-800 text-white shrink-0">
              <Bot className="h-4 w-4 text-amber-300" />
            </div>
            <div className="bg-white border border-slate-200 rounded-2xl rounded-bl-none p-4 text-xs text-slate-500 animate-pulse flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-amber-500 animate-spin" />
              <span>Resmî Kılavuz taranıyor ve yanıt üretiliyor...</span>
            </div>
          </div>
        )}
      </Card>

      {/* Mesaj Gönderme Formu */}
      <form onSubmit={handleSend} className="flex gap-2">
        <div className="flex-1">
          <Input
            value={inputPrompt}
            onChange={(e) => setInputPrompt(e.target.value)}
            placeholder="Mevzuat sorusu sorun (örn: 'Arz ve rica ifadeleri hangi durumlarda birlikte kullanılır?')"
            disabled={isLoading}
          />
        </div>
        <Button
          type="submit"
          isLoading={isLoading}
          disabled={!inputPrompt.trim() || isLoading}
          leftIcon={<Send className="h-4 w-4" />}
          className="bg-kamu-800 hover:bg-kamu-900 shrink-0"
        >
          Gönder
        </Button>
      </form>
    </div>
  );
};

export default RAGChatPage;
