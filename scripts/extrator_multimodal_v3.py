"""
=============================================================================
Extrator Multimodal de Audio, Video e Midias Web (v3)
=============================================================================
Motor de alta performance para extracao, transcricao e geracao de inteligencia
temporal a partir de arquivos locais e videos da internet (YouTube, Vimeo, etc.).

Principais Otimizacoes:
  1. Suporte nativo a URLs da Web via yt-dlp (extracao direta do stream de audio).
  2. Aceleracao via GPU (NVIDIA CUDA / RTX 3060 Ti) com faster-whisper (CTranslate2).
  3. Processamento em lote (Batched Inference) com Silero VAD (silence-skipping).
  4. Cache persistente em SQLite (SHA-256) para evitar re-transcricoes identicas.
  5. Multi-formato: TXT, SRT, VTT, XLSX analitico, JSON com palavras e Relatorio HTML.

Autor: Yuri Fernando Dubbern
Projeto: OCR & Audio Intelligence (v3.0)
=============================================================================
"""

import os
import sys
import time
import json
import hashlib
import sqlite3
import argparse
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional

# Configuracao de encoding para Windows console
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass


# ---------------------------------------------------------------------------
# 1. GERENCIAMENTO DE DEPENDENCIAS E FFMPEG
# ---------------------------------------------------------------------------

def configurar_ffmpeg_local() -> str:
    """Configura e retorna o caminho para o binario do FFmpeg local."""
    bin_dir = os.path.join(os.getcwd(), "ffmpeg_bin")
    os.makedirs(bin_dir, exist_ok=True)
    local_ffmpeg = os.path.join(bin_dir, "ffmpeg.exe")

    if not os.path.exists(local_ffmpeg):
        try:
            import imageio_ffmpeg
            origem = imageio_ffmpeg.get_ffmpeg_exe()
            import shutil
            shutil.copy2(origem, local_ffmpeg)
        except Exception:
            # Fallback para ffmpeg do sistema se disponivel
            pass

    if bin_dir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = bin_dir + os.pathsep + os.environ.get("PATH", "")

    return local_ffmpeg if os.path.exists(local_ffmpeg) else "ffmpeg"


# ---------------------------------------------------------------------------
# 2. SISTEMA DE CACHE INTELIGENTE (SQLITE + SHA-256)
# ---------------------------------------------------------------------------

