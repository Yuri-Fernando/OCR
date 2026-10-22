"""Adapter PyMuPDF: texto nativo de PDF com bbox (pt) e OCR por página quando não há camada de texto."""
from __future__ import annotations

from pathlib import Path

from ..errors import CorruptInputError, EncryptedInputError, MissingDependencyError, OcrCoreError
from ..models import Block, ErrorRecord, Evidence, Page

_HEADER_FONT_RATIO = 1.3  # fonte >= 1.3x a mediana da página vira "title" (heurística declarada)


def _fitz():
    try:
        import fitz
    except ImportError as exc:  # pragma: no cover
        raise MissingDependencyError(f"PyMuPDF não importável: {exc}") from exc
    return fitz


def parser_version() -> str:
    return _fitz().VersionBind


def open_pdf(path: Path):
    fitz = _fitz()
    try:
        doc = fitz.open(str(path))
    except Exception as exc:
        raise CorruptInputError(f"PDF ilegível: {exc}") from exc
    if doc.needs_pass:
        doc.close()
        raise EncryptedInputError("PDF protegido por senha")
    if doc.page_count == 0:
        doc.close()
        raise CorruptInputError("PDF sem páginas legíveis")
    return doc


def _native_blocks(page, page_no: int, engine: str) -> list[Block]:
    raw = page.get_text("dict")
    sizes = [s["size"] for b in raw["blocks"] if b.get("type") == 0 for l in b["lines"] for s in l["spans"]]
    median = sorted(sizes)[len(sizes) // 2] if sizes else 0
    blocks = []
    for i, b in enumerate(raw["blocks"]):
        if b.get("type") != 0:
            continue
        lines = [" ".join(s["text"] for s in l["spans"]).strip() for l in b["lines"]]
        text = "\n".join(t for t in lines if t)
        if not text:
            continue
        max_size = max((s["size"] for l in b["lines"] for s in l["spans"]), default=0)
        kind = "title" if median and max_size >= _HEADER_FONT_RATIO * median else "text"
        blocks.append(
            Block(
                block_id=f"p{page_no}-b{i}",
                page=page_no,
                kind=kind,
                text=text,
                bbox=[round(v, 2) for v in b["bbox"]],
                bbox_unit="pt",
                evidence=Evidence(method="native_text", engine=engine, anchor=f"pdf:page:{page_no}:block:{i}"),
            )
        )
    return blocks


def extract_pdf(doc, *, max_pages, ocr_scanned_pages: bool, ocr_dpi: int, get_ocr_engine):
    """Retorna (pages, blocks, errors, pages_total, truncated, ocr_engine_used)."""
    fitz = _fitz()
    engine = f"pymupdf {fitz.VersionBind}"
    pages_total = doc.page_count
    limit = min(pages_total, max_pages) if max_pages else pages_total
    pages, blocks, errors = [], [], []
    ocr_engine_used = None

    for idx in range(limit):
        page_no = idx + 1
        page = doc[idx]
        rect = page.rect
        page_blocks = _native_blocks(page, page_no, engine)
        method = "native_text"

        if not page_blocks:
            if not ocr_scanned_pages:
                errors.append(ErrorRecord("NO_TEXT_LAYER", "página sem camada de texto (OCR desabilitado)", "pdf_native", page_no, True))
                pages.append(Page(page_no, rect.width, rect.height, "pt", None, "FAILED"))
                continue
            method = "ocr"
            try:
                ocr = get_ocr_engine()
                ocr_engine_used = ocr
                pix = page.get_pixmap(dpi=ocr_dpi)
                from PIL import Image

                img = Image.frombytes("RGB" if pix.n < 4 else "RGBA", (pix.width, pix.height), pix.samples)
                page_blocks = ocr.ocr_image(img, page_no, f"pdf:page:{page_no}:ocr", scale=72.0 / ocr_dpi, unit="pt")
            except OcrCoreError as exc:
                errors.append(ErrorRecord(exc.reason_code, str(exc), "pdf_ocr", page_no, True))
                pages.append(Page(page_no, rect.width, rect.height, "pt", method, "FAILED"))
                continue
            if not page_blocks:
                errors.append(ErrorRecord("NO_TEXT_FOUND", "OCR não encontrou texto na página", "pdf_ocr", page_no, True))
                pages.append(Page(page_no, rect.width, rect.height, "pt", method, "FAILED"))
                continue

        blocks.extend(page_blocks)
        pages.append(
            Page(page_no, rect.width, rect.height, "pt", method, "OK",
                 char_count=sum(len(b.text) for b in page_blocks), block_count=len(page_blocks))
        )

    return pages, blocks, errors, pages_total, limit < pages_total, ocr_engine_used
