import re
from pathlib import Path

_PUA_BULLET_RE = re.compile(r"[\uf071\uf0a1\uf0a7\uf0b7\uf0d8\uf0fc\uf0e0\uf0b0\uf076\uf02d]")
_UNSUPPORTED_RE = re.compile(r"[\ue000-\uf8ff\ufffd]")


def sanitize_text(text: str) -> str:
    """Replace PDF Private Use Area bullets and strip unsupported glyphs."""
    if not text:
        return ""
    text = _PUA_BULLET_RE.sub("• ", text)
    text = _UNSUPPORTED_RE.sub("", text)
    text = re.sub(r"[ \t]*•[ \t]+", " • ", text)
    text = re.sub(r"^(?:[ \t]*•[ \t]*)+", "• ", text, flags=re.MULTILINE)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def extract_document(filename: str, content: bytes) -> tuple[str, list[dict]]:
    suffix = Path(filename).suffix.lower()
    if suffix in {".txt", ".md", ".markdown"}:
        text = sanitize_text(content.decode("utf-8-sig", errors="replace"))
        return "document", [{"page": 1, "text": text}]
    if suffix == ".pdf":
        from pypdf import PdfReader
        import io
        pages = [{"page": i + 1, "text": sanitize_text(page.extract_text() or "")} for i, page in enumerate(PdfReader(io.BytesIO(content)).pages)]
        return "pdf", pages
    if suffix == ".docx":
        from docx import Document
        import io
        doc = Document(io.BytesIO(content))
        paragraphs = []
        for para in doc.paragraphs:
            text = sanitize_text(para.text)
            if text:
                paragraphs.append((para.style.name if para.style else "", text))
        body = "\n\n".join((f"{text}:" if "Heading" in style else text) for style, text in paragraphs)
        for table in doc.tables:
            body += "\n\n" + "\n".join(" | ".join(sanitize_text(cell.text) for cell in row.cells) for row in table.rows)
        return "docx", [{"page": 1, "text": body}]
    raise ValueError("Unsupported file type. Upload PDF, DOCX, TXT, or Markdown.")
