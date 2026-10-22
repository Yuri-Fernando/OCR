#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
central_cognitiva_v4.py — Central Cognitiva Local (v4.0)

Sucessor do central_cognitiva_v3.py (preservado, ver PAINEL_MESTRE §1). Mesma ideia — pasta
monitorada, roteamento por tipo, fila SQLite — com as correções de docs/AUDIT_VERIFIED.md:

  A-04  sucesso verificado pelo manifesto (document_result.json / saídas não vazias), não pelo exit code
  A-05  idempotência = sha256(conteúdo) + versão do pipeline + hash da configuração
  A-06  saída por job: <categoria>/<job_id>_<sha12>_<nome-seguro>, gravada em .tmp_<job> e renomeada
  A-07  eventos do watcher passam por debounce; índice único impede dois jobs do mesmo arquivo em andamento
  A-08  subprocesso com timeout, saída direto para arquivo de log (só o fim fica em memória)
  +     tentativas limitadas -> DEAD_LETTER; jobs PROCESSING órfãos (crash) recuperados por lease

Banco próprio (central_cognitiva_v4.sqlite) — não altera o banco da v3.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.insert(0, str(REPO_ROOT / "src"))

from central_cognitiva_v3 import AUDIO_EXTENSIONS, DOC_EXTENSIONS, LINK_EXTENSIONS, VIDEO_EXTENSIONS  # noqa: E402
from ocr_core import PIPELINE_VERSION as OCR_PIPELINE_VERSION  # noqa: E402
from ocr_core.io import safe_name  # noqa: E402
from ocr_core.outputs import RESULT_FILE  # noqa: E402

try:
    from manifest_to_diagram import ManifestToDiagramExporter
except ImportError:  # pragma: no cover
    ManifestToDiagramExporter = None

IN_FLIGHT = ("PENDING", "PROCESSING")
TERMINAL_OK = ("COMPLETED", "NEEDS_REVIEW")
LOG_NAME = "processamento.log"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# Execução de subprocesso (A-08)
# ---------------------------------------------------------------------------
@dataclass
class RunResult:
    returncode: int | None
    timed_out: bool
    duration: float
    tail: str


