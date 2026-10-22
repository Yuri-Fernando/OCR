"""CLI: ``python -m ocr_core extract <arquivo> --out <dir>`` e ``python -m ocr_core schema``.

Códigos de saída: 0 COMPLETED · 3 PARTIAL · 2 FAILED.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import ENGINES, ExtractionConfig
from .extract import extract
from .io import atomic_write_json, safe_name
from .outputs import EXIT_CODES, write_outputs
from .schema import document_result_schema

REPO_SCHEMA = Path(__file__).resolve().parents[2] / "schemas" / "document_result.schema.json"


def _config_from_args(a) -> ExtractionConfig:
    return ExtractionConfig(engine=a.engine, ocr_lang=a.lang, max_pages=a.max_pages,
                            ocr_scanned_pages=not a.no_ocr, ocr_dpi=a.dpi, tesseract_cmd=a.tesseract_cmd)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="ocr_core", description="Motor documental local (OCR/PDF/Docling)")
    sub = p.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("extract", help="extrai um documento para DocumentResult JSON")
    e.add_argument("arquivo")
    e.add_argument("--out", help="pasta de saída; sem --out imprime o JSON")
    e.add_argument("--engine", default="auto", choices=ENGINES)
    e.add_argument("--lang", default="auto")
    e.add_argument("--max-pages", type=int)
    e.add_argument("--dpi", type=int, default=300)
    e.add_argument("--no-ocr", action="store_true", help="não faz OCR de páginas sem texto")
    e.add_argument("--tesseract-cmd")

    s = sub.add_parser("schema", help="imprime ou exporta o JSON Schema")
    s.add_argument("--write", action="store_true", help=f"grava em {REPO_SCHEMA}")

    a = p.parse_args(argv)
    if a.cmd == "schema":
        if a.write:
            atomic_write_json(REPO_SCHEMA, document_result_schema())
            print(REPO_SCHEMA)
        else:
            print(json.dumps(document_result_schema(), ensure_ascii=False, indent=2))
        return 0

    result = extract(a.arquivo, _config_from_args(a))
    if a.out:
        files = write_outputs(result, Path(a.out), safe_name(Path(a.arquivo).stem))
        print(json.dumps({"status": result.status.value, "document_id": result.document_id, "files": files},
                         ensure_ascii=False))
    else:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return EXIT_CODES[result.status]


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
