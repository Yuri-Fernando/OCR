"""
Testes da Central Cognitiva v4 (a v3 permanece intacta em scripts/central_cognitiva_v3.py).

Cobrem A-04 (sucesso verificado pelo manifesto, não pelo exit code), A-05 (idempotência com
versão/config), A-06 (sem colisão por stem), A-07 (debounce e trava de job em andamento) e
A-08 (timeout e log em arquivo sem acumular stdout em memória).
Os "processadores" são scripts falsos gerados no teste — nada de GPU, Whisper ou Docling aqui.
"""
import json
import shutil
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "src"))

from central_cognitiva_v4 import (  # noqa: E402
    CentralCognitivaV4,
    Debouncer,
    JobStoreV4,
    run_subprocess,
)

FAKE_DOC = """
import json, sys
from pathlib import Path
args = sys.argv[1:]
out = Path(args[args.index('--saida') + 1])
out.mkdir(parents=True, exist_ok=True)
status = {status!r}
if status != 'NO_MANIFEST':
    (out / 'document_result.json').write_text(json.dumps({{'status': status, 'errors': [{{'reason_code': 'X'}}] if status != 'COMPLETED' else []}}))
sys.exit({exit_code})
"""


def _fake_script(tmp: Path, name: str, body: str) -> Path:
    p = tmp / name
    p.write_text(body, encoding="utf-8")
    return p


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="central_v4_"))
        self.watch = self.tmp / "entrada"
        self.out = self.tmp / "saida"
        self.watch.mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def central(self, status="COMPLETED", exit_code=0, **kw):
        doc = _fake_script(self.tmp, f"fake_doc_{status}_{exit_code}.py", FAKE_DOC.format(status=status, exit_code=exit_code))
        kw.setdefault("stability_checks", 1)
        kw.setdefault("stability_interval", 0.0)
        return CentralCognitivaV4(self.watch, self.out, doc_script=doc, **kw)

    def drop(self, name="a.pdf", content=b"%PDF-1.4 conteudo"):
        p = self.watch / name
        p.write_bytes(content)
        return p

    def rows(self, central):
        with sqlite3.connect(central.store.db_path) as c:
            c.row_factory = sqlite3.Row
            return [dict(r) for r in c.execute("SELECT * FROM jobs ORDER BY id")]


class TestVerification(Base):
    def test_exit_zero_with_failed_manifest_is_failed(self):  # A-04
        c = self.central(status="FAILED", exit_code=0)
        self.assertEqual(c.process_file(self.drop()), "FAILED")
        self.assertEqual(self.rows(c)[0]["reason_code"], "X")

    def test_partial_manifest_needs_review(self):
        c = self.central(status="PARTIAL", exit_code=3)
        self.assertEqual(c.process_file(self.drop()), "NEEDS_REVIEW")

    def test_missing_manifest_is_failed(self):
        c = self.central(status="NO_MANIFEST", exit_code=0)
        self.assertEqual(c.process_file(self.drop()), "FAILED")
        self.assertEqual(self.rows(c)[0]["reason_code"], "NO_RESULT_MANIFEST")

    def test_completed(self):
        c = self.central()
        self.assertEqual(c.process_file(self.drop()), "COMPLETED")


