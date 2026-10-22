"""
Testes do pacote ocr_core (motor documental reutilizável).

Cobrem os achados da auditoria (docs/AUDIT_VERIFIED.md):
  A-01  nenhum fallback fabrica texto; formato não suportado -> FAILED/UNSUPPORTED_FORMAT
  A-02  falha do OCR vira erro tipado por página, nunca texto vazio "bem-sucedido"
  A-03  chunks com página, bbox, document_id e seção; documento FAILED não é indexável
  A-05  chave de idempotência muda com versão do pipeline e com a configuração
  A-09  max_pages aplicado de fato (truncated + pages_processed)
  A-11  versão medida do parser registrada na proveniência

Fixtures são geradas em diretório temporário (PyMuPDF / Pillow); nenhum binário versionado.
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

import ocr_core  # noqa: E402
from ocr_core import ExtractionConfig, Status, extract  # noqa: E402
from ocr_core.chunking import NotIndexableError, chunks_for_index  # noqa: E402
from ocr_core.provenance import idempotency_key  # noqa: E402
from ocr_core.schema import document_result_schema  # noqa: E402


def _make_pdf(path: Path, pages: list[str]) -> None:
    import fitz

    doc = fitz.open()
    for text in pages:
        page = doc.new_page(width=595, height=842)
        if text:
            page.insert_text((72, 100), text, fontsize=14)
    doc.save(str(path))
    doc.close()


def _make_text_image(path: Path, text: str) -> None:
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (900, 160), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 48)
    except OSError:
        font = ImageFont.load_default()
    draw.text((20, 50), text, fill="black", font=font)
    img.save(path)


def _tesseract_available() -> bool:
    from ocr_core.adapters.tesseract_adapter import resolve_tesseract_cmd

    return resolve_tesseract_cmd() is not None


class TestRouting(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ocr_core_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_unsupported_format_fails_without_fabricated_text(self):
        f = self.tmp / "relatorio.xyz"
        f.write_bytes(b"conteudo qualquer")
        r = extract(f)
        self.assertEqual(r.status, Status.FAILED)
        self.assertFalse(r.is_usable)
        self.assertEqual(r.errors[0].reason_code, "UNSUPPORTED_FORMAT")
        self.assertEqual(r.blocks, [])
        dump = json.dumps(r.to_dict(), ensure_ascii=False)
        self.assertNotIn("Processamento de", dump)
        self.assertNotIn("Extracao do documento", dump)

    def test_missing_file_is_failed_not_exception(self):
        r = extract(self.tmp / "nao_existe.pdf")
        self.assertEqual(r.status, Status.FAILED)
        self.assertEqual(r.errors[0].reason_code, "INPUT_NOT_FOUND")

    def test_corrupt_pdf_is_failed(self):
        f = self.tmp / "quebrado.pdf"
        f.write_bytes(b"%PDF-1.7\nlixo sem xref nem objetos")
        r = extract(f)
        self.assertEqual(r.status, Status.FAILED)
        self.assertEqual(r.errors[0].reason_code, "CORRUPT_INPUT")
        self.assertEqual(r.blocks, [])

    def test_extension_lies_content_is_sniffed(self):
        # PDF salvo com extensão .png: o roteador confia no conteúdo (magic bytes), não no nome.
        f = self.tmp / "disfarcado.png"
        _make_pdf(f, ["Conteudo PDF real"])
        r = extract(f)
        self.assertEqual(r.provenance.detected_format, "pdf")
        self.assertEqual(r.status, Status.COMPLETED)

    def test_missing_dependency_is_typed_error(self):
        f = self.tmp / "doc.pdf"
        _make_pdf(f, ["Ola"])
        r = extract(f, ExtractionConfig(engine="engine_inexistente"))
        self.assertEqual(r.status, Status.FAILED)
        self.assertEqual(r.errors[0].reason_code, "INVALID_CONFIG")


class TestPdfNative(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ocr_core_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_native_pdf_blocks_have_page_bbox_and_evidence(self):
        f = self.tmp / "desenho.pdf"
        _make_pdf(f, ["DEMO-001 REV A", "Material: aco 1020"])
        r = extract(f)
        self.assertEqual(r.status, Status.COMPLETED)
        self.assertTrue(r.is_usable)
        self.assertEqual(len(r.pages), 2)
        texts = " ".join(b.text for b in r.blocks)
        self.assertIn("DEMO-001", texts)
        self.assertIn("aco 1020", texts)
        for b in r.blocks:
            self.assertIn(b.page, (1, 2))
            self.assertEqual(len(b.bbox), 4)
            self.assertEqual(b.bbox_unit, "pt")
            self.assertEqual(b.evidence.method, "native_text")
            self.assertTrue(b.evidence.anchor.startswith(f"pdf:page:{b.page}:block:"))

    def test_max_pages_is_applied(self):
        f = self.tmp / "longo.pdf"
        _make_pdf(f, [f"pagina {i}" for i in range(1, 6)])
        r = extract(f, ExtractionConfig(max_pages=2))
        self.assertEqual(r.quality.pages_total, 5)
        self.assertEqual(r.quality.pages_processed, 2)
        self.assertTrue(r.quality.truncated)
        self.assertEqual({b.page for b in r.blocks}, {1, 2})

    def test_blank_page_without_ocr_is_partial_with_page_error(self):
        f = self.tmp / "misto.pdf"
        _make_pdf(f, ["texto nativo", ""])  # página 2 sem camada de texto
        r = extract(f, ExtractionConfig(ocr_scanned_pages=False))
        self.assertEqual(r.status, Status.PARTIAL)
        self.assertTrue(r.is_usable)
        page_errors = [e for e in r.errors if e.page == 2]
        self.assertEqual(page_errors[0].reason_code, "NO_TEXT_LAYER")
        self.assertEqual(r.pages[1].status, "FAILED")

    def test_provenance_records_measured_versions(self):
        import fitz

        f = self.tmp / "v.pdf"
        _make_pdf(f, ["x"])
        r = extract(f)
        p = r.provenance
        self.assertEqual(p.parser, "pymupdf")
        self.assertEqual(p.parser_version, fitz.VersionBind)
        self.assertEqual(p.package_version, ocr_core.__version__)
        self.assertEqual(len(p.file_sha256), 64)
        self.assertEqual(len(p.config_hash), 64)


class TestIdempotencyAndSchema(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ocr_core_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_key_changes_with_pipeline_version_and_config(self):
        sha = "a" * 64
        k1 = idempotency_key(sha, "p1", ExtractionConfig().config_hash())
        self.assertEqual(k1, idempotency_key(sha, "p1", ExtractionConfig().config_hash()))
        self.assertNotEqual(k1, idempotency_key(sha, "p2", ExtractionConfig().config_hash()))
        self.assertNotEqual(k1, idempotency_key(sha, "p1", ExtractionConfig(max_pages=3).config_hash()))
        self.assertNotEqual(k1, idempotency_key(sha, "p1", ExtractionConfig().config_hash(), tenant_id="outro"))

    def test_same_input_same_document_id(self):
        f = self.tmp / "a.pdf"
        _make_pdf(f, ["igual"])
        self.assertEqual(extract(f).document_id, extract(f).document_id)
        self.assertNotEqual(extract(f).document_id, extract(f, ExtractionConfig(max_pages=1, ocr_lang="eng")).document_id)

    def test_result_validates_against_exported_schema(self):
        import jsonschema

        f = self.tmp / "s.pdf"
        _make_pdf(f, ["schema"])
        bad = self.tmp / "s.xyz"
        bad.write_bytes(b"x")
        schema = document_result_schema()
        for r in (extract(f), extract(bad)):
            jsonschema.validate(r.to_dict(), schema)

    def test_exported_schema_file_in_sync(self):
        exported = json.loads((REPO_ROOT / "schemas" / "document_result.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(exported, document_result_schema())


class TestChunking(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ocr_core_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_failed_document_is_not_indexable(self):
        f = self.tmp / "x.xyz"
        f.write_bytes(b"x")
        with self.assertRaises(NotIndexableError):
            chunks_for_index(extract(f))

    def test_chunks_are_grounded(self):
        f = self.tmp / "g.pdf"
        _make_pdf(f, ["Titulo da peca", "Notas gerais"])
        r = extract(f)
        chunks = chunks_for_index(r)
        self.assertTrue(chunks)
        for c in chunks:
            self.assertEqual(c["document_id"], r.document_id)
            self.assertEqual(c["file_sha256"], r.provenance.file_sha256)
            self.assertTrue(c["anchors"])
            self.assertTrue(c["pages"])

    def test_partial_document_only_indexes_usable_pages(self):
        f = self.tmp / "p.pdf"
        _make_pdf(f, ["boa", ""])
        r = extract(f, ExtractionConfig(ocr_scanned_pages=False))
        chunks = chunks_for_index(r)
        self.assertTrue(all(c["pages"] == [1] for c in chunks))


class TestImageOcr(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ocr_core_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_ocr_engine_missing_binary_is_typed_failure(self):
        f = self.tmp / "img.png"
        _make_text_image(f, "PART SUP-001")
        r = extract(f, ExtractionConfig(tesseract_cmd=str(self.tmp / "nao_existe" / "tesseract.exe")))
        self.assertEqual(r.status, Status.FAILED)
        self.assertEqual(r.errors[0].reason_code, "MISSING_DEPENDENCY")
        self.assertEqual(r.errors[0].page, None)
        self.assertEqual(r.blocks, [])

    @unittest.skipUnless(_tesseract_available(), "Tesseract não instalado")
    def test_image_ocr_returns_lines_with_bbox_and_confidence(self):
        f = self.tmp / "img.png"
        _make_text_image(f, "PART SUP-001")
        r = extract(f, ExtractionConfig(ocr_lang="eng"))
        self.assertEqual(r.status, Status.COMPLETED)
        text = " ".join(b.text for b in r.blocks)
        self.assertIn("SUP-001", text)
        for b in r.blocks:
            self.assertEqual(b.bbox_unit, "px")
            self.assertEqual(b.evidence.method, "ocr")
            self.assertIsNotNone(b.evidence.confidence)

    @unittest.skipUnless(_tesseract_available(), "Tesseract não instalado")
    def test_blank_image_is_failed_no_text(self):
        from PIL import Image

        f = self.tmp / "branco.png"
        Image.new("RGB", (300, 120), "white").save(f)
        r = extract(f, ExtractionConfig(ocr_lang="eng"))
        self.assertEqual(r.status, Status.FAILED)
        self.assertEqual(r.errors[0].reason_code, "NO_TEXT_FOUND")


if __name__ == "__main__":
    unittest.main()
