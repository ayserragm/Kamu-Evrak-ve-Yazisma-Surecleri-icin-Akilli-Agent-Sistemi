# FAZ 3 — 3 Ajanlı Kamu Evrak ve Resmî Yazışma Sistemi Mimari ve Audit Raporu

## 1. Genel Bakış ve Mimari Tasarım

Faz 3 kapsamında, Faz 2.5'te stabilize edilen deterministik RAG/Kılavuz ve Hiyerarşi katmanının üzerine **3 Ajanlı Kamu Evrak ve Resmî Yazışma Sistemi** kurulmuş ve tam güvenlik/invariant auditi tamamlanmıştır.

Sistem, TEKNOFEST Yapay Zeka Dil Ajanları Yarışması kamu regülasyonlarına ve Resmî Yazışmalarda Uygulanacak Usul ve Esaslar Hakkında Yönetmelik hükümlerine %100 uyumlu olarak **Deterministic-First** ve **Quality-Gated** prensipleriyle geliştirilmiştir.

```mermaid
flowchart TD
    In[Gelen Evrak Metni / ProcessRequest] --> A3[Agent 3: Orchestrator / Supervisor]
    A3 -->|State: RECEIVED -> ANALYZING| A1[Agent 1: Classification & Content Analysis]
    A1 -->|Varlıklar, Tür, Eksik Bilgiler, RAG Kuralları| QG1{Quality Gate 1}
    
    QG1 -->|Bilinmeyen / Çeldirici / Injection| ABSTAIN[WorkflowState: ABSTAINED]
    QG1 -->|Kritik Eksik Bilgi| HITL1[needs_human_review = True]
    QG1 -->|Geçerli Analiz| A2[Agent 2: Drafting & Routing Agent]
    
    A2 -->|Birim Önerisi| RS[RoutingService - 11 Birim]
    A2 -->|Deterministik Metin Sonu| HS[HierarchyService - Madde 13.1]
    A2 -->|Kılavuz Doğrulaması| RV[RAGRuleValidator]
    
    A2 -->|DraftResult| QG2{Quality Gate 2}
    QG2 -->|Kural İhlali / Şüpheli Birim| HITL2[needs_human_review = True]
    QG2 -->|Doğrulanmış Taslak| OUT[WorkflowState: COMPLETED / ProcessResponse]
```

---

## 2. Ajan Rolleri ve Sorumluluk Dağılımı

### 🔹 Agent 1: Evrak Sınıflandırma ve İçerik Analizi (`ClassificationAgent`)
- **Evrak Türü Taksonomisi (12 Kategori):** `PETITION`, `OFFICIAL_LETTER`, `INFORMATION_REQUEST`, `COMPLAINT`, `REFERRAL`, `REPORT`, `INVITATION`, `NOTIFICATION`, `RESPONSE`, `REQUEST`, `OTHER`, `UNKNOWN`.
- **Deterministik Varlık Çıkarımı (`ExtractedEntity`):** Tarih, Belge Kayıt Sayısı, Mevzuat/Kanun Referansları, Kamu Kurumları, TCKN / Kişi isimleri.
- **Eksik Bilgi Tespiti (`MissingInformation`):** Eksik alanlar, `severity` (`high`, `medium`, `low`) ve `required_for_drafting` bayraklarıyla tespit edilir.
- **Mevzuat & RAG Eşleştirmesi (`RuleReference`, `SourceReference`):** İlgili kılavuz maddeleri (Madde 11, Madde 13.1 vb.) ve FTS5 RAG chunk'ları analiz nesnesine bağlanır.
- **Sanitizasyon & Güvenlik:** HTML, SVG, Iframe, Javascript protokolleri ve prompt injection kalıpları izole edilir.

