"""
Testes do CLI scripts/docling_pipeline_v4.py (sucessor do v3, que fica preservado).

A-01: formato não suportado -> exit 2, document_result.json FAILED, nenhum Markdown/chunk com texto inventado.
Docling real (modelos de layout) só roda com OCR_RUN_DOCLING=1 — download/GPU fora do CI.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "docling_pipeline_v4.py"


def _make_pdf(path: Path, pages):
    import fitz

    doc = fitz.open()
    for text in pages:
        doc.new_page().insert_text((72, 100), text, fontsize=14)
    doc.save(str(path))
    doc.close()


class TestPipelineV4(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="docling_v4_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True,
                              encoding="utf-8", timeout=600)

    def test_pdf_native_ok(self):
        f = self.tmp / "relatorio.pdf"
        _make_pdf(f, ["Relatorio tecnico", "Conclusao"])
        out = self.tmp / "out"
        r = self.run_cli(f, "--saida", out, "--engine", "auto")
        self.assertEqual(r.returncode, 0, r.stderr)
        res = json.loads((out / "document_result.json").read_text(encoding="utf-8"))
        self.assertEqual(res["status"], "COMPLETED")
        self.assertTrue((out / "relatorio_estruturado.md").is_file())
        chunks = json.loads((out / "relatorio_chunks_rag.json").read_text(encoding="utf-8"))
        self.assertTrue(all(c["anchors"] for c in chunks))

    def test_unsupported_never_fabricates(self):
        f = self.tmp / "planilha.xyz"
        f.write_bytes(b"dados")
        out = self.tmp / "out"
        r = self.run_cli(f, "--saida", out)
        self.assertEqual(r.returncode, 2)
        res = json.loads((out / "document_result.json").read_text(encoding="utf-8"))
        self.assertEqual(res["status"], "FAILED")
        self.assertEqual(res["errors"][0]["reason_code"], "UNSUPPORTED_FORMAT")
        self.assertFalse(list(out.glob("*_chunks_rag.json")))
        self.assertFalse(list(out.glob("*_estruturado.md")))

    def test_max_pages_flag(self):
        f = self.tmp / "longo.pdf"
        _make_pdf(f, ["a", "b", "c"])
        out = self.tmp / "out"
        self.run_cli(f, "--saida", out, "--max-pages", "1")
        res = json.loads((out / "document_result.json").read_text(encoding="utf-8"))
        self.assertEqual(res["quality"]["pages_processed"], 1)
        self.assertTrue(res["quality"]["truncated"])

    @unittest.skipUnless(os.environ.get("OCR_RUN_DOCLING") == "1", "Docling real: defina OCR_RUN_DOCLING=1")
    def test_docling_engine_real(self):
        f = self.tmp / "doc.pdf"
        _make_pdf(f, ["Documento para Docling"])
        out = self.tmp / "out"
        r = self.run_cli(f, "--saida", out, "--engine", "docling", "--max-pages", "1")
        res = json.loads((out / "document_result.json").read_text(encoding="utf-8"))
        self.assertIn(res["status"], ("COMPLETED", "PARTIAL"), r.stderr[-2000:])
        self.assertEqual(res["provenance"]["parser"], "docling")


if __name__ == "__main__":
    unittest.main()
