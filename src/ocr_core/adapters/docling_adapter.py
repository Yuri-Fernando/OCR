"""Adapter Docling (layout profundo + TableFormer), opcional.

Diferenças em relação ao ``docling_pipeline_v3.py`` (preservado):
- ``max_pages`` é repassado ao conversor (``page_range``) — no v3 o parâmetro era ignorado;
- falha de tabela vira ``TABLE_EXTRACTION_FAILED`` (no v3, ``except: pass``);
- ausência do Docling é ``MISSING_DEPENDENCY`` — nunca troca silenciosa de motor nem texto substituto.
"""
from __future__ import annotations

from pathlib import Path

from ..errors import CorruptInputError, MissingDependencyError
from ..models import Block, ErrorRecord, Evidence, Page, Table


def parser_version() -> str:
    import importlib.metadata as md

    return md.version("docling")


def _converter():
    try:
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption
    except ImportError as exc:
        raise MissingDependencyError(f"Docling não importável: {exc}") from exc
    opts = PdfPipelineOptions()
    opts.do_ocr = True
    opts.do_table_structure = True
    return DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})


def extract_docling(path: Path, *, max_pages, is_pdf: bool):
    """Retorna (pages, blocks, tables, errors, pages_total, truncated)."""
    conv = _converter()
    kwargs = {"raises_on_error": False}
    if max_pages:
        kwargs["page_range"] = (1, max_pages)
    try:
        res = conv.convert(str(path), **kwargs)
    except Exception as exc:
        raise CorruptInputError(f"Docling não converteu o arquivo: {exc}") from exc

    status = getattr(res.status, "value", str(res.status))
    errors = [ErrorRecord("PARSER_ERROR", str(getattr(e, "error_message", e)), "docling") for e in (res.errors or [])]
    if status == "failure":
        if not errors:
            errors.append(ErrorRecord("PARSER_ERROR", "Docling retornou status failure", "docling"))
        return [], [], [], None, False, errors

    doc = res.document
    version = parser_version()
    engine = f"docling {version}"
    heights = {no: p.size.height for no, p in doc.pages.items()}
    blocks, tables = [], []

    for item, _level in doc.iterate_items():
        prov = item.prov[0] if getattr(item, "prov", None) else None
        page_no = prov.page_no if prov else None
        bbox = None
        if prov is not None and page_no in heights:
            tl = prov.bbox.to_top_left_origin(heights[page_no])
            bbox = [round(tl.l, 2), round(tl.t, 2), round(tl.r, 2), round(tl.b, 2)]
        label = getattr(getattr(item, "label", None), "value", "text")
        anchor = f"docling:{item.self_ref}"

        if label == "table":
            try:
                df = item.export_to_dataframe(doc)
                cells = [[str(c) for c in df.columns]] + [[str(v) for v in row] for row in df.itertuples(index=False)]
                tables.append(Table(f"t{len(tables) + 1}", page_no, bbox, "pt" if bbox else None, len(df), len(df.columns),
                                    cells, Evidence("docling", engine, anchor)))
            except Exception as exc:
                errors.append(ErrorRecord("TABLE_EXTRACTION_FAILED", str(exc), "docling_table", page_no, True))
            continue

        text = (getattr(item, "text", "") or "").strip()
        if not text or page_no is None or bbox is None:
            continue
        blocks.append(Block(f"d{len(blocks) + 1}", page_no, label, text, bbox, "pt", Evidence("docling", engine, anchor)))

    pages = []
    for no in sorted(doc.pages):
        size = doc.pages[no].size
        page_blocks = [b for b in blocks if b.page == no]
        page_tables = [t for t in tables if t.page == no]
        ok = bool(page_blocks or page_tables)
        pages.append(Page(no, size.width, size.height, "pt", "docling", "OK" if ok else "FAILED",
                          sum(len(b.text) for b in page_blocks), len(page_blocks)))
        if not ok:
            errors.append(ErrorRecord("NO_TEXT_FOUND", "Docling não extraiu conteúdo da página", "docling", no, True))

    if is_pdf:
        from .pymupdf_adapter import open_pdf

        with open_pdf(path) as pdf:
            pages_total = pdf.page_count
    else:
        pages_total = len(doc.pages) or None  # docx/pptx: total conhecido = páginas convertidas
    truncated = bool(max_pages and pages_total and pages_total > len(doc.pages))
    return pages, blocks, tables, pages_total, truncated, errors