### 🔹 Agent 2: Resmî Yazı Taslaklama ve Birim Yönlendirme (`DraftingAgent`)
- **Birim Yönlendirme Motoru (`RoutingService`):** 11 kamu birimi (İmar, Fen İşleri, Hukuk, Mali Hizmetler, Zabıta, İK, Basın/CİMER, Çevre, Sosyal Yardım, Sağlık, Yazı İşleri) anahtar kelime, varlık ve eylemlere göre yönlendirilir.
- **Deterministik Metin Sonu Kuralı (`HierarchyService`):** Madde 13.1 uyarınca ast/üst/özel hukuk hiyerarşisi işletilerek `"Arz ederim."`, `"Rica ederim."` veya `"Arz ve rica ederim."` ifadesi %100 kesinlikle belirlenir.
- **Resmî Yazı Bileşenleri:** Muhatap, Konu (`... Hk.`), İlgi (`references`), Gövde (`body`), İmza Yetkisi (`signatory_title`), Ekler (`attachments`), Dağıtım (`distribution`).
- **Doğrulama ve Kural Denetimi:** `RuleValidator` üzerinden Kılavuz kurallarına uyum denetlenir.

### 🔹 Agent 3: Orkestrasyon ve Kalite Kapısı Süpervizörü (`OrchestratorAgent`)
- **12 Aşamalı State Machine (`WorkflowState`):** `RECEIVED` ➔ `ANALYZING` ➔ `ANALYZED` ➔ `VALIDATING_ANALYSIS` ➔ `ROUTING` ➔ `DRAFTING` ➔ `VALIDATING_DRAFT` ➔ `COMPLETED` / `NEEDS_HUMAN_REVIEW` / `ABSTAINED` / `FAILED`.
- **Kalite Kapıları (Quality Gates):**
  - **Quality Gate 1:** Analiz geçerliliği, UNKNOWN/kılavuz dışı çekilme (`ABSTAINED`), yüksek şiddetli eksik bilgi kontrolü.
  - **Quality Gate 2:** 11 kamu birimi doğrulaması, Madde 13.1 kapanış denetimi, zorunlu alanların (konu, muhatap, gövde) doluluk kontrolü.
- **İzlenebilirlik (Observability):** Her ajan için yürütüm süresi (`duration_ms`), durum ve uyarıları içeren `execution_traces` toplanır.

---

## 3. API Uç Noktaları (FastAPI)

| Metot | Uç Nokta | Açıklama |
| :--- | :--- | :--- |
| `POST` | `/api/v1/agents/analyze` | Agent 1: Evrak analizi, varlık ve eksik bilgi çıkarma |
| `POST` | `/api/v1/agents/draft` | Agent 2: Resmî yazı taslağı ve birim yönlendirmesi üretme |
| `POST` | `/api/v1/agents/process` | Agent 3: Uçtan uca çok ajanlı iş akışı ve kalite kapısı |

---

## 4. Test ve Benchmark Sonuçları

Sistem genelinde toplam **300 test** sıfır regresyon ve %100 başarıyla tamamlanmıştır:

- `tests/test_phase1_ai.py`: 15/15 PASSED (Faz 1 AI Core)
- `tests/test_phase2_rag.py`: 13/13 PASSED (Faz 2 FTS5 Retrieval)
- `tests/test_phase2_5_validation.py`: 36/36 PASSED (Faz 2.5 Hiyerarşi & Kural Doğrulama)
- `tests/test_phase2_6_faithfulness.py`: 8/8 PASSED (Faz 2.6 Grounding & Halüsinasyon Önleme)
- `tests/test_agent1_classification.py`: 45/45 PASSED (Agent 1 Sınıflandırma & Varlık Çıkarımı)
- `tests/test_agent2_drafting.py`: 45/45 PASSED (Agent 2 Taslaklama & 11 Birim)
- `tests/test_agent3_orchestrator.py`: 8/8 PASSED (Agent 3 State Machine & Supervisor)
- `tests/test_phase3_e2e.py`: 12/12 PASSED (12 E2E REST API Senaryosu)
- `tests/test_phase3_agent_benchmark.py`: 60/60 PASSED (60 Çok Kategorili Evrak Senaryosu)
- `tests/test_phase3_security_hardening.py`: 22/22 PASSED (Prompt Injection, XSS & Hardening)
- `tests/test_phase3_invariant_audit.py`: 36/36 PASSED (12 Invariant & Red Team Saldırıları)

**Genel Başarı Oranı:** %100 (300 / 300 PASS)