class TestIdempotency(Base):
    def test_same_content_skipped(self):  # A-05
        c = self.central()
        f = self.drop()
        self.assertEqual(c.process_file(f), "COMPLETED")
        self.assertEqual(c.process_file(f), "SKIPPED")
        self.assertEqual(len(self.rows(c)), 1)

    def test_config_change_reprocesses(self):
        c1 = self.central(doc_engine="auto")
        f = self.drop()
        c1.process_file(f)
        c2 = self.central(doc_engine="docling")
        self.assertEqual(c2.process_file(f), "COMPLETED")
        keys = {r["idempotency_key"] for r in self.rows(c2)}
        self.assertEqual(len(keys), 2)

    def test_inflight_claim_is_exclusive(self):  # A-07
        store = JobStoreV4(self.tmp / "j.sqlite")
        a = store.claim("f", "/f", "s" * 64, "document", "p", "c", "k" * 64)
        b = store.claim("f", "/f", "s" * 64, "document", "p", "c", "k" * 64)
        self.assertIsNotNone(a)
        self.assertIsNone(b)

    def test_dead_letter_after_max_attempts(self):
        c = self.central(status="FAILED", exit_code=2, max_attempts=2)
        f = self.drop()
        self.assertEqual(c.process_file(f), "FAILED")
        self.assertEqual(c.process_file(f), "FAILED")
        self.assertEqual(c.process_file(f), "DEAD_LETTER")

    def test_stale_processing_lease_recovered(self):
        store = JobStoreV4(self.tmp / "j.sqlite")
        jid = store.claim("f", "/f", "s" * 64, "document", "p", "c", "k" * 64)
        with sqlite3.connect(store.db_path) as conn:
            conn.execute("UPDATE jobs SET started_at='2000-01-01T00:00:00' WHERE id=?", (jid,))
        self.assertEqual(store.recover_stale(lease_seconds=60), 1)
        self.assertIsNotNone(store.claim("f", "/f", "s" * 64, "document", "p", "c", "k" * 64))


class TestOutputs(Base):
    def test_same_stem_different_files_do_not_collide(self):  # A-06
        c = self.central()
        (self.watch / "x").mkdir()
        a = self.drop("relatorio.pdf", b"%PDF-1.4 A")
        b = self.watch / "x" / "relatorio.pdf"
        b.write_bytes(b"%PDF-1.4 B")
        c.process_file(a)
        c.process_file(b)
        dirs = {r["output_dir"] for r in self.rows(c)}
        self.assertEqual(len(dirs), 2)
        for d in dirs:
            self.assertTrue((Path(d) / "document_result.json").is_file())
        self.assertFalse(list((self.out / "document").glob(".tmp_*")))

    def test_unknown_extension_ignored(self):
        c = self.central()
        self.assertEqual(c.process_file(self.drop("x.exe", b"MZ")), "IGNORED")


class TestRunner(Base):
    def test_timeout_kills_process(self):  # A-08
        s = _fake_script(self.tmp, "sleep.py", "import time; time.sleep(30)")
        t0 = time.monotonic()
        r = run_subprocess([sys.executable, str(s)], timeout=1.5, log_path=self.tmp / "log.txt")
        self.assertTrue(r.timed_out)
        self.assertLess(time.monotonic() - t0, 15)

    def test_large_output_goes_to_log_not_memory(self):
        s = _fake_script(self.tmp, "big.py", "import sys\nfor _ in range(50000): sys.stdout.write('x'*100+'\\n')")
        log = self.tmp / "big.log"
        r = run_subprocess([sys.executable, str(s)], timeout=60, log_path=log, tail_bytes=2000)
        self.assertEqual(r.returncode, 0)
        self.assertGreater(log.stat().st_size, 4_000_000)
        self.assertLessEqual(len(r.tail), 2000)

    def test_document_timeout_marks_failed(self):
        slow = _fake_script(self.tmp, "slow_doc.py", "import time; time.sleep(30)")
        c = CentralCognitivaV4(self.watch, self.out, doc_script=slow, job_timeout=1.5,
                               stability_checks=1, stability_interval=0.0)
        self.assertEqual(c.process_file(self.drop()), "FAILED")
        self.assertEqual(self.rows(c)[0]["reason_code"], "TIMEOUT")


class TestDebouncer(unittest.TestCase):
    def test_burst_of_events_yields_single_due(self):  # A-07
        now = [0.0]
        d = Debouncer(quiet_seconds=2.0, clock=lambda: now[0])
        for t in (0.0, 0.3, 0.6, 1.0):
            now[0] = t
            d.touch(Path("a.pdf"))
        now[0] = 2.5
        self.assertEqual(d.pop_due(), [])
        now[0] = 3.1
        self.assertEqual(d.pop_due(), [Path("a.pdf")])
        self.assertEqual(d.pop_due(), [])


if __name__ == "__main__":
    unittest.main()