def run_subprocess(cmd: list[str], timeout: float, log_path: Path, tail_bytes: int = 4000) -> RunResult:
    """Executa sem shell; stdout+stderr vão para ``log_path``; mata o processo no timeout."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    timed_out = False
    with open(log_path, "wb") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            proc.kill()
            proc.wait()
    size = log_path.stat().st_size
    with open(log_path, "rb") as f:
        f.seek(max(0, size - tail_bytes))
        tail = f.read().decode("utf-8", errors="replace")[-tail_bytes:]
    return RunResult(None if timed_out else proc.returncode, timed_out, time.monotonic() - t0, tail)


# ---------------------------------------------------------------------------
# Debounce de eventos do watcher (A-07)
# ---------------------------------------------------------------------------
class Debouncer:
    """Agrupa rajadas de on_created/on_modified: o arquivo só sai depois de ``quiet_seconds`` sem eventos."""

    def __init__(self, quiet_seconds: float = 3.0, clock: Callable[[], float] = time.monotonic):
        self.quiet = quiet_seconds
        self.clock = clock
        self._last: dict[Path, float] = {}

    def touch(self, path: Path) -> None:
        self._last[Path(path)] = self.clock()

    def pop_due(self) -> list[Path]:
        now = self.clock()
        due = sorted(p for p, t in self._last.items() if now - t >= self.quiet)
        for p in due:
            del self._last[p]
        return due


# ---------------------------------------------------------------------------
# Fila / histórico (A-05, A-07, DLQ)
# ---------------------------------------------------------------------------
class JobStoreV4:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT NOT NULL,
                    filepath TEXT NOT NULL,
                    file_sha256 TEXT NOT NULL,
                    category TEXT NOT NULL,
                    pipeline_version TEXT NOT NULL,
                    config_hash TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    status TEXT NOT NULL,      -- PROCESSING, COMPLETED, NEEDS_REVIEW, FAILED, DEAD_LETTER
                    attempt INTEGER NOT NULL DEFAULT 1,
                    output_dir TEXT,
                    reason_code TEXT,
                    error_msg TEXT,
                    created_at TEXT NOT NULL,
                    started_at TEXT,
                    finished_at TEXT,
                    duration_sec REAL
                )""")
            c.execute("CREATE INDEX IF NOT EXISTS idx_key ON jobs(idempotency_key)")
            # No máximo um job em andamento por chave — vale também entre processos.
            c.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_inflight ON jobs(idempotency_key) "
                      "WHERE status IN ('PENDING','PROCESSING')")

    def _conn(self):
        return sqlite3.connect(self.db_path, timeout=30)

    def status_for(self, key: str, statuses) -> bool:
        marks = ",".join("?" * len(statuses))
        with self._conn() as c:
            row = c.execute(f"SELECT 1 FROM jobs WHERE idempotency_key=? AND status IN ({marks}) LIMIT 1",
                            (key, *statuses)).fetchone()
        return row is not None

    def failed_attempts(self, key: str) -> int:
        with self._conn() as c:
            return c.execute("SELECT count(*) FROM jobs WHERE idempotency_key=? AND status='FAILED'", (key,)).fetchone()[0]

    def claim(self, filename, filepath, sha, category, pipeline_version, config_hash, key) -> int | None:
        """Registra o job já como PROCESSING; devolve None se a mesma chave já está em andamento."""
        attempt = self.failed_attempts(key) + 1
        now = _now()
        try:
            with self._conn() as c:
                cur = c.execute(
                    "INSERT INTO jobs (filename, filepath, file_sha256, category, pipeline_version, config_hash,"
                    " idempotency_key, status, attempt, created_at, started_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (filename, filepath, sha, category, pipeline_version, config_hash, key, "PROCESSING", attempt, now, now))
                return cur.lastrowid
        except sqlite3.IntegrityError:
            return None

    def record_dead_letter(self, filename, filepath, sha, category, pipeline_version, config_hash, key) -> None:
        now = _now()
        with self._conn() as c:
            c.execute(
                "INSERT INTO jobs (filename, filepath, file_sha256, category, pipeline_version, config_hash,"
                " idempotency_key, status, attempt, reason_code, created_at, finished_at)"
                " VALUES (?,?,?,?,?,?,?,'DEAD_LETTER',?, 'MAX_ATTEMPTS', ?, ?)",
                (filename, filepath, sha, category, pipeline_version, config_hash, key,
                 self.failed_attempts(key), now, now))

    def finish(self, job_id: int, status: str, output_dir: str | None, reason_code: str | None,
               error_msg: str | None, duration: float) -> None:
        with self._conn() as c:
            c.execute("UPDATE jobs SET status=?, output_dir=?, reason_code=?, error_msg=?, finished_at=?, duration_sec=?"
                      " WHERE id=?", (status, output_dir, reason_code, error_msg, _now(), round(duration, 3), job_id))

    def recover_stale(self, lease_seconds: float) -> int:
        """Jobs PROCESSING mais antigos que o lease (processo morreu) viram FAILED/LEASE_EXPIRED."""
        cutoff = (datetime.now() - timedelta(seconds=lease_seconds)).isoformat(timespec="seconds")
        with self._conn() as c:
            cur = c.execute("UPDATE jobs SET status='FAILED', reason_code='LEASE_EXPIRED', finished_at=?"
                            " WHERE status IN ('PENDING','PROCESSING') AND started_at < ?", (_now(), cutoff))
            return cur.rowcount

    def summary(self) -> dict[str, int]:
        with self._conn() as c:
            return dict(c.execute("SELECT status, count(*) FROM jobs GROUP BY status").fetchall())


# ---------------------------------------------------------------------------
# Central
# ---------------------------------------------------------------------------
def detect_category(path: Path) -> tuple[str, str | None]:
    ext = path.suffix.lower()
    if ext in LINK_EXTENSIONS:
        try:
            first = (path.read_text(encoding="utf-8").strip().splitlines() or [""])[0].strip()
        except (OSError, UnicodeDecodeError):
            return "unknown", None
        if first.startswith(("http://", "https://")):
            return "web_url", first
        return "unknown", None
    if ext in AUDIO_EXTENSIONS or ext in VIDEO_EXTENSIONS:
        return "audio_video", None
    if ext in DOC_EXTENSIONS:
        return "document", None
    return "unknown", None


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 16):
            h.update(chunk)
    return h.hexdigest()


