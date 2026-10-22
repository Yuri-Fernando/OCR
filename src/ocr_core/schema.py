"""JSON Schema do contrato ``ocr-core/document-result/1.0.0``.

Fonte única do schema; ``schemas/document_result.schema.json`` é exportado daqui
(``python -m ocr_core schema --write``) e um teste garante que os dois não divergem.
"""
from __future__ import annotations

from .errors import REASON_CODES
from .models import SCHEMA_VERSION

_NUM_OR_NULL = {"type": ["number", "null"]}
_STR_OR_NULL = {"type": ["string", "null"]}
_INT_OR_NULL = {"type": ["integer", "null"]}
_BBOX = {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4}

_EVIDENCE = {
    "type": "object",
    "required": ["method", "engine", "anchor", "confidence"],
    "additionalProperties": False,
    "properties": {
        "method": {"enum": ["native_text", "ocr", "docling"]},
        "engine": {"type": "string"},
        "anchor": {"type": "string", "minLength": 1},
        "confidence": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
    },
}


def document_result_schema() -> dict:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://github.com/Yuri-Fernando/OCR/schemas/document_result.schema.json",
        "title": "DocumentResult",
        "description": "Saída do motor documental ocr_core. Campos desconhecidos são null; nada é inferido.",
        "type": "object",
        "required": ["schema_version", "document_id", "status", "is_usable", "provenance", "config",
                     "pages", "blocks", "tables", "errors", "warnings", "quality"],
        "additionalProperties": False,
        "properties": {
            "schema_version": {"const": SCHEMA_VERSION},
            "document_id": _STR_OR_NULL,
            "status": {"enum": ["COMPLETED", "PARTIAL", "FAILED"]},
            "is_usable": {"type": "boolean"},
            "config": {"type": "object"},
            "provenance": {
                "type": "object",
                "additionalProperties": False,
                "required": ["source_name", "file_sha256", "file_size", "detected_format", "parser", "parser_version",
                             "ocr_engine", "ocr_engine_version", "ocr_lang_used", "package_version",
                             "pipeline_version", "config_hash", "idempotency_key", "tenant_id", "created_at",
                             "processing_location"],
                "properties": {
                    "source_name": {"type": "string"},
                    "file_sha256": {"type": ["string", "null"], "pattern": "^[0-9a-f]{64}$"},
                    "file_size": _INT_OR_NULL,
                    "detected_format": _STR_OR_NULL,
                    "parser": _STR_OR_NULL,
                    "parser_version": _STR_OR_NULL,
                    "ocr_engine": _STR_OR_NULL,
                    "ocr_engine_version": _STR_OR_NULL,
                    "ocr_lang_used": _STR_OR_NULL,
                    "package_version": {"type": "string"},
                    "pipeline_version": {"type": "string"},
                    "config_hash": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                    "idempotency_key": {"type": ["string", "null"], "pattern": "^[0-9a-f]{64}$"},
                    "tenant_id": {"type": "string"},
                    "created_at": {"type": "string"},
                    "processing_location": {"const": "local"},
                },
            },
            "pages": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["page_number", "width", "height", "unit", "method", "status", "char_count", "block_count"],
                    "properties": {
                        "page_number": {"type": "integer", "minimum": 1},
                        "width": _NUM_OR_NULL,
                        "height": _NUM_OR_NULL,
                        "unit": _STR_OR_NULL,
                        "method": _STR_OR_NULL,
                        "status": {"enum": ["OK", "FAILED"]},
                        "char_count": {"type": "integer", "minimum": 0},
                        "block_count": {"type": "integer", "minimum": 0},
                    },
                },
            },
            "blocks": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["block_id", "page", "kind", "text", "bbox", "bbox_unit", "evidence"],
                    "properties": {
                        "block_id": {"type": "string"},
                        "page": {"type": "integer", "minimum": 1},
                        "kind": {"type": "string"},
                        "text": {"type": "string", "minLength": 1},
                        "bbox": _BBOX,
                        "bbox_unit": {"enum": ["pt", "px"]},
                        "evidence": _EVIDENCE,
                    },
                },
            },
            "tables": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["table_id", "page", "bbox", "bbox_unit", "n_rows", "n_cols", "cells", "evidence"],
                    "properties": {
                        "table_id": {"type": "string"},
                        "page": _INT_OR_NULL,
                        "bbox": {"anyOf": [_BBOX, {"type": "null"}]},
                        "bbox_unit": _STR_OR_NULL,
                        "n_rows": {"type": "integer", "minimum": 0},
                        "n_cols": {"type": "integer", "minimum": 0},
                        "cells": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}},
                        "evidence": _EVIDENCE,
                    },
                },
            },
            "errors": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["reason_code", "message", "stage", "page", "recoverable"],
                    "properties": {
                        "reason_code": {"enum": sorted(REASON_CODES)},
                        "message": {"type": "string"},
                        "stage": {"type": "string"},
                        "page": _INT_OR_NULL,
                        "recoverable": {"type": "boolean"},
                    },
                },
            },
            "warnings": {"type": "array", "items": {"type": "string"}},
            "quality": {
                "type": "object",
                "additionalProperties": False,
                "required": ["pages_total", "pages_processed", "pages_failed", "truncated", "coverage"],
                "properties": {
                    "pages_total": _INT_OR_NULL,
                    "pages_processed": {"type": "integer", "minimum": 0},
                    "pages_failed": {"type": "integer", "minimum": 0},
                    "truncated": {"type": "boolean"},
                    "coverage": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
                },
            },
        },
    }
