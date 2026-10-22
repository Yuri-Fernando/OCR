"""Chunks ancorados para RAG.

Diferente de ``DoclingPipeline.gerar_chunks_semanticos`` (v3, preservado), cada chunk carrega
document_id, sha256 do arquivo, páginas e âncoras dos blocos de origem; nunca atravessa páginas;
e documentos FAILED (ou páginas FAILED de um PARTIAL) não geram chunks.
"""
from __future__ import annotations

from .models import DocumentResult, Status

_HEADING_KINDS = {"title", "section_header"}


class NotIndexableError(Exception):
    def __init__(self, result: DocumentResult):
        codes = sorted({e.reason_code for e in result.errors}) or ["NO_CONTENT"]
        super().__init__(f"documento {result.provenance.source_name} não indexável: status={result.status.value} {codes}")
        self.reason_codes = codes


def chunks_for_index(result: DocumentResult, max_chars: int = 1200) -> list[dict]:
    if result.status == Status.FAILED or not result.is_usable:
        raise NotIndexableError(result)

    ok_pages = result.ok_pages()
    chunks: list[dict] = []
    section = None
    current: list = []

    def flush():
        if not current:
            return
        chunks.append(
            {
                "chunk_id": f"{result.document_id}-c{len(chunks) + 1}",
                "document_id": result.document_id,
                "file_sha256": result.provenance.file_sha256,
                "pipeline_version": result.provenance.pipeline_version,
                "section": section,
                "pages": [current[0].page],
                "anchors": [b.evidence.anchor for b in current],
                "methods": sorted({b.evidence.method for b in current}),
                "text": "\n\n".join(b.text for b in current),
            }
        )
        current.clear()

    for block in result.blocks:
        if block.page not in ok_pages:
            continue
        if current and (block.page != current[0].page
                        or sum(len(b.text) for b in current) + len(block.text) > max_chars):
            flush()
        if block.kind in _HEADING_KINDS:
            flush()
            section = block.text.splitlines()[0][:200]
        current.append(block)
    flush()
    return chunks
