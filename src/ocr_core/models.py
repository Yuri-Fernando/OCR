"""Modelo de saída versionado (contrato ``ocr-core/document-result``).

Regra: campo desconhecido é ``None``; nada é preenchido por suposição.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum

SCHEMA_VERSION = "ocr-core/document-result/1.0.0"


class Status(str, Enum):
    COMPLETED = "COMPLETED"  # todas as páginas processadas têm conteúdo com evidência
    PARTIAL = "PARTIAL"  # parte das páginas falhou; só as páginas OK são indexáveis
    FAILED = "FAILED"  # nada utilizável; nunca indexar


@dataclass
class ErrorRecord:
    reason_code: str
    message: str
    stage: str
    page: int | None = None
    recoverable: bool = False


@dataclass
class Evidence:
    method: str  # native_text | ocr | docling
    engine: str
    anchor: str  # ex.: pdf:page:1:block:3 | image:line:2 | docling:#/texts/5
    confidence: float | None = None  # só quando o motor fornece; nunca inventada


@dataclass
class Block:
    block_id: str
    page: int
    kind: str  # text | title | section_header | list_item | caption | table | ...
    text: str
    bbox: list[float]  # [x0, y0, x1, y1], origem no canto superior esquerdo
    bbox_unit: str  # pt (PDF) | px (imagem)
    evidence: Evidence


@dataclass
class Table:
    table_id: str
    page: int | None
    bbox: list[float] | None
    bbox_unit: str | None
    n_rows: int
    n_cols: int
    cells: list[list[str]]
    evidence: Evidence


@dataclass
class Page:
    page_number: int
    width: float | None
    height: float | None
    unit: str | None
    method: str | None  # native_text | ocr | docling | None (não processada)
    status: str  # OK | FAILED
    char_count: int = 0
    block_count: int = 0


@dataclass
class Provenance:
    source_name: str
    file_sha256: str | None
    file_size: int | None
    detected_format: str | None
    parser: str | None
    parser_version: str | None
    ocr_engine: str | None
    ocr_engine_version: str | None
    ocr_lang_used: str | None
    package_version: str
    pipeline_version: str
    config_hash: str
    idempotency_key: str | None
    tenant_id: str
    created_at: str
    processing_location: str = "local"  # o pacote não chama nenhum serviço remoto


@dataclass
class Quality:
    pages_total: int | None = None
    pages_processed: int = 0
    pages_failed: int = 0
    truncated: bool = False
    coverage: float | None = None  # páginas OK / páginas processadas


@dataclass
class DocumentResult:
    document_id: str | None
    status: Status
    provenance: Provenance
    config: dict
    pages: list[Page] = field(default_factory=list)
    blocks: list[Block] = field(default_factory=list)
    tables: list[Table] = field(default_factory=list)
    errors: list[ErrorRecord] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    quality: Quality = field(default_factory=Quality)
    schema_version: str = SCHEMA_VERSION

    @property
    def is_usable(self) -> bool:
        return self.status != Status.FAILED and bool(self.blocks or self.tables)

    def ok_pages(self) -> set[int]:
        return {p.page_number for p in self.pages if p.status == "OK"}

    def text(self) -> str:
        return "\n".join(b.text for b in self.blocks)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["status"] = self.status.value
        d["is_usable"] = self.is_usable
        return d
