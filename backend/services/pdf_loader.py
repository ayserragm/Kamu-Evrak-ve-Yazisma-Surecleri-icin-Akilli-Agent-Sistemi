import os
import re
from dataclasses import dataclass, field
import pdfplumber


@dataclass
class DocumentChunk:
    chunk_id: int
    source: str
    section_number: str
    section_title: str
    page_start: int
    page_end: int
    content: str


@dataclass
class PDFLoadResult:
    total_pages: int
    unextracted_pages: list[int] = field(default_factory=list)
    chunks: list[DocumentChunk] = field(default_factory=list)


class PDFLoader:
    """
    Resmî Yazışmalar Kılavuzu PDF dosyasını okuyup ana ve alt bölüm hiyerarşisine
    (Örn: 13. Metin -> 13.1. Metin Sonu Arz/Rica Kullanımı) göre chunk'lara bölen servis.
    """

    def __init__(self, pdf_path: str = "data/knowledge/kilavuz.pdf"):
        self.pdf_path = pdf_path
        # Hem ana başlıkları (30. TEKİT YAZISI) hem alt başlıkları (13.1. Metin Sonu Arz/Rica Kullanımı) yakalayan regex
        self.section_pattern = re.compile(
            r"^([0-9]{1,2}(\.[0-9]{1,2})?)\.\s+([A-ZÇĞİÖŞÜa-zçğıöşü\s\-\(\)\/\.\,]+)$",
            re.MULTILINE
        )

    def load_and_chunk(self, max_chunk_chars: int = 1500) -> PDFLoadResult:
        if not os.path.exists(self.pdf_path):
            raise FileNotFoundError(f"Kılavuz PDF dosyası bulunamadı: {self.pdf_path}")

        unextracted_pages = []
        pages_data = []

        with pdfplumber.open(self.pdf_path) as pdf:
            total_pages = len(pdf.pages)
            for page_idx, page in enumerate(pdf.pages, start=1):
                text = page.extract_text()
                if not text or not text.strip():
                    unextracted_pages.append(page_idx)
                    continue
                pages_data.append((page_idx, text.strip()))

        chunks = []
        chunk_id = 1

        current_sec_num = "0"
        current_sec_title = "Giriş ve Genel Bilgiler"
        current_pages = []
        current_text_blocks = []

        for page_num, page_text in pages_data:
            # İçindekiler sayfalarını (Sayfa 3-4) genel olarak geç, asıl içerik Sayfa 5'ten başlar
            if page_num in [3, 4] and "İÇİNDEKİLER" in page_text:
                continue

            lines = page_text.split("\n")

            for line in lines:
                stripped_line = line.strip()
                match = self.section_pattern.match(stripped_line)

                # Yeni bir ana veya alt bölüm başlığı bulunduysa (Örn: "13.1. Metin Sonu Arz/Rica Kullanımı", "30. TEKİT YAZISI")
                if match and len(stripped_line) < 70 and not stripped_line.endswith("..."):
                    # Önceki bölümün içeriğini chunk'a dönüştür
                    if current_text_blocks:
                        accumulated_text = "\n".join(current_text_blocks).strip()
                        if accumulated_text:
                            sub_chunks = self._split_large_text(
                                text=accumulated_text,
                                max_chars=max_chunk_chars
                            )
                            for sub_text in sub_chunks:
                                chunks.append(DocumentChunk(
                                    chunk_id=chunk_id,
                                    source=os.path.basename(self.pdf_path),
                                    section_number=current_sec_num,
                                    section_title=current_sec_title,
                                    page_start=min(current_pages) if current_pages else page_num,
                                    page_end=max(current_pages) if current_pages else page_num,
                                    content=sub_text
                                ))
                                chunk_id += 1

                    # Yeni bölüm başlat
                    current_sec_num = match.group(1)
                    raw_title = match.group(3).strip()
                    current_sec_title = f"{current_sec_num}. {raw_title}"
                    current_pages = [page_num]
                    current_text_blocks = [stripped_line]
                else:
                    if page_num not in current_pages:
                        current_pages.append(page_num)
                    current_text_blocks.append(stripped_line)

        # Kalan son bloğu chunk'a dönüştür
        if current_text_blocks:
            accumulated_text = "\n".join(current_text_blocks).strip()
            if accumulated_text:
                sub_chunks = self._split_large_text(
                    text=accumulated_text,
                    max_chars=max_chunk_chars
                )
                for sub_text in sub_chunks:
                    chunks.append(DocumentChunk(
                        chunk_id=chunk_id,
                        source=os.path.basename(self.pdf_path),
                        section_number=current_sec_num,
                        section_title=current_sec_title,
                        page_start=min(current_pages) if current_pages else total_pages,
                        page_end=max(current_pages) if current_pages else total_pages,
                        content=sub_text
                    ))
                    chunk_id += 1

        return PDFLoadResult(
            total_pages=total_pages,
            unextracted_pages=unextracted_pages,
            chunks=chunks
        )

    def _split_large_text(self, text: str, max_chars: int = 1500) -> list[str]:
        """
        Bölüm çok uzunsa paragrafları dikkate alarak anlam bütünlüğünü koruyarak böler.
        """
        if len(text) <= max_chars:
            return [text]

        paragraphs = text.split("\n\n")
        sub_chunks = []
        current_chunk = []
        current_len = 0

        for p in paragraphs:
            p_len = len(p)
            if current_len + p_len > max_chars and current_chunk:
                sub_chunks.append("\n\n".join(current_chunk).strip())
                current_chunk = [p]
                current_len = p_len
            else:
                current_chunk.append(p)
                current_len += p_len + 2

        if current_chunk:
            sub_chunks.append("\n\n".join(current_chunk).strip())

        return sub_chunks