class CentralCognitivaV4:
    def __init__(self, watch_dir, out_dir, *, whisper_model: str = "medium", doc_engine: str = "auto",
                 doc_max_pages: int | None = None, force: bool = False, job_timeout: float = 3600.0,
                 max_attempts: int = 3, lease_seconds: float = 4 * 3600, stability_checks: int = 2,
                 stability_interval: float = 1.0, stability_timeout: float = 60.0,
                 doc_script: Path | None = None, media_script: Path | None = None):
        self.watch_dir = Path(watch_dir).resolve()
        self.out_dir = Path(out_dir).resolve()
        self.watch_dir.mkdir(parents=True, exist_ok=True)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.whisper_model = whisper_model
        self.doc_engine = doc_engine
        self.doc_max_pages = doc_max_pages
        self.force = force
        self.job_timeout = job_timeout
        self.max_attempts = max_attempts
        self.lease_seconds = lease_seconds
        self.stability_checks = stability_checks
        self.stability_interval = stability_interval
        self.stability_timeout = stability_timeout
        self.doc_script = Path(doc_script or SCRIPTS_DIR / "docling_pipeline_v4.py")
        self.media_script = Path(media_script or SCRIPTS_DIR / "extrator_multimodal_v3.py")
        self.store = JobStoreV4(self.out_dir / "central_cognitiva_v4.sqlite")

    # -- estabilidade do arquivo (cópia/download terminado) --
    def is_stable(self, path: Path) -> bool:
        deadline = time.monotonic() + self.stability_timeout
        prev, equal = None, 0
        while time.monotonic() <= deadline:
            try:
                st = path.stat()
                with open(path, "rb"):
                    pass
                cur = (st.st_size, st.st_mtime_ns)
            except OSError:
                cur, equal = None, 0
            if cur is not None and cur == prev and cur[0] > 0:
                equal += 1
                if equal >= self.stability_checks:
                    return True
            else:
                equal = 0
            prev = cur
            time.sleep(self.stability_interval)
        return False

    def _pipeline(self, category: str) -> tuple[str, str]:
        if category == "document":
            cfg = {"engine": self.doc_engine, "max_pages": self.doc_max_pages}
            version = f"central-v4/document/{OCR_PIPELINE_VERSION}/{self.doc_script.name}"
        else:
            cfg = {"whisper_model": self.whisper_model}
            version = f"central-v4/{category}/{self.media_script.name}"
        cfg_hash = hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()
        return version, cfg_hash

    def process_file(self, path: Path) -> str:
        path = Path(path)
        category, url = detect_category(path)
        if category == "unknown":
            return "IGNORED"
        if not self.is_stable(path):
            print(f"⚠️ Arquivo ocupado/incompleto, tentará depois: {path.name}")
            return "UNSTABLE"

        sha = _sha256(path)
        version, cfg_hash = self._pipeline(category)
        key = hashlib.sha256(f"local|{sha}|{version}|{cfg_hash}".encode()).hexdigest()
        meta = (path.name, str(path), sha, category, version, cfg_hash, key)

        if not self.force and self.store.status_for(key, TERMINAL_OK):
            print(f"⏭️ Já processado com este pipeline/config: {path.name}")
            return "SKIPPED"
        if self.store.status_for(key, ("DEAD_LETTER",)):
            return "DEAD_LETTER"
        if self.store.failed_attempts(key) >= self.max_attempts:
            self.store.record_dead_letter(*meta)
            print(f"☠️ {path.name}: {self.max_attempts} falhas — movido para DEAD_LETTER")
            return "DEAD_LETTER"

        job_id = self.store.claim(*meta)
        if job_id is None:
            return "BUSY"

        final_dir = self.out_dir / category / f"{job_id:06d}_{sha[:12]}_{safe_name(path.stem)}"
        tmp_dir = self.out_dir / category / f".tmp_{job_id:06d}"
        shutil.rmtree(tmp_dir, ignore_errors=True)
        tmp_dir.mkdir(parents=True)
        print(f"🚀 Job #{job_id} {category} {path.name} (sha {sha[:12]})")

        t0 = time.monotonic()
        try:
            if category == "document":
                status, reason, msg = self._run_document(path, tmp_dir)
            else:
                status, reason, msg = self._run_media(url or str(path), tmp_dir)
        except Exception as exc:  # erro da própria Central: registrado, nunca engolido
            status, reason, msg = "FAILED", "CENTRAL_ERROR", repr(exc)

        if final_dir.exists():
            shutil.rmtree(final_dir)
        os.replace(tmp_dir, final_dir)
        self.store.finish(job_id, status, str(final_dir), reason, msg, time.monotonic() - t0)
        icon = {"COMPLETED": "✅", "NEEDS_REVIEW": "🟡"}.get(status, "❌")
        print(f"{icon} Job #{job_id} {status}{' / ' + reason if reason else ''} -> {final_dir}")
        return status

    def _run_document(self, path: Path, out: Path) -> tuple[str, str | None, str | None]:
        cmd = [sys.executable, str(self.doc_script), str(path), "--saida", str(out), "--engine", self.doc_engine]
        if self.doc_max_pages:
            cmd += ["--max-pages", str(self.doc_max_pages)]
        run = run_subprocess(cmd, self.job_timeout, out / LOG_NAME)
        if run.timed_out:
            return "FAILED", "TIMEOUT", f"excedeu {self.job_timeout}s"
        manifest = out / RESULT_FILE
        if not manifest.is_file():
            return "FAILED", "NO_RESULT_MANIFEST", run.tail[-1000:]
        try:
            res = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return "FAILED", "INVALID_RESULT_MANIFEST", str(exc)
        codes = ",".join(sorted({e.get("reason_code", "?") for e in res.get("errors", [])})) or None
        self._export_diagrams(out, path.stem)
        if res.get("status") == "COMPLETED":
            return "COMPLETED", None, None
        if res.get("status") == "PARTIAL":
            return "NEEDS_REVIEW", codes, "documento parcial: revisar páginas com falha"
        return "FAILED", codes or "UNKNOWN", f"exit={run.returncode}"

    def _run_media(self, source: str, out: Path) -> tuple[str, str | None, str | None]:
        cmd = [sys.executable, str(self.media_script), source, "--saida", str(out), "--modelo", self.whisper_model]
        run = run_subprocess(cmd, self.job_timeout, out / LOG_NAME)
        if run.timed_out:
            return "FAILED", "TIMEOUT", f"excedeu {self.job_timeout}s"
        if run.returncode != 0:
            return "FAILED", "PROCESS_EXIT", f"exit={run.returncode}: {run.tail[-1000:]}"
        produced = [p for p in out.rglob("*") if p.is_file() and p.name != LOG_NAME and p.stat().st_size > 0]
        if not produced:
            return "FAILED", "NO_OUTPUT", "exit 0, mas nenhuma saída não vazia"
        return "COMPLETED", None, None

    def _export_diagrams(self, out: Path, stem: str) -> None:
        """Mantém o comportamento da v3 quando um manifesto estrutural OCR5 estiver presente."""
        manifest = out / "replication_manifest.json"
        if manifest.exists() and ManifestToDiagramExporter:
            ManifestToDiagramExporter.from_file(manifest).export_all(out / "diagramas_editaveis", base_name=stem)

    # -- laços --
    def process_all_pending(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for f in sorted((p for p in self.watch_dir.iterdir() if p.is_file()), key=lambda x: x.stat().st_mtime):
            s = self.process_file(f)
            counts[s] = counts.get(s, 0) + 1
        return counts

    def start_watch_loop(self, poll_interval: float = 1.0, quiet_seconds: float = 3.0) -> None:
        recovered = self.store.recover_stale(self.lease_seconds)
        if recovered:
            print(f"♻️ {recovered} job(s) órfão(s) marcados LEASE_EXPIRED")
        self.process_all_pending()
        deb = Debouncer(quiet_seconds)
        observer = None
        try:
            from watchdog.events import FileSystemEventHandler
            from watchdog.observers import Observer

            class Handler(FileSystemEventHandler):
                def on_created(self, e):
                    if not e.is_directory:
                        deb.touch(Path(e.src_path))

                on_modified = on_created

                def on_moved(self, e):
                    if not e.is_directory:
                        deb.touch(Path(e.dest_path))

            observer = Observer()
            observer.schedule(Handler(), str(self.watch_dir), recursive=False)
            observer.start()
            print("👁️ Watchdog ativo (eventos com debounce)")
        except ImportError:
            print("👁️ Watchdog ausente: polling por assinatura (tamanho, mtime)")
        seen: dict[Path, tuple[int, int]] = {}
        try:
            while True:
                if observer is None:
                    for p in self.watch_dir.iterdir():
                        if p.is_file():
                            sig = (p.stat().st_size, p.stat().st_mtime_ns)
                            if seen.get(p) != sig:
                                seen[p] = sig
                                deb.touch(p)
                for p in deb.pop_due():  # um job por vez: sem concorrência no mesmo arquivo
                    if p.exists():
                        self.process_file(p)
                time.sleep(poll_interval)
        except KeyboardInterrupt:
            pass
        finally:
            if observer is not None:
                observer.stop()
                observer.join()
        print("🛑 Central Cognitiva v4 encerrada.")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Central Cognitiva Local (v4.0)")
    p.add_argument("--watch-dir", default="./central_entrada")
    p.add_argument("--out-dir", default="./central_saida")
    p.add_argument("--modelo", default="medium", choices=["tiny", "small", "medium", "large-v3"])
    p.add_argument("--doc-engine", default="auto", choices=["auto", "pymupdf", "tesseract", "docling"])
    p.add_argument("--doc-max-pages", type=int)
    p.add_argument("--timeout", type=float, default=3600.0, help="timeout por job (s)")
    p.add_argument("--max-attempts", type=int, default=3)
    p.add_argument("--run-once", action="store_true")
    p.add_argument("--force", action="store_true")
    a = p.parse_args(argv)
    c = CentralCognitivaV4(a.watch_dir, a.out_dir, whisper_model=a.modelo, doc_engine=a.doc_engine,
                           doc_max_pages=a.doc_max_pages, force=a.force, job_timeout=a.timeout,
                           max_attempts=a.max_attempts)
    if a.run_once:
        c.store.recover_stale(c.lease_seconds)
        print(f"🏁 {c.process_all_pending()} | banco: {c.store.summary()}")
    else:
        c.start_watch_loop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
