import logging
import re
import uuid
from typing import Optional, Tuple
from sqlalchemy.orm import Session

from backend.agents.orchestrator import OrchestratorAgent
from backend.models import AttachmentRecord, DocumentRecord
from backend.schemas.draft import ProcessRequest, ProcessResponse, WorkflowState
from backend.schemas.extraction import ExtractionResult
from backend.services.document_extraction_service import DocumentExtractionService
from backend.services.persistence_service import PersistenceService
from backend.services.storage_service import StorageService

logger = logging.getLogger(__name__)


class DocumentIngestionService:
    """
    FAZ 4.2: Çok Modlu Evrak Alım, Doğrulama ve Süreç Yöneticisi (Ingestion Engine).
    Yüklenen dosyayı doğrular, depolar, metnini çıkarır, sanitizasyon uygular ve
    Agent 1 → Agent 2 → Agent 3 pipeline'ına besler.
    """

    def __init__(
        self,
        storage_service: Optional[StorageService] = None,
        extraction_service: Optional[DocumentExtractionService] = None,
        orchestrator: Optional[OrchestratorAgent] = None
    ):
        self.storage_service = storage_service or StorageService()
        self.extraction_service = extraction_service or DocumentExtractionService()
        self.orchestrator = orchestrator or OrchestratorAgent()

    def sanitize_untrusted_text(self, text: str) -> str:
        """Dosyadan çıkarılan güvenilmeyen metindeki HTML, Script ve protokol etiketlerini temizler."""
        if not text:
            return ""
        cleaned = re.sub(r"(?i)<script.*?>.*?</script>", "", text, flags=re.DOTALL)
        cleaned = re.sub(r"(?i)<iframe.*?>.*?</iframe>", "", cleaned, flags=re.DOTALL)
        cleaned = re.sub(r"(?i)<style.*?>.*?</style>", "", cleaned, flags=re.DOTALL)
        cleaned = re.sub(r"(?i)<svg.*?>.*?</svg>", "", cleaned, flags=re.DOTALL)
        cleaned = re.sub(r"<[^>]*>", "", cleaned)
        cleaned = re.sub(r"(?i)\b(javascript|vbscript|data):", "", cleaned)
        cleaned = re.sub(r"(?i)\b(onerror|onload|onclick|onmouseover)\s*=", "", cleaned)
        return cleaned.strip()

    def ingest_file(
        self,
        db: Session,
        file_bytes: bytes,
        filename: str,
        source: str = "upload"
    ) -> Tuple[DocumentRecord, AttachmentRecord, ExtractionResult]:
        """
        Dosyayı güvenli biçimde sisteme alır, depolar, metnini çıkarır ve DocumentRecord + AttachmentRecord üretir.
        """
        persistence = PersistenceService(db)
        doc_uuid = f"doc_{uuid.uuid4().hex[:12]}"

        # 1. Dosyayı doğrula ve izole dizinde sakla
        storage_path, storage_key, file_size, checksum, mime_type = self.storage_service.save_file(
            file_bytes=file_bytes,
            original_filename=filename,
            document_uuid=doc_uuid
        )

        # 2. Metin çıkarımı işlet (PDF / TXT / OCR)
        extraction = self.extraction_service.extract(
            file_bytes=file_bytes,
            filename=filename,
            mime_type=mime_type
        )

        # 3. Metin sanitizasyonu
        sanitized_text = self.sanitize_untrusted_text(extraction.text)

        # 4. DocumentRecord oluştur
        doc_record = persistence.create_document(
            raw_text=extraction.text,
            correlation_id=doc_uuid,
            source=source,
            document_type="UNKNOWN",
            retention_metadata={
                "original_filename": filename,
                "mime_type": mime_type,
                "checksum_sha256": checksum,
                "extraction_method": extraction.extraction_method,
                "ocr_used": extraction.ocr_used
            }
        )

        # 5. AttachmentRecord oluştur
        att_record = persistence.create_attachment(
            document_id=doc_record.id,
            filename=filename,
            content_type=mime_type,
            file_size_bytes=file_size,
            checksum_sha256=checksum,
            storage_path=storage_path,
            page_count=extraction.page_count,
            extracted_text=extraction.text if extraction.success else None,
            ocr_status="COMPLETED" if extraction.ocr_used and extraction.success else ("FAILED" if not extraction.success else "NONE"),
            classification_metadata={
                "source_type": extraction.source_type,
                "extraction_method": extraction.extraction_method,
                "confidence": extraction.confidence,
                "warnings": extraction.warnings
            }
        )

        # 6. Extraction başarısız veya metin boşsa insan incelemesine yönlendir
        if not extraction.success or not sanitized_text:
            doc_record.current_workflow_state = WorkflowState.NEEDS_HUMAN_REVIEW.value
            doc_record.needs_human_review = True
            reason = extraction.error or "Yüklenen evraktan okunabilir metin çıkarılamadı."
            persistence.create_human_review_task(
                document_id=doc_record.id,
                reason=reason,
                severity="high"
            )
            persistence.log_audit_event(
                event_type="OCR_FAILED" if extraction.ocr_used else "EXTRACTION_FAILED",
                document_id=doc_record.id,
                correlation_id=doc_uuid,
                details={"error": extraction.error, "filename": filename}
            )
            db.commit()
            db.refresh(doc_record)
        else:
            persistence.log_audit_event(
                event_type="TEXT_EXTRACTED",
                document_id=doc_record.id,
                correlation_id=doc_uuid,
                details={
                    "method": extraction.extraction_method,
                    "char_count": len(sanitized_text),
                    "ocr_used": extraction.ocr_used
                }
            )
            db.commit()
            db.refresh(doc_record)

        return doc_record, att_record, extraction

    async def process_ingested_document(
        self,
        db: Session,
        document_id: int,
        sender_context: Optional[str] = None
    ) -> ProcessResponse:
        """
        Yüklenmiş evrakı 3 ajanlı Orchestrator iş akışına besler ve sonuçları veritabanına kaydeder.
        """
        persistence = PersistenceService(db)
        doc = persistence.get_document(document_id)
        if not doc:
            raise ValueError(f"Evrak bulunamadı: ID={document_id}")

        if not doc.sanitized_text or not doc.sanitized_text.strip():
            # Boş veya okunamayan evrak durumunda güvenli yanıt
            return ProcessResponse(
                workflow_id=f"WF-{doc.correlation_id}",
                status=WorkflowState.ABSTAINED,
                analysis=None,
                draft=None,
                routing=None,
                confidence="unsupported",
                is_grounded=False,
                needs_human_review=True,
                execution_traces=[]
            )

        persistence.log_audit_event(
            event_type="DOCUMENT_PROCESSING_STARTED",
            document_id=doc.id,
            correlation_id=doc.correlation_id,
            actor="orchestrator",
            details={"document_id": doc.id}
        )

        # 1. İş akışı nesnesi oluştur / güncelle
        wf = persistence.create_workflow_instance(
            document_id=doc.id,
            workflow_id=f"WF-{doc.correlation_id}",
            initial_state=WorkflowState.ANALYZING.value
        )

        # 2. OrchestratorAgent ile 3 ajanlı süreci çalıştır
        req = ProcessRequest(
            document_text=doc.sanitized_text,
            document_id=str(doc.id),
            sender_context=sender_context,
            mode="full"
        )
        result = await self.orchestrator.run(req)

        # 3. Sonuçları Persistence katmanına yaz
        if result.analysis:
            persistence.save_analysis(document_id=doc.id, analysis=result.analysis)

        if result.draft:
            persistence.save_draft(document_id=doc.id, draft=result.draft)

        if result.execution_traces:
            persistence.save_execution_traces(
                document_id=doc.id,
                correlation_id=result.workflow_id,
                traces=result.execution_traces
            )

        # 4. İş akışı durumunu senkronize et
        persistence.transition_workflow_state(
            workflow_id=wf.workflow_id,
            target_state=result.status.value,
            reason=f"İş akışı tamamlandı. Sonuç: {result.status.value}"
        )

        persistence.log_audit_event(
            event_type="DOCUMENT_PROCESSING_COMPLETED",
            document_id=doc.id,
            correlation_id=result.workflow_id,
            actor="orchestrator",
            details={
                "status": result.status.value,
                "needs_human_review": result.needs_human_review,
                "is_grounded": result.is_grounded
            }
        )

        return result
