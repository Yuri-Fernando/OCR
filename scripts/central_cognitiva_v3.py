#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
central_cognitiva_v3.py — Central Cognitiva Local com Folder Watcher (v3.0)

Monitora uma pasta de entrada (`central_entrada/`) e processa automaticamente qualquer
arquivo multimídia ou documental adicionado:
- Áudios e Vídeos Locais (MP4, MKV, MP3, WAV, etc.) -> extrator_multimodal_v3 (GPU RTX 3060 Ti)
- Links da Web / YouTube (.url, .txt com links) -> streaming direto de áudio via yt-dlp
- Documentos e Imagens (PDF, DOCX, PPTX, PNG, JPG) -> IBM Docling v2 + OCR5 + Diagramas (.drawio/.mmd/.bpmn)
- Fila com SQLite, debounce para evitar leitura de arquivo incompleto e execução resiliente
"""

import os
import sys
import time
import json
import shutil
import hashlib
import sqlite3
import argparse
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

# Importar exportador de diagramas
try:
    from manifest_to_diagram import ManifestToDiagramExporter
except ImportError:
    ManifestToDiagramExporter = None

DOC_EXTENSIONS = {".pdf", ".docx", ".pptx", ".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".webp"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".wma"}
VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".m4v"}
LINK_EXTENSIONS = {".url", ".txt", ".link"}


class DatabaseManager:
    """Gerencia fila, histórico e auditoria de jobs em SQLite."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT NOT NULL,
                    filepath TEXT NOT NULL,
                    file_hash TEXT NOT NULL,
                    category TEXT NOT NULL,
                    status TEXT NOT NULL, -- PENDING, PROCESSING, COMPLETED, FAILED, SKIPPED
                    output_dir TEXT,
                    created_at TEXT NOT NULL,
                    started_at TEXT,
                    finished_at TEXT,
                    duration_sec REAL,
                    error_msg TEXT
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_hash ON jobs(file_hash)")
            conn.commit()

    def is_already_completed(self, file_hash: str) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM jobs WHERE file_hash = ? AND status = 'COMPLETED'", (file_hash,))
            return cursor.fetchone() is not None

    def register_job(self, filename: str, filepath: str, file_hash: str, category: str) -> int:
        now = datetime.now().isoformat()
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO jobs (filename, filepath, file_hash, category, status, created_at)
                VALUES (?, ?, ?, ?, 'PENDING', ?)
            """, (filename, filepath, file_hash, category, now))
            conn.commit()
            return cursor.lastrowid

    def update_job_status(self, job_id: int, status: str, output_dir: Optional[str] = None, error_msg: Optional[str] = None, duration: Optional[float] = None):
        now = datetime.now().isoformat()
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            if status == "PROCESSING":
                cursor.execute("UPDATE jobs SET status = ?, started_at = ? WHERE id = ?", (status, now, job_id))
            elif status in ("COMPLETED", "FAILED", "SKIPPED"):
                cursor.execute("""
                    UPDATE jobs
                    SET status = ?, finished_at = ?, output_dir = ?, error_msg = ?, duration_sec = ?
                    WHERE id = ?
                """, (status, now, output_dir, error_msg, duration, job_id))
            conn.commit()

    def get_summary_stats(self) -> Dict[str, int]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT status, count(*) FROM jobs GROUP BY status")
            counts = dict(cursor.fetchall())
            return {
                "total": sum(counts.values()),
                "completed": counts.get("COMPLETED", 0),
                "failed": counts.get("FAILED", 0),
                "processing": counts.get("PROCESSING", 0),
                "pending": counts.get("PENDING", 0),
            }


class CentralCognitiva:
    """
    Central Cognitiva Local de Processamento Multimodal e Documental.
    """

    def __init__(self, watch_dir: str | Path, out_dir: str | Path, whisper_model: str = "medium", force: bool = False):
        self.watch_dir = Path(watch_dir).resolve()
        self.out_dir = Path(out_dir).resolve()
        self.whisper_model = whisper_model
        self.force = force

        self.watch_dir.mkdir(parents=True, exist_ok=True)
        self.out_dir.mkdir(parents=True, exist_ok=True)

        self.db = DatabaseManager(self.out_dir / "central_cognitiva.sqlite")

    def _calc_hash(self, file_path: Path) -> str:
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
        return h.hexdigest()

    def _detect_category(self, file_path: Path) -> Tuple[str, Optional[str]]:
        ext = file_path.suffix.lower()
        if ext in LINK_EXTENSIONS:
            # Ler conteúdo para ver se é URL
            try:
                content = file_path.read_text(encoding="utf-8").strip()
                first_line = content.splitlines()[0].strip() if content else ""
                if first_line.startswith("http://") or first_line.startswith("https://"):
                    return "web_url", first_line
            except Exception:
                pass
            if ext in DOC_EXTENSIONS:
                return "document", None
            return "unknown", None

        if ext in AUDIO_EXTENSIONS or ext in VIDEO_EXTENSIONS:
            return "audio_video", None

        if ext in DOC_EXTENSIONS:
            return "document", None

        return "unknown", None

    def _wait_for_file_stable(self, file_path: Path, timeout: float = 30.0) -> bool:
        """Aguarda cópia/download do arquivo terminar antes de processar (debounce)."""
        start_time = time.time()
        last_size = -1
        while time.time() - start_time < timeout:
            try:
                curr_size = file_path.stat().st_size
                if curr_size == last_size and curr_size > 0:
                    return True
                last_size = curr_size
            except (FileNotFoundError, PermissionError):
                pass
            time.sleep(1.0)
        return False

    def process_file(self, file_path: Path) -> bool:
        """Roteia e executa o processamento do arquivo."""
        category, web_url = self._detect_category(file_path)
        if category == "unknown":
            return False

        if not self._wait_for_file_stable(file_path):
            print(f"⚠️ Aviso: Arquivo ocupado ou incompleto: {file_path.name}")
            return False

        file_hash = self._calc_hash(file_path)
        if not self.force and self.db.is_already_completed(file_hash):
            print(f"⏭️ Pulando (já processado anteriormente): {file_path.name}")
            return True

        job_id = self.db.register_job(file_path.name, str(file_path), file_hash, category)
        self.db.update_job_status(job_id, "PROCESSING")

        print(f"\n=======================================================")
        print(f"🚀 [Central Cognitiva] Processando #{job_id}: {file_path.name}")
        print(f"   Categoria: {category.upper()} | Hash: {file_hash[:12]}")
        print(f"=======================================================")

        t0 = time.time()
        job_out_dir = self.out_dir / category / file_path.stem
        job_out_dir.mkdir(parents=True, exist_ok=True)

        success = False
        error_msg = None

        try:
            if category == "web_url":
                success = self._process_web_url(web_url or file_path.read_text(encoding="utf-8").strip(), job_out_dir)
            elif category == "audio_video":
                success = self._process_audio_video(file_path, job_out_dir)
            elif category == "document":
                success = self._process_document(file_path, job_out_dir)

        except Exception as e:
            error_msg = str(e)
            print(f"❌ Erro na execução: {e}")
            success = False

        duration = time.time() - t0
        status = "COMPLETED" if success else "FAILED"
        self.db.update_job_status(job_id, status, str(job_out_dir), error_msg, duration)

        if success:
            print(f"✅ Concluído em {duration:.1f}s! Saídas salvas em: {job_out_dir}\n")
        else:
            print(f"❌ Falhou após {duration:.1f}s: {error_msg}\n")

        return success

    def _process_audio_video(self, file_path: Path, output_dir: Path) -> bool:
        cmd = [
            sys.executable,
            str(SCRIPTS_DIR / "extrator_multimodal_v3.py"),
            str(file_path),
            "--saida", str(output_dir),
            "--modelo", self.whisper_model,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        if result.returncode != 0:
            print(result.stderr)
            return False
        print(result.stdout)
        return True

    def _process_web_url(self, url: str, output_dir: Path) -> bool:
        cmd = [
            sys.executable,
            str(SCRIPTS_DIR / "extrator_multimodal_v3.py"),
            url,
            "--saida", str(output_dir),
            "--modelo", self.whisper_model,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        if result.returncode != 0:
            print(result.stderr)
            return False
        print(result.stdout)
        return True

    def _process_document(self, file_path: Path, output_dir: Path) -> bool:
        cmd = [
            sys.executable,
            str(SCRIPTS_DIR / "docling_pipeline_v3.py"),
            str(file_path),
            "--saida", str(output_dir),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        print(result.stdout)
        if result.returncode != 0:
            print(result.stderr)
            return False

        # Se houver replication_manifest.json gerado, exportar diagramas automaticamente
        manifest_cand = output_dir / "replication_manifest.json"
        if manifest_cand.exists() and ManifestToDiagramExporter:
            print(f"📊 Detectado manifesto estrutural. Gerando diagramas editáveis (draw.io, Mermaid, BPMN)...")
            try:
                exporter = ManifestToDiagramExporter.from_file(manifest_cand)
                diag_dir = output_dir / "diagramas_editaveis"
                exporter.export_all(diag_dir, base_name=file_path.stem)
                print(f"   Diagramas salvos em: {diag_dir}")
            except Exception as ex:
                print(f"   Aviso: Exportação de diagramas falhou: {ex}")

        return True

    def process_all_pending(self) -> int:
        """Processa todos os arquivos atualmente presentes na pasta de entrada."""
        files = [p for p in self.watch_dir.iterdir() if p.is_file()]
        processed = 0
        for f in sorted(files, key=lambda x: x.stat().st_mtime):
            if self.process_file(f):
                processed += 1
        return processed

    def start_watch_loop(self, poll_interval: float = 3.0):
        """Loop de monitoramento contínuo com watchdog nativo e fallback para polling."""
        print(f"👁️ Central Cognitiva Ativa!")
        print(f"   📂 Pasta monitorada : {self.watch_dir}")
        print(f"   📁 Pasta de saída   : {self.out_dir}")
        print(f"   ⚙️ Modelo Whisper   : {self.whisper_model}")
        print(f"   Aguardando novos arquivos... (Ctrl+C para encerrar)\n")

        # Processar pendentes na inicialização
        self.process_all_pending()

        try:
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler

            class FolderHandler(FileSystemEventHandler):
                def __init__(self, central_instance):
                    self.central = central_instance

                def on_created(self, event):
                    if not event.is_directory:
                        p = Path(event.src_path)
                        cat, _ = self.central._detect_category(p)
                        if cat != "unknown":
                            self.central.process_file(p)

                def on_modified(self, event):
                    if not event.is_directory:
                        p = Path(event.src_path)
                        cat, _ = self.central._detect_category(p)
                        if cat != "unknown":
                            self.central.process_file(p)

            event_handler = FolderHandler(self)
            observer = Observer()
            observer.schedule(event_handler, str(self.watch_dir), recursive=False)
            observer.start()
            print("   [Engine] Monitoramento de eventos em tempo real via Watchdog ativado.")

            try:
                while True:
                    time.sleep(poll_interval)
            except KeyboardInterrupt:
                observer.stop()
            observer.join()

        except ImportError:
            print("   [Engine] Watchdog não detectado. Utilizando polling inteligente ativo.")
            try:
                while True:
                    files = [p for p in self.watch_dir.iterdir() if p.is_file()]
                    for f in files:
                        cat, _ = self._detect_category(f)
                        if cat != "unknown":
                            self.process_file(f)
                    time.sleep(poll_interval)
            except KeyboardInterrupt:
                pass

        print("\n🛑 Central Cognitiva encerrada pelo usuário.")


def main():
    parser = argparse.ArgumentParser(description="Central Cognitiva Local com Folder Watcher (v3.0)")
    parser.add_argument("--watch-dir", default="./central_entrada", help="Diretório monitorado para entrada de arquivos")
    parser.add_argument("--out-dir", default="./central_saida", help="Diretório central de saída")
    parser.add_argument("--modelo", default="medium", choices=["tiny", "small", "medium", "large-v3"], help="Modelo Whisper")
    parser.add_argument("--run-once", action="store_true", help="Processa arquivos existentes e encerra imediatamente")
    parser.add_argument("--force", action="store_true", help="Força reprocessamento mesmo se já concluído no banco")

    args = parser.parse_args()

    central = CentralCognitiva(
        watch_dir=args.watch_dir,
        out_dir=args.out_dir,
        whisper_model=args.modelo,
        force=args.force
    )

    if args.run_once:
        count = central.process_all_pending()
        stats = central.db.get_summary_stats()
        print(f"🏁 Concluído: {count} arquivos processados. Estatísticas: {stats}")
    else:
        central.start_watch_loop()


if __name__ == "__main__":
    main()
