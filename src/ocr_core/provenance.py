"""Hash de conteúdo, chave de idempotência e detecção de formato por conteúdo."""
from __future__ import annotations

import hashlib
from pathlib import Path

_MAGIC = (
    (b"%PDF", "pdf"),
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"\xff\xd8\xff", "jpeg"),
    (b"II*\x00", "tiff"),
    (b"MM\x00*", "tiff"),
    (b"BM", "bmp"),
    (b"PK\x03\x04", "ooxml"),
)

_OOXML_SUFFIXES = {".docx", ".pptx", ".xlsx"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 16):
            h.update(chunk)
    return h.hexdigest()


def detect_format(path: Path) -> str | None:
    """Formato pelos magic bytes (o nome do arquivo não é confiável)."""
    with open(path, "rb") as f:
        head = f.read(16)
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    for magic, fmt in _MAGIC:
        if head.startswith(magic):
            if fmt == "ooxml" and path.suffix.lower() not in _OOXML_SUFFIXES:
                return None  # zip genérico não é documento
            return fmt
    return None


def idempotency_key(file_sha256: str, pipeline_version: str, config_hash: str, tenant_id: str = "local") -> str:
    """Chave = conteúdo + versão do pipeline + configuração + tenant.

    Reprocessar o mesmo arquivo com outro pipeline/config gera outra chave (e outro resultado),
    preservando o histórico do anterior.
    """
    material = "|".join((tenant_id, file_sha256, pipeline_version, config_hash))
    return hashlib.sha256(material.encode("utf-8")).hexdigest()
