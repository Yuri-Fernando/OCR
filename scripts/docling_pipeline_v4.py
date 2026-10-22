"""
=============================================================================
Document Intelligence Pipeline (v4) — CLI sobre o pacote ocr_core
=============================================================================
Sucessor do docling_pipeline_v3.py (preservado, ver PAINEL_MESTRE §1).

O que muda em relação ao v3 (achados em docs/AUDIT_VERIFIED.md):
  - nenhum texto substituto: falha vira document_result.json FAILED com reason_code (A-01/A-02);
  - Markdown e chunks RAG só são gravados se o documento for utilizável; chunks ancorados
    em página/bbox/document_id (A-03);
  - --max-pages aplicado de fato (A-09); falha de tabela registrada (A-10);
  - versão medida do parser/motor na proveniência (A-11);
  - escrita atômica (tmp -> rename).

Engines: auto (PDF nativo via PyMuPDF + OCR Tesseract de páginas escaneadas; imagens via
Tesseract), pymupdf, tesseract, docling (layout profundo + TableFormer; modelos baixados no 1º uso).

Códigos de saída: 0 COMPLETED · 3 PARTIAL · 2 FAILED.
Uso: python scripts/docling_pipeline_v4.py documento.pdf --saida pasta [--engine docling] [--max-pages 10]
=============================================================================
"""
import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

from ocr_core import ExtractionConfig, extract  # noqa: E402
from ocr_core.config import ENGINES  # noqa: E402
from ocr_core.io import safe_name  # noqa: E402
from ocr_core.outputs import EXIT_CODES, write_outputs  # noqa: E402


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Document Intelligence CLI (v4, ocr_core)")
    p.add_argument("documento", help="PDF, imagem (PNG/JPG/TIFF/BMP/WEBP) ou DOCX/PPTX (engine docling)")
    p.add_argument("--saida", default="saida_docling", help="pasta de saída")
    p.add_argument("--engine", default="auto", choices=ENGINES)
    p.add_argument("--ocr", default=None, help="(compatibilidade v3) ignorado: o OCR é escolhido por --engine")
    p.add_argument("--lang", default="auto", help="idiomas Tesseract, ex.: por+eng (auto = por+eng se instalado)")
    p.add_argument("--max-pages", type=int, default=None)
    p.add_argument("--no-ocr", action="store_true", help="não fazer OCR de páginas sem camada de texto")
    a = p.parse_args(argv)

    cfg = ExtractionConfig(engine=a.engine, ocr_lang=a.lang, max_pages=a.max_pages, ocr_scanned_pages=not a.no_ocr)
    result = extract(a.documento, cfg)
    files = write_outputs(result, Path(a.saida), safe_name(Path(a.documento).stem))

    print(f"[{result.status.value}] {Path(a.documento).name} | parser={result.provenance.parser} "
          f"{result.provenance.parser_version} | páginas {result.quality.pages_processed}/{result.quality.pages_total}"
          f" | blocos={len(result.blocks)} tabelas={len(result.tables)}")
    for e in result.errors:
        print(f"  ! {e.reason_code} (pág. {e.page}): {e.message}")
    print(json.dumps(files, ensure_ascii=False))
    return EXIT_CODES[result.status]


if __name__ == "__main__":
    sys.exit(main())
