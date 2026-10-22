"""Ponto de entrada: ``extract(path, config) -> DocumentResult``.

Roteamento por conteúdo (magic bytes), nunca por extensão. Qualquer falha vira
``ErrorRecord`` com ``reason_code``; o status agrega as páginas:
  todas OK -> COMPLETED · algumas OK -> PARTIAL · nenhuma OK -> FAILED.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from . import PIPELINE_VERSION, __version__
from .adapters import pymupdf_adapter
from .adapters.tesseract_adapter import TesseractEngine, open_image
from .config import ExtractionConfig
from .errors import InvalidConfigError, OcrCoreError, UnsupportedFormatError
from .models import DocumentResult, ErrorRecord, Page, Provenance, Quality, Status
from .provenance import detect_format, idempotency_key, sha256_file

IMAGE_FORMATS = {"png", "jpeg", "tiff", "bmp", "webp"}


class _Run:
    """Estado mutável de uma extração (evita repassar 10 variáveis entre funções)."""

    def __init__(self, path: Path, config: ExtractionConfig):
        self.path = path
        self.config = config
        self.prov = Provenance(
            source_name=path.name,
            file_sha256=None,
            file_size=None,
            detected_format=None,
            parser=None,
            parser_version=None,
            ocr_engine=None,
            ocr_engine_version=None,
            ocr_lang_used=None,
            package_version=__version__,
            pipeline_version=PIPELINE_VERSION,
            config_hash=config.config_hash(),
            idempotency_key=None,
            tenant_id=config.tenant_id,
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        self.result = DocumentResult(document_id=None, status=Status.FAILED, provenance=self.prov,
                                     config=config.hashed_fields())
        self._ocr: TesseractEngine | None = None

    def ocr_engine(self) -> TesseractEngine:
        if self._ocr is None:
            self._ocr = TesseractEngine(self.config.ocr_lang, self.config.tesseract_cmd)
            self.prov.ocr_engine = "tesseract"
            self.prov.ocr_engine_version = self._ocr.version
            self.prov.ocr_lang_used = self._ocr.lang
            if self._ocr.lang_note:
                self.result.warnings.append(self._ocr.lang_note)
        return self._ocr

    def fail(self, exc: OcrCoreError, stage: str) -> DocumentResult:
        self.result.errors.append(ErrorRecord(exc.reason_code, str(exc), stage, exc.page))
        self.result.status = Status.FAILED
        return self.result


def extract(path: str | Path, config: ExtractionConfig | None = None) -> DocumentResult:
    config = config or ExtractionConfig()
    path = Path(path)
    run = _Run(path, config)

    problems = config.validate()
    if problems:
        return run.fail(InvalidConfigError("; ".join(problems)), "config")
    if not path.is_file():
        from .errors import InputNotFoundError

        return run.fail(InputNotFoundError(f"arquivo não encontrado: {path.name}"), "intake")

    run.prov.file_sha256 = sha256_file(path)
    run.prov.file_size = path.stat().st_size
    run.prov.idempotency_key = idempotency_key(run.prov.file_sha256, PIPELINE_VERSION, run.prov.config_hash, config.tenant_id)
    run.result.document_id = "doc_" + run.prov.idempotency_key[:24]
    fmt = run.prov.detected_format = detect_format(path)

    try:
        engine = _choose_engine(config.engine, fmt)
        if engine == "docling":
            _run_docling(run, fmt)
        elif engine == "pymupdf":
            _run_pdf(run)
        else:
            _run_image(run)
    except OcrCoreError as exc:
        return run.fail(exc, "extract")

    _finalize(run.result)
    return run.result


def _choose_engine(engine: str, fmt: str | None) -> str:
    if fmt is None:
        raise UnsupportedFormatError("conteúdo não reconhecido (PDF, imagem ou DOCX/PPTX/XLSX)")
    if engine == "docling":
        if fmt in IMAGE_FORMATS | {"pdf", "ooxml"}:
            return "docling"
    elif engine == "pymupdf" or (engine == "auto" and fmt == "pdf"):
        if fmt == "pdf":
            return "pymupdf"
    elif engine == "tesseract" or (engine == "auto" and fmt in IMAGE_FORMATS):
        if fmt in IMAGE_FORMATS:
            return "tesseract"
    elif engine == "auto" and fmt == "ooxml":
        return "docling"
    raise UnsupportedFormatError(f"formato '{fmt}' não suportado pela engine '{engine}'")


def _run_pdf(run: _Run) -> None:
    run.prov.parser = "pymupdf"
    run.prov.parser_version = pymupdf_adapter.parser_version()
    with pymupdf_adapter.open_pdf(run.path) as doc:
        pages, blocks, errors, total, truncated, _ = pymupdf_adapter.extract_pdf(
            doc,
            max_pages=run.config.max_pages,
            ocr_scanned_pages=run.config.ocr_scanned_pages,
            ocr_dpi=run.config.ocr_dpi,
            get_ocr_engine=run.ocr_engine,
        )
    r = run.result
    r.pages, r.blocks, r.errors = pages, blocks, r.errors + errors
    r.quality = Quality(pages_total=total, pages_processed=len(pages), truncated=truncated)


def _run_image(run: _Run) -> None:
    run.prov.parser = "pillow"
    import PIL

    run.prov.parser_version = PIL.__version__
    img = open_image(run.path)  # CorruptInputError antes de exigir o Tesseract
    ocr = run.ocr_engine()
    frames = getattr(img, "n_frames", 1)  # TIFF multipágina
    limit = min(frames, run.config.max_pages) if run.config.max_pages else frames
    r = run.result
    for idx in range(limit):
        page_no = idx + 1
        if frames > 1:
            img.seek(idx)
        frame = img.convert("RGB")
        try:
            blocks = ocr.ocr_image(frame, page_no, f"image:page:{page_no}")
        except OcrCoreError as exc:
            r.errors.append(ErrorRecord(exc.reason_code, str(exc), "image_ocr", page_no, True))
            r.pages.append(Page(page_no, frame.width, frame.height, "px", "ocr", "FAILED"))
            continue
        if not blocks:
            r.errors.append(ErrorRecord("NO_TEXT_FOUND", "OCR não encontrou texto", "image_ocr", page_no, True))
            r.pages.append(Page(page_no, frame.width, frame.height, "px", "ocr", "FAILED"))
            continue
        r.blocks.extend(blocks)
        r.pages.append(Page(page_no, frame.width, frame.height, "px", "ocr", "OK",
                            sum(len(b.text) for b in blocks), len(blocks)))
    r.quality = Quality(pages_total=frames, pages_processed=limit, truncated=limit < frames)


def _run_docling(run: _Run, fmt: str) -> None:
    from .adapters import docling_adapter

    run.prov.parser = "docling"
    run.prov.parser_version = docling_adapter.parser_version()
    run.prov.ocr_engine = "docling-default"
    pages, blocks, tables, total, truncated, errors = docling_adapter.extract_docling(
        run.path, max_pages=run.config.max_pages, is_pdf=fmt == "pdf"
    )
    r = run.result
    r.pages, r.blocks, r.tables, r.errors = pages, blocks, tables, r.errors + errors
    r.quality = Quality(pages_total=total, pages_processed=len(pages), truncated=truncated)


def _finalize(r: DocumentResult) -> None:
    ok = sum(1 for p in r.pages if p.status == "OK")
    r.quality.pages_failed = sum(1 for p in r.pages if p.status != "OK")
    r.quality.coverage = round(ok / len(r.pages), 4) if r.pages else None
    has_content = bool(r.blocks or r.tables)
    if ok == 0 or not has_content:
        r.status = Status.FAILED
        if not r.errors:
            r.errors.append(ErrorRecord("NO_TEXT_FOUND", "nenhum conteúdo extraído", "extract"))
    elif r.quality.pages_failed or any(e.reason_code == "TABLE_EXTRACTION_FAILED" for e in r.errors):
        r.status = Status.PARTIAL
    else:
        r.status = Status.COMPLETED