class TranscriptionCache:
    """Gerencia cache local para evitar reprocessar audios ou URLs duplicadas."""

    def __init__(self, db_path: str = "saida_transcricao/cache_transcricoes.sqlite"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS transcricoes (
                    hash_key TEXT PRIMARY KEY,
                    fonte TEXT,
                    modelo TEXT,
                    idioma TEXT,
                    duracao_seg REAL,
                    tempo_proc_seg REAL,
                    dados_json TEXT,
                    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

    @staticmethod
    def calcular_hash_arquivo(caminho: str) -> str:
        sha256 = hashlib.sha256()
        with open(caminho, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    @staticmethod
    def calcular_hash_url(url: str, modelo: str) -> str:
        return hashlib.sha256(f"{url}::{modelo}".encode('utf-8')).hexdigest()

    def buscar(self, chave: str) -> Optional[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT dados_json FROM transcricoes WHERE hash_key = ?", (chave,))
            row = cursor.fetchone()
            if row:
                return json.loads(row[0])
        return None

    def salvar(self, chave: str, fonte: str, modelo: str, idioma: str, duracao: float, tempo_proc: float, dados: Dict[str, Any]):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO transcricoes 
                (hash_key, fonte, modelo, idioma, duracao_seg, tempo_proc_seg, dados_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (chave, fonte, modelo, idioma, duracao, tempo_proc, json.dumps(dados, ensure_ascii=False)))


# ---------------------------------------------------------------------------
# 3. EXTRATOR DE MIDIA WEB (YT-DLP)
# ---------------------------------------------------------------------------

def extrair_audio_url(url: str, pasta_destino: str = "saida_transcricao/downloads_web") -> Dict[str, Any]:
    """
    Usa yt-dlp para extrair diretamente a stream de audio de um video online (YouTube, Vimeo, etc.),
    sem necessidade de baixar o arquivo de video completo.
    """
    try:
        import yt_dlp
    except ImportError:
        raise ImportError("A biblioteca yt-dlp e necessaria para processar URLs da web. Instale com: pip install yt-dlp")

    os.makedirs(pasta_destino, exist_ok=True)
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(pasta_destino, '%(title).100s-%(id)s.%(ext)s'),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'm4a',
            'preferredquality': '192',
        }],
        'quiet': False,
        'no_warnings': True,
    }

    print(f"[-] Acessando stream de audio via yt-dlp: {url}")
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        # Ajusta extensao pos-processamento
        base, _ = os.path.splitext(filename)
        audio_file = f"{base}.m4a"
        if not os.path.exists(audio_file) and os.path.exists(filename):
            audio_file = filename

    return {
        "audio_path": audio_file,
        "title": info.get("title", "Audio Web"),
        "uploader": info.get("uploader", "Desconhecido"),
        "duration": info.get("duration", 0),
        "url": url,
        "description": info.get("description", "")
    }


# ---------------------------------------------------------------------------
# 4. CONVERSAO RAPIDA DE VIDEO LOCAL PARA AUDIO (FFMPEG HW/STREAM)
# ---------------------------------------------------------------------------

def extrair_audio_local(video_path: str, pasta_destino: str = "saida_transcricao/audios_extraidos") -> str:
    """Extrai audio de alta qualidade de arquivo de video local usando FFmpeg otimizado."""
    os.makedirs(pasta_destino, exist_ok=True)
    nome_base = Path(video_path).stem
    caminho_saida = os.path.join(pasta_destino, f"{nome_base}.wav")

    if os.path.exists(caminho_saida):
        return caminho_saida

    ffmpeg_bin = configurar_ffmpeg_local()
    cmd = [
        ffmpeg_bin, "-y",
        "-i", video_path,
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        "-threads", "0",
        caminho_saida
    ]

    print(f"[-] Extraindo faixa de audio de video local: {os.path.basename(video_path)}")
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return caminho_saida


# ---------------------------------------------------------------------------
# 5. FORMATADORES DE TEMPO E TEMPLATES
# ---------------------------------------------------------------------------

def format_seconds_to_srt(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def format_seconds_to_vtt(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"

def format_time_readable(seconds: float) -> str:
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"


# ---------------------------------------------------------------------------
# 6. MOTOR DE TRANSCRICAO SUPERFAST (FASTER-WHISPER BATCHED)
# ---------------------------------------------------------------------------

class TranscritorMultimodal:
    """Motor de inferencia rapida com suporte a GPU e batched processing."""

    def __init__(self, modelo: str = "medium", device: Optional[str] = None, compute_type: Optional[str] = None):
        self.modelo_nome = modelo
        self.cache = TranscriptionCache()

        # Deteccao de hardware otimizada
        import torch
        if device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device

        if compute_type is None:
            self.compute_type = "float16" if self.device == "cuda" else "int8"
        else:
            self.compute_type = compute_type

        print(f"[OK] Inicializando motor faster-whisper '{modelo}'")
        print(f"     Dispositivo: {self.device.upper()} | Precisao: {self.compute_type}")
        if self.device == "cuda":
            print(f"     Placa de Video: {torch.cuda.get_device_name(0)}")

        from faster_whisper import WhisperModel
        self.model = WhisperModel(
            self.modelo_nome,
            device=self.device,
            compute_type=self.compute_type
        )

        # Tenta carregar pipeline em lote (BatchedInferencePipeline) para ganho maximo
        self.batched_pipeline = None
        try:
            from faster_whisper import BatchedInferencePipeline
            self.batched_pipeline = BatchedInferencePipeline(model=self.model)
            print("[OK] Suporte a BatchedInferencePipeline ativado com sucesso! (Aceleracao Maxima)")
        except (ImportError, Exception):
            print("[INFO] Usando pipeline padrao com VAD filter.")

    def transcrever(
        self,
        arquivo_ou_url: str,
        idioma: str = "pt",
        batch_size: int = 16,
        usar_cache: bool = True,
        pasta_saida: str = "saida_transcricao"
    ) -> Dict[str, Any]:
        t0 = time.time()
        is_url = arquivo_ou_url.startswith("http://") or arquivo_ou_url.startswith("https://")
        meta_web = {}

        # 1. Trata URL ou arquivo local
        if is_url:
            cache_key = self.cache.calcular_hash_url(arquivo_ou_url, self.modelo_nome)
            if usar_cache:
                cached = self.cache.buscar(cache_key)
                if cached:
                    print(f"[CACHE HIT] Transcricao recuperada do cache instantaneamente: {arquivo_ou_url}")
                    return cached

            meta_web = extrair_audio_url(arquivo_ou_url)
            audio_path = meta_web["audio_path"]
        else:
            if not os.path.exists(arquivo_ou_url):
                raise FileNotFoundError(f"Arquivo nao encontrado: {arquivo_ou_url}")

            # Se for video, extrai audio primeiro
            ext = Path(arquivo_ou_url).suffix.lower()
            if ext in {".mp4", ".mkv", ".avi", ".mov", ".webm"}:
                audio_path = extrair_audio_local(arquivo_ou_url)
            else:
                audio_path = arquivo_ou_url

            cache_key = self.cache.calcular_hash_arquivo(audio_path)
            if usar_cache:
                cached = self.cache.buscar(cache_key)
                if cached:
                    print(f"[CACHE HIT] Transcricao recuperada do cache instantaneamente: {arquivo_ou_url}")
                    return cached

        print(f"[-] Executando transcricao com modelo '{self.modelo_nome}'...")

        # 2. Executa transcricao (Batched vs Standard)
        segments_data = []
        if self.batched_pipeline is not None and self.device == "cuda":
            try:
                segments_gen, info = self.batched_pipeline.transcribe(
                    audio_path,
                    language=idioma,
                    batch_size=batch_size
                )
            except Exception as e:
                print(f"[AVISO] Fallback para transcricao direta devido a: {e}")
                segments_gen, info = self.model.transcribe(
                    audio_path,
                    language=idioma,
                    beam_size=5,
                    vad_filter=True
                )
        else:
            segments_gen, info = self.model.transcribe(
                audio_path,
                language=idioma,
                beam_size=5,
                vad_filter=True
            )

        for seg in segments_gen:
            segments_data.append({
                "id": seg.id,
                "start": round(seg.start, 2),
                "end": round(seg.end, 2),
                "duration": round(seg.end - seg.start, 2),
                "text": seg.text.strip(),
                "words": [{"word": w.word, "start": w.start, "end": w.end, "probability": w.probability} 
                          for w in getattr(seg, 'words', []) or []]
            })

        t_total = time.time() - t0
        duracao_audio = segments_data[-1]["end"] if segments_data else 0.0
        speedup = (duracao_audio / t_total) if t_total > 0 and duracao_audio > 0 else 1.0

        resultado = {
            "fonte": arquivo_ou_url,
            "arquivo_processado": audio_path,
            "titulo": meta_web.get("title", Path(arquivo_ou_url).stem),
            "idioma": info.language if hasattr(info, 'language') else idioma,
            "duracao_audio_seg": duracao_audio,
            "tempo_processamento_seg": round(t_total, 2),
            "velocidade_tempo_real": f"{speedup:.1f}x",
            "modelo": self.modelo_nome,
            "segmentos": segments_data,
            "texto_completo": " ".join(s["text"] for s in segments_data)
        }

        # Salva no cache
        self.cache.salvar(
            chave=cache_key,
            fonte=arquivo_ou_url,
            modelo=self.modelo_nome,
            idioma=resultado["idioma"],
            duracao=duracao_audio,
            tempo_proc=t_total,
            dados=resultado
        )

        # Exporta arquivos
        self._exportar_arquivos(resultado, pasta_saida)
        return resultado

    def _exportar_arquivos(self, res: Dict[str, Any], pasta_saida: str):
        os.makedirs(pasta_saida, exist_ok=True)
        nome_seguro = "".join(c for c in res["titulo"] if c.isalnum() or c in (' ', '_', '-')).strip()
        nome_base = nome_seguro[:60] if nome_seguro else "transcricao"

        # 1. TXT
        txt_path = os.path.join(pasta_saida, f"{nome_base}_transcricao.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(res["texto_completo"])

        # 2. SRT
        srt_path = os.path.join(pasta_saida, f"{nome_base}_legendas.srt")
        with open(srt_path, "w", encoding="utf-8") as f:
            for idx, s in enumerate(res["segmentos"], 1):
                f.write(f"{idx}\n{format_seconds_to_srt(s['start'])} --> {format_seconds_to_srt(s['end'])}\n{s['text']}\n\n")

        # 3. VTT
        vtt_path = os.path.join(pasta_saida, f"{nome_base}_legendas.vtt")
        with open(vtt_path, "w", encoding="utf-8") as f:
            f.write("WEBVTT\n\n")
            for idx, s in enumerate(res["segmentos"], 1):
                f.write(f"{idx}\n{format_seconds_to_vtt(s['start'])} --> {format_seconds_to_vtt(s['end'])}\n{s['text']}\n\n")

        # 4. JSON
        json_path = os.path.join(pasta_saida, f"{nome_base}_completo.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)

        # 5. XLSX
        try:
            import pandas as pd
            excel_rows = [{
                "Segmento": idx,
                "Inicio": format_time_readable(s["start"]),
                "Fim": format_time_readable(s["end"]),
                "Duracao (s)": s["duration"],
                "Texto Transcrito": s["text"]
            } for idx, s in enumerate(res["segmentos"], 1)]
            xlsx_path = os.path.join(pasta_saida, f"{nome_base}_analise.xlsx")
            pd.DataFrame(excel_rows).to_excel(xlsx_path, index=False)
        except Exception:
            xlsx_path = None

        # 6. HTML Interativo
        html_path = os.path.join(pasta_saida, f"{nome_base}_relatorio.html")
        self._gerar_html_player(res, html_path)

        res["arquivos_gerados"] = {
            "txt": txt_path,
            "srt": srt_path,
            "vtt": vtt_path,
            "json": json_path,
            "xlsx": xlsx_path,
            "html": html_path
        }
        print(f"[OK] Arquivos exportados com sucesso em '{pasta_saida}':")
        print(f"     • TXT:  {os.path.basename(txt_path)}")
        print(f"     • SRT:  {os.path.basename(srt_path)}")
        print(f"     • HTML: {os.path.basename(html_path)}")
        if xlsx_path:
            print(f"     • XLSX: {os.path.basename(xlsx_path)}")

    def _gerar_html_player(self, res: Dict[str, Any], html_path: str):
        """Gera um relatorio HTML moderno com player e transcricao sincronizada."""
        segmentos_html = ""
        for s in res["segmentos"]:
            tempo_str = f"{format_time_readable(s['start'])} - {format_time_readable(s['end'])}"
            segmentos_html += f"""
            <div class="segment-card" onclick="seekTo({s['start']})">
                <span class="timestamp">{tempo_str}</span>
                <p class="text">{s['text']}</p>
            </div>
            """

        html_content = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{res['titulo']} - Transcrição Inteligente</title>
    <style>
        :root {{
            --bg-primary: #0f172a;
            --bg-card: #1e293b;
            --accent: #38bdf8;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --border: #334155;
        }}
        body {{
            font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
            background-color: var(--bg-primary);
            color: var(--text-main);
            margin: 0;
            padding: 24px;
        }}
        .container {{
            max-width: 900px;
            margin: 0 auto;
        }}
        .header {{
            background: var(--bg-card);
            padding: 24px;
            border-radius: 12px;
            border: 1px solid var(--border);
            margin-bottom: 24px;
        }}
        .title {{
            font-size: 24px;
            font-weight: 700;
            color: var(--accent);
            margin-top: 0;
        }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 12px;
            margin-top: 16px;
        }}
        .stat-item {{
            background: rgba(255,255,255,0.03);
            padding: 12px;
            border-radius: 8px;
            border: 1px solid var(--border);
        }}
        .stat-label {{
            font-size: 12px;
            color: var(--text-muted);
            text-transform: uppercase;
        }}
        .stat-val {{
            font-size: 18px;
            font-weight: bold;
            color: var(--text-main);
            margin-top: 4px;
        }}
        .segment-card {{
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 16px;
            margin-bottom: 12px;
            cursor: pointer;
            transition: all 0.2s ease;
        }}
        .segment-card:hover {{
            border-color: var(--accent);
            transform: translateX(4px);
        }}
        .timestamp {{
            display: inline-block;
            background: rgba(56, 189, 248, 0.15);
            color: var(--accent);
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: bold;
            margin-bottom: 8px;
        }}
        .text {{
            margin: 0;
            line-height: 1.6;
            font-size: 15px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1 class="title">🎬 {res['titulo']}</h1>
            <div class="stats-grid">
                <div class="stat-item">
                    <div class="stat-label">Duração</div>
                    <div class="stat-val">{format_time_readable(res['duracao_audio_seg'])}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Tempo Processado</div>
                    <div class="stat-val">{res['tempo_processamento_seg']}s</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Velocidade</div>
                    <div class="stat-val">{res['velocidade_tempo_real']}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Modelo</div>
                    <div class="stat-val">{res['modelo']}</div>
                </div>
            </div>
        </div>

        <div class="segments-list">
            {segmentos_html}
        </div>
    </div>
</body>
</html>"""
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)


# ---------------------------------------------------------------------------
# 7. INTERFACE DE LINHA DE COMANDO (CLI)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Extrator Multimodal de Audio, Video e Web v3")
    parser.add_argument("entrada", help="Caminho do arquivo local ou URL da web (YouTube, etc.)")
    parser.add_argument("--modelo", default="medium", choices=["tiny", "small", "medium", "large-v3"], help="Modelo Whisper")
    parser.add_argument("--idioma", default="pt", help="Codigo do idioma alvo (padrao: pt)")
    parser.add_argument("--saida", default="saida_transcricao", help="Pasta de saida")
    parser.add_argument("--batch-size", type=int, default=16, help="Tamanho do lote para GPU (padrao: 16)")
    parser.add_argument("--no-cache", action="store_true", help="Desativa o cache em SQLite")

    args = parser.parse_args()

    print("\n" + "="*75)
    print(" >>> EXTRATOR MULTIMODAL & WEB VIDEO INTELLIGENCE v3 <<<")
    print("="*75)

    transcritor = TranscritorMultimodal(modelo=args.modelo)
    resultado = transcritor.transcrever(
        arquivo_ou_url=args.entrada,
        idioma=args.idioma,
        batch_size=args.batch_size,
        usar_cache=not args.no_cache,
        pasta_saida=args.saida
    )

    print("\n" + "="*75)
    print(f" [OK] CONCLUIDO em {resultado['tempo_processamento_seg']}s ({resultado['velocidade_tempo_real']} tempo real)")
    print("="*75 + "\n")

if __name__ == "__main__":
    main()
