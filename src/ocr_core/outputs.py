"""Materializa um DocumentResult em disco (JSON + Markdown + chunks), sempre por escrita atômica."""
from __future__ import annotations

from pathlib import Path

from .chunking import NotIndexableError, chunks_for_index
from .io import atomic_write_json, atomic_write_text
from .models import DocumentResult, Status

RESULT_FILE = "document_result.json"
EXIT_CODES = {Status.COMPLETED: 0, Status.PARTIAL: 3, Status.FAILED: 2}


def to_markdown(result: DocumentResult) -> str:
    lines = [f"# {result.provenance.source_name}", ""]
    if result.status != Status.COMPLETED:
        lines += [f"> status: {result.status.value} — páginas com falha não aparecem abaixo.", ""]
    ok = result.ok_pages()
    for page in result.pages:
        if page.page_number not in ok:
            continue
        lines += [f"## Página {page.page_number}", ""]
        for b in (b for b in result.blocks if b.page == page.page_number):
            lines += [("### " + b.text) if b.kind in {"title", "section_header"} else b.text, ""]
    for t in result.tables:
        if t.cells:
            lines += [f"## Tabela {t.table_id} (página {t.page})", "",
                      "| " + " | ".join(t.cells[0]) + " |", "|" + "---|" * len(t.cells[0])]
            lines += ["| " + " | ".join(row) + " |" for row in t.cells[1:]]
            lines.append("")
    return "\n".join(lines)


def write_outputs(result: DocumentResult, out_dir: Path, stem: str = "documento") -> dict[str, str]:
    """Grava os artefatos. Markdown e chunks só existem para documentos utilizáveis."""
    out_dir = Path(out_dir)
    files = {"result": str(out_dir / RESULT_FILE)}
    atomic_write_json(out_dir / RESULT_FILE, result.to_dict())
    if result.is_usable:
        md = out_dir / f"{stem}_estruturado.md"
        atomic_write_text(md, to_markdown(result))
        files["markdown"] = str(md)
        try:
            chunks = chunks_for_index(result)
        except NotIndexableError:  # pragma: no cover - is_usable já filtra
            chunks = None
        if chunks is not None:
            cp = out_dir / f"{stem}_chunks_rag.json"
            atomic_write_json(cp, chunks)
            files["chunks"] = str(cp)
    return files
