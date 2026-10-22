"""
Compressor de Video v1 — todos os modos de compressao das ferramentas pagas, gratis, via FFmpeg.

Modos:
    alvo        tamanho final em MB (two-pass; fica ABAIXO do limite, ex.: 50 MB para upload)
    percentual  tamanho final como % do original (ex.: 40 -> 40% do arquivo de entrada)
    preset      pequeno | medio | grande (os "small / medium / large" dos compressores online)
    crf         qualidade constante na escala do x264 (18 ~ sem perda visivel, 23 padrao, 28+ economico)
    bitrate     bitrate de video fixo em kbps
    comparar    gera pequeno, medio e grande (e opcionalmente o alvo em MB) e devolve a tabela

Codecs: h264 | h265 | av1 (CPU) e h264_gpu | h265_gpu | av1_gpu (NVIDIA NVENC), detectados na maquina.

Uso CLI:
    python scripts/compressor_video_v1.py "pw venda.mp4" --modo alvo --alvo-mb 50
    python scripts/compressor_video_v1.py video.mp4 --modo preset --preset pequeno --codec h265
    python scripts/compressor_video_v1.py video.mp4 --modo percentual --percentual 30 --altura 720
    python scripts/compressor_video_v1.py video.mp4 --modo comparar --alvo-mb 50 --medir-qualidade
    python scripts/compressor_video_v1.py --listar

Uso em notebook:
    import compressor_video_v1 as cv
    info = cv.analisar("pw venda.mp4")
    res = cv.comprimir("pw venda.mp4", modo="alvo", alvo_mb=50)
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from functools import lru_cache
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

RAIZ = Path(__file__).resolve().parent.parent
SAIDA_PADRAO = RAIZ / "saida_video"
EXTENSOES = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".wmv", ".flv", ".3gp", ".mts", ".ts"}

# MB decimal: 50 MB = 50.000.000 bytes, que fica abaixo de limites de upload expressos em MB ou em MiB.
MB = 1_000_000
# Reserva ~3% para cabecalhos do container e para a variacao do controle de taxa.
MARGEM_CONTAINER = 0.97

# bpp = bits por pixel por quadro abaixo do qual a imagem comeca a "quebrar" visivelmente;
# usado pela altura "auto" para descer a resolucao quando o bitrate do alvo nao sustenta a original.
CODECS = {
    "h264":     dict(enc="libx264",    familia="x264",   dois_passos=True,  bpp=0.045,
                     descricao="H.264 CPU — abre em qualquer lugar"),
    "h265":     dict(enc="libx265",    familia="x265",   dois_passos=True,  bpp=0.030,
                     descricao="H.265/HEVC CPU — ~30-40% menor que H.264 na mesma qualidade"),
    "av1":      dict(enc="libsvtav1",  familia="svtav1", dois_passos=False, bpp=0.025,
                     descricao="AV1 CPU — menor arquivo, encode mais lento"),
    "h264_gpu": dict(enc="h264_nvenc", familia="nvenc",  dois_passos=False, bpp=0.055,
                     descricao="H.264 NVIDIA NVENC — muito rápido"),
    "h265_gpu": dict(enc="hevc_nvenc", familia="nvenc",  dois_passos=False, bpp=0.035,
                     descricao="HEVC NVIDIA NVENC — rápido e compacto"),
    "av1_gpu":  dict(enc="av1_nvenc",  familia="nvenc",  dois_passos=False, bpp=0.030,
                     descricao="AV1 NVIDIA NVENC — exige RTX 40 ou superior"),
}
VELOCIDADES = {  # da mais rapida para a de maior compressao
    "rapida":      dict(x264="veryfast", x265="veryfast", svtav1="10", nvenc="p3"),
    "equilibrada": dict(x264="medium",   x265="medium",   svtav1="8",  nvenc="p5"),
    "lenta":       dict(x264="slow",     x265="slow",     svtav1="6",  nvenc="p6"),
    "maxima":      dict(x264="veryslow", x265="veryslow", svtav1="4",  nvenc="p7"),
}
PRESETS = {
    "pequeno": dict(crf=30, altura=720,  audio="aac_96",  descricao="menor arquivo — celular, WhatsApp, prévia"),
    "medio":   dict(crf=26, altura=1080, audio="aac_128", descricao="equilíbrio — web, e-mail, redes sociais"),
    "grande":  dict(crf=21, altura=None, audio="aac_192", descricao="alta qualidade — quase indistinguível do original"),
}
AUDIOS = {"copiar": None, "aac_192": 192, "aac_160": 160, "aac_128": 128, "aac_96": 96, "aac_64": 64, "sem_audio": 0}
ALTURAS = [2160, 1440, 1080, 720, 540, 480, 360]
MODOS = ("alvo", "percentual", "preset", "crf", "bitrate", "comparar")
CONTAINERS = ("mp4", "mkv")


# --------------------------------------------------------------------------- ferramentas

@lru_cache(maxsize=None)
def ferramentas():
    """(ffmpeg, ffprobe | None). Prefere o FFmpeg completo do PATH, que traz ffprobe e todos os encoders."""
    candidatos = []
    if shutil.which("ffmpeg"):
        candidatos.append(Path(shutil.which("ffmpeg")))
    for c in (RAIZ / "ffmpeg_bin" / "ffmpeg.exe", RAIZ / "notebooks" / "OCR Audio" / "ffmpeg_bin" / "ffmpeg.exe"):
        if c.exists():
            candidatos.append(c)
    if not candidatos:
        try:
            import imageio_ffmpeg
            candidatos.append(Path(imageio_ffmpeg.get_ffmpeg_exe()))
        except ImportError:
            pass
    if not candidatos:
        raise RuntimeError("FFmpeg não encontrado: instale (winget install Gyan.FFmpeg) ou coloque em ffmpeg_bin/ffmpeg.exe")
    ff = candidatos[0]
    probe = next((p for p in (ff.with_name("ffprobe.exe"), ff.with_name("ffprobe")) if p.exists()), None)
    if probe is None and shutil.which("ffprobe"):
        probe = Path(shutil.which("ffprobe"))
    return str(ff), (str(probe) if probe else None)


@lru_cache(maxsize=None)
def codecs_disponiveis():
    """{codec: bool} — testa cada encoder com 3 quadros sinteticos (NVENC falha sem GPU compativel)."""
    ff, _ = ferramentas()
    ok = {}
    for nome, c in CODECS.items():
        try:
            r = subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=s=256x256:d=0.2",
                                "-frames:v", "3", "-c:v", c["enc"], "-f", "null", "-"],
                               capture_output=True, timeout=60)
            ok[nome] = r.returncode == 0
        except (subprocess.TimeoutExpired, OSError):
            ok[nome] = False
    return ok


def listar_videos(pastas=None):
    """Videos na raiz do projeto e em test_in/, mais recentes primeiro."""
    pastas = [Path(p) for p in pastas] if pastas else [RAIZ, RAIZ / "test_in"]
    achados = [p for pasta in pastas if pasta.is_dir() for p in pasta.iterdir()
               if p.is_file() and p.suffix.lower() in EXTENSOES]
    return sorted(achados, key=lambda p: p.stat().st_mtime, reverse=True)


# --------------------------------------------------------------------------- analise

def _fps(texto):
    try:
        num, den = (texto or "0/0").split("/")
        return round(float(num) / float(den), 3) if float(den) else None
    except ValueError:
        return None


def analisar(caminho):
    """Duracao, resolucao, fps, codecs e bitrates do video."""
    caminho = Path(caminho)
    if not caminho.is_file():
        raise FileNotFoundError(f"vídeo não encontrado: {caminho}")
    ff, probe = ferramentas()
    info = dict(caminho=str(caminho.resolve()), nome=caminho.name, tamanho_bytes=caminho.stat().st_size,
                codec_audio=None, audio_kbps=0)
    if probe:
        out = subprocess.run([probe, "-v", "error", "-show_entries",
                              "format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,bit_rate",
                              "-of", "json", str(caminho)],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        dados = json.loads(out.stdout or "{}")
        info["duracao_s"] = float(dados.get("format", {}).get("duration") or 0)
        streams = dados.get("streams", [])
        v = next((s for s in streams if s.get("codec_type") == "video"), None)
        a = next((s for s in streams if s.get("codec_type") == "audio"), None)
        if v:
            info.update(largura=int(v["width"]), altura=int(v["height"]), fps=_fps(v.get("avg_frame_rate")),
                        codec_video=v.get("codec_name"))
        if a:
            info.update(codec_audio=a.get("codec_name"), audio_kbps=round(int(a.get("bit_rate") or 128000) / 1000))
    else:
        texto = subprocess.run([ff, "-hide_banner", "-i", str(caminho)], capture_output=True, text=True,
                               encoding="utf-8", errors="replace").stderr
        m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", texto)
        if m:
            info["duracao_s"] = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
        mv = re.search(r"Video: (\w+).*?, (\d{2,5})x(\d{2,5})", texto)
        if mv:
            mf = re.search(r"([\d.]+) fps", texto)
            info.update(codec_video=mv[1], largura=int(mv[2]), altura=int(mv[3]), fps=float(mf[1]) if mf else None)
        ma = re.search(r"Audio: (\w+)[^\n]*?(\d+) kb/s", texto)
        if ma:
            info.update(codec_audio=ma[1], audio_kbps=int(ma[2]))
        elif "Audio:" in texto:
            info.update(codec_audio="desconhecido", audio_kbps=128)
    if not info.get("largura"):
        raise ValueError(f"{caminho.name} não tem faixa de vídeo")
    if not info.get("duracao_s"):
        raise ValueError(f"não consegui ler a duração de {caminho.name}")
    info["fps"] = info.get("fps") or 30.0
    info["tamanho_mb"] = round(info["tamanho_bytes"] / MB, 2)
    info["bitrate_total_kbps"] = round(info["tamanho_bytes"] * 8 / info["duracao_s"] / 1000)
    return info


# --------------------------------------------------------------------------- planejamento

def _qualidade(codec, crf):
    """Converte o CRF da escala do x264 para a escala equivalente de cada encoder."""
    if codec in ("h265", "h265_gpu"):
        q = crf + 4
    elif codec in ("av1", "av1_gpu"):
        q = crf * 1.35 + 3
    elif codec == "h264_gpu":
        q = crf + 1
    else:
        q = crf
    teto = 63 if codec == "av1" else 51
    return int(round(min(max(q, 0), teto)))


def _resolver_fps(info, fps):
    if fps in (None, "original"):
        return None
    f = float(fps)
    return f if f < info["fps"] - 0.01 else None


def _resolver_altura(info, altura, plano):
    h0 = info["altura"]
    if altura in (None, "original"):
        return None
    if altura == "auto":
        if plano["controle"] != "bitrate":
            return None
        fps = plano["fps_saida"] or info["fps"]
        for h in [h0] + [a for a in ALTURAS if a < h0]:
            w = h * info["largura"] / h0
            if plano["video_kbps"] * 1000 / (w * h * fps) >= CODECS[plano["codec"]]["bpp"]:
                return None if h == h0 else h
        plano["avisos"].append("bitrate muito baixo mesmo em 360p: espere perda visível de qualidade")
        return 360 if h0 > 360 else None
    h = int(altura)
    return h if h < h0 else None


def planejar(info, modo="alvo", alvo_mb=None, percentual=None, preset="medio", crf=None, bitrate_kbps=None,
             codec="h264", velocidade="equilibrada", altura=None, fps=None, audio=None, container="mp4"):
    """Resolve as escolhas do usuario em parametros concretos (bitrate ou CRF, resolucao, fps, audio).

    altura: None = padrao do modo ("auto" em alvo/percentual, a do preset em preset, original nos demais),
            "auto", "original" ou um inteiro (nunca aumenta a resolucao).
    audio:  None = padrao do modo, ou uma chave de AUDIOS.
    """
    if modo not in MODOS or modo == "comparar":
        raise ValueError(f"modo inválido para planejar: {modo} (use executar() para 'comparar')")
    if codec not in CODECS:
        raise ValueError(f"codec inválido: {codec}; opções: {', '.join(CODECS)}")
    if velocidade not in VELOCIDADES:
        raise ValueError(f"velocidade inválida: {velocidade}; opções: {', '.join(VELOCIDADES)}")
    if container not in CONTAINERS:
        raise ValueError(f"container inválido: {container}; opções: {', '.join(CONTAINERS)}")
    if modo == "preset":
        if preset not in PRESETS:
            raise ValueError(f"preset inválido: {preset}; opções: {', '.join(PRESETS)}")
        p = PRESETS[preset]
        crf = p["crf"] if crf is None else crf
        altura = (p["altura"] or "original") if altura is None else altura
        audio = audio or p["audio"]
    audio = audio or "aac_128"
    if audio not in AUDIOS:
        raise ValueError(f"áudio inválido: {audio}; opções: {', '.join(AUDIOS)}")

    tem_audio = bool(info.get("codec_audio")) and audio != "sem_audio"
    if not tem_audio:
        audio_kbps = 0
    elif audio == "copiar":
        audio_kbps = info.get("audio_kbps") or 128
    else:
        audio_kbps = AUDIOS[audio]
    plano = dict(modo=modo, codec=codec, velocidade=velocidade, container=container,
                 audio=audio if tem_audio else "sem_audio", audio_kbps=audio_kbps, alvo_bytes=None, avisos=[])
    plano["fps_saida"] = _resolver_fps(info, fps)
    # Teto: o bitrate de video do proprio original — acima disso so se gasta bytes sem ganhar qualidade.
    plano["teto_kbps"] = max(100, info["bitrate_total_kbps"] - (info.get("audio_kbps") or 0))
    dur = info["duracao_s"]

    if modo in ("alvo", "percentual"):
        if modo == "alvo":
            if not alvo_mb or alvo_mb <= 0:
                raise ValueError("informe alvo_mb > 0")
            alvo_bytes = int(alvo_mb * MB)
            plano["rotulo"] = f"alvo{alvo_mb:g}MB"
        else:
            if not percentual or not 0 < percentual < 100:
                raise ValueError("percentual deve estar entre 0 e 100 (exclusivo)")
            alvo_bytes = int(info["tamanho_bytes"] * percentual / 100)
            plano["rotulo"] = f"{percentual:g}pct"
        video_kbps = int(alvo_bytes * 8 / dur / 1000 * MARGEM_CONTAINER - audio_kbps)
        if video_kbps < 100:
            raise ValueError(f"alvo de {alvo_bytes / MB:.1f} MB é pequeno demais para {dur:.0f} s de vídeo "
                             f"(sobram {video_kbps} kbps para a imagem): aumente o alvo, remova o áudio ou corte o vídeo")
        if video_kbps > plano["teto_kbps"]:
            plano["avisos"].append("o original já cabe no alvo: usei o bitrate do original, o arquivo não vai crescer")
            video_kbps = plano["teto_kbps"]
        plano.update(controle="bitrate", alvo_bytes=alvo_bytes, video_kbps=video_kbps)
        if altura is None:
            altura = "auto"
    elif modo == "bitrate":
        if not bitrate_kbps or bitrate_kbps <= 0:
            raise ValueError("informe bitrate_kbps > 0")
        plano.update(controle="bitrate", video_kbps=int(bitrate_kbps), rotulo=f"{int(bitrate_kbps)}kbps")
    else:
        crf = 23 if crf is None else crf
        if not 0 <= crf <= 51:
            raise ValueError("crf deve estar entre 0 e 51")
        plano.update(controle="crf", crf=crf, qualidade=_qualidade(codec, crf),
                     rotulo=preset if modo == "preset" else f"crf{crf:g}")
    plano["altura_saida"] = _resolver_altura(info, altura, plano)
    return plano


# --------------------------------------------------------------------------- codificacao

def _filtros(info, plano):
    f = []
    if plano["altura_saida"]:
        f.append(f"scale=-2:{plano['altura_saida']}:flags=lanczos")
    elif info["largura"] % 2 or info["altura"] % 2:
        f.append("scale=trunc(iw/2)*2:trunc(ih/2)*2")
    if plano["fps_saida"]:
        f.append(f"fps={plano['fps_saida']:g}")
    f.append("format=yuv420p")
    return ",".join(f)


def _comando(info, plano, saida, passo=None):
    """Linha do FFmpeg. passo=1 so analisa (saida nula); passo=2 usa o log do passo 1 (cwd = pasta temporaria)."""
    ff, _ = ferramentas()
    c = CODECS[plano["codec"]]
    fam = c["familia"]
    com_audio = plano["audio"] != "sem_audio" and passo != 1
    cmd = [ff, "-y", "-hide_banner", "-nostats", "-loglevel", "error", "-progress", "pipe:1",
           "-i", info["caminho"], "-map", "0:v:0"]
    if com_audio:
        cmd += ["-map", "0:a:0"]
    cmd += ["-vf", _filtros(info, plano), "-c:v", c["enc"], "-preset", VELOCIDADES[plano["velocidade"]][fam]]
    if fam == "nvenc":
        cmd += ["-tune", "hq"]

    x265_params = ["log-level=error"]
    if plano["controle"] == "crf":
        if fam == "nvenc":
            cmd += ["-rc", "vbr", "-cq", str(plano["qualidade"]), "-b:v", "0"]
        else:
            cmd += ["-crf", str(plano["qualidade"])]
    else:
        kb = plano["video_kbps"]
        cmd += ["-b:v", f"{kb}k"]
        if fam == "nvenc":
            cmd += ["-rc", "vbr", "-multipass", "fullres", "-maxrate", f"{int(kb * 1.5)}k", "-bufsize", f"{kb * 2}k"]
        if passo and fam == "x264":
            cmd += ["-pass", str(passo), "-passlogfile", "passlog"]
        if passo and fam == "x265":
            x265_params += [f"pass={passo}", "stats=passlog_x265.log"]
    if fam == "x265":
        cmd += ["-x265-params", ":".join(x265_params)]
    if plano["codec"] in ("h265", "h265_gpu") and plano["container"] == "mp4":
        cmd += ["-tag:v", "hvc1"]  # sem isso o HEVC nao abre no QuickTime/iPhone

    if passo == 1:
        return cmd + ["-an", "-f", "null", "-"]
    if not com_audio:
        cmd += ["-an"]
    elif plano["audio"] == "copiar":
        cmd += ["-c:a", "copy"]
    else:
        cmd += ["-c:a", "aac", "-b:a", f"{plano['audio_kbps']}k"]
    if plano["container"] == "mp4":
        cmd += ["-movflags", "+faststart"]
    return cmd + [str(saida)]


def _executar(cmd, duracao, cwd, progresso, etapa):
    with tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=err, text=True,
                                encoding="utf-8", errors="replace")
        for linha in proc.stdout:
            if progresso and linha.startswith("out_time_us="):
                try:
                    t = int(linha.split("=", 1)[1]) / 1e6
                except ValueError:
                    continue
                progresso(min(t / duracao, 0.999), etapa)
        if proc.wait() != 0:
            err.seek(0)
            msg = err.read().decode("utf-8", "replace").strip()[-2000:]
            raise RuntimeError(f"FFmpeg falhou ({etapa}): {msg}")
    if progresso:
        progresso(1.0, etapa)


def _codificar(info, plano, saida, progresso=None):
    with tempfile.TemporaryDirectory(prefix="compressor_video_") as tmp:
        if plano["controle"] == "bitrate" and CODECS[plano["codec"]]["dois_passos"]:
            _executar(_comando(info, plano, saida, passo=1), info["duracao_s"], tmp, progresso, "passo 1/2")
            _executar(_comando(info, plano, saida, passo=2), info["duracao_s"], tmp, progresso, "passo 2/2")
        else:
            _executar(_comando(info, plano, saida), info["duracao_s"], tmp, progresso, "codificando")


def _nome_saida(info, plano, pasta=None):
    """Nunca sobrescreve: se o nome ja existe, cria _v2, _v3..."""
    pasta = Path(pasta) if pasta else SAIDA_PADRAO
    base = f"{Path(info['nome']).stem}__{plano['rotulo']}_{plano['codec']}"
    ext = "." + plano["container"]
    caminho, v = pasta / (base + ext), 2
    while caminho.exists():
        caminho, v = pasta / f"{base}_v{v}{ext}", v + 1
    return caminho


# --------------------------------------------------------------------------- qualidade

def medir_ssim(original, comprimido, info_original=None):
    """SSIM medio (0-1) do comprimido contra o original, reescalando o comprimido para a resolucao original."""
    ff, _ = ferramentas()
    io = info_original or analisar(original)
    filtro = (f"[0:v]scale={io['largura']}:{io['altura']}:flags=bicubic,format=yuv420p[c];"
              f"[1:v]format=yuv420p[o];[c][o]ssim")
    out = subprocess.run([ff, "-hide_banner", "-nostats", "-i", str(comprimido), "-i", str(original),
                          "-lavfi", filtro, "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"All:([\d.]+)", out.stderr)
    return round(float(m[1]), 4) if m else None


def classificar_ssim(ssim):
    if ssim is None:
        return "não medido"
    if ssim >= 0.98:
        return "excelente (indistinguível)"
    if ssim >= 0.95:
        return "boa (perda difícil de notar)"
    if ssim >= 0.90:
        return "aceitável (perda visível em detalhes)"
    return "baixa (perda evidente)"


# --------------------------------------------------------------------------- API principal

def comprimir(entrada, modo="alvo", saida=None, pasta_saida=None, progresso=None, medir_qualidade=False,
              max_tentativas=3, **opcoes):
    """Comprime um video em um modo (alvo, percentual, preset, crf, bitrate). Devolve um dict de resultado.

    Nos modos com tamanho alvo, se o arquivo passar do alvo (ou ficar muito abaixo, em encoders de passo unico),
    recalibra o bitrate pelo tamanho real e codifica de novo, ate max_tentativas.
    """
    info = analisar(entrada)
    plano = planejar(info, modo=modo, **opcoes)
    if not codecs_disponiveis()[plano["codec"]]:
        livres = [k for k, ok in codecs_disponiveis().items() if ok]
        raise ValueError(f"codec {plano['codec']} indisponível nesta máquina ({CODECS[plano['codec']]['descricao']}); "
                         f"disponíveis: {', '.join(livres)}")
    saida = Path(saida) if saida else _nome_saida(info, plano, pasta_saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    alvo = plano["alvo_bytes"]
    audio_bytes = plano["audio_kbps"] * 1000 / 8 * info["duracao_s"]

    t0, tentativas = time.time(), []
    for n in range(1, max_tentativas + 1):
        _codificar(info, plano, saida, progresso)
        tam = saida.stat().st_size
        tentativas.append(dict(video_kbps=plano.get("video_kbps"), tamanho_mb=round(tam / MB, 2)))
        if not alvo or 0.85 * alvo <= tam <= alvo or n == max_tentativas:
            break
        fator = (alvo * MARGEM_CONTAINER - audio_bytes) / max(tam - audio_bytes, 1)
        novo = min(max(50, int(plano["video_kbps"] * fator)), plano["teto_kbps"])
        if novo == plano["video_kbps"]:  # abaixo do alvo e ja no teto do original: nada a ganhar
            break
        plano["video_kbps"] = novo

    tam = saida.stat().st_size
    out = analisar(saida)
    if alvo and tam > alvo:
        plano["avisos"].append(f"ficou {tam / MB:.2f} MB, acima do alvo de {alvo / MB:.2f} MB: "
                               f"tente velocidade 'lenta', menor altura ou outro codec")
    res = dict(
        entrada=info["caminho"], saida=str(saida), modo=modo, rotulo=plano["rotulo"], codec=plano["codec"],
        velocidade=plano["velocidade"],
        parametro=f"{plano['video_kbps']} kbps" if plano["controle"] == "bitrate" else f"CRF {plano['crf']:g}",
        audio=plano["audio"], resolucao=f"{out['largura']}x{out['altura']}", fps=out["fps"],
        tamanho_original_mb=info["tamanho_mb"], tamanho_mb=round(tam / MB, 2),
        reducao_pct=round(100 * (1 - tam / info["tamanho_bytes"]), 1),
        alvo_mb=round(alvo / MB, 2) if alvo else None, dentro_do_alvo=(tam <= alvo) if alvo else None,
        tempo_s=round(time.time() - t0, 1), tentativas=tentativas, avisos=plano["avisos"], ssim=None,
    )
    if medir_qualidade:
        if progresso:
            progresso(0.0, "medindo SSIM")
        res["ssim"] = medir_ssim(info["caminho"], saida, info)
        if progresso:
            progresso(1.0, "medindo SSIM")
    res["qualidade"] = classificar_ssim(res["ssim"])
    with open(saida.parent / "relatorio_compressao.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(res, data=time.strftime("%Y-%m-%d %H:%M:%S")), ensure_ascii=False) + "\n")
    return res


def comparar(entrada, presets=("pequeno", "medio", "grande"), alvo_mb=None, **opcoes):
    """Gera cada preset (e, se alvo_mb, tambem o alvo em MB) e devolve a lista de resultados."""
    for k in ("modo", "preset", "crf", "percentual", "bitrate_kbps"):
        opcoes.pop(k, None)
    resultados = [comprimir(entrada, modo="preset", preset=p, **opcoes) for p in presets]
    if alvo_mb:
        resultados.append(comprimir(entrada, modo="alvo", alvo_mb=alvo_mb, **opcoes))
    return resultados


def executar(entrada, modo="alvo", **opcoes):
    """Ponto de entrada unico (notebook/CLI): qualquer modo, inclusive 'comparar'. Sempre devolve lista."""
    if modo == "comparar":
        return comparar(entrada, **opcoes)
    return [comprimir(entrada, modo=modo, **opcoes)]


def resumo(r):
    linhas = [Path(r["saida"]).name,
              f"  {r['tamanho_original_mb']} MB -> {r['tamanho_mb']} MB ({r['reducao_pct']}% menor) · "
              f"{r['resolucao']} · {r['codec']} · {r['parametro']} · {r['tempo_s']} s"]
    if r["alvo_mb"]:
        linhas.append(f"  alvo {r['alvo_mb']} MB: {'OK, dentro do alvo' if r['dentro_do_alvo'] else 'ACIMA do alvo'}")
    if r["ssim"] is not None:
        linhas.append(f"  SSIM {r['ssim']} — {r['qualidade']}")
    linhas += [f"  aviso: {a}" for a in r["avisos"]]
    return "\n".join(linhas)


# --------------------------------------------------------------------------- CLI

def _barra(frac, etapa):
    n = int(frac * 30)
    print(f"\r  [{'#' * n}{'.' * (30 - n)}] {frac * 100:5.1f}%  {etapa:<14}", end="", flush=True)
    if frac >= 1:
        print()


def _altura_cli(valor):
    return valor if valor in ("auto", "original") else int(valor)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compressor de vídeo com todos os modos (alvo MB, %, presets, CRF, bitrate).")
    ap.add_argument("entrada", nargs="?", help="arquivo de vídeo")
    ap.add_argument("--modo", choices=MODOS, default="alvo")
    ap.add_argument("--alvo-mb", type=float, help="modo alvo (e comparar, opcional): tamanho final em MB")
    ap.add_argument("--percentual", type=float, help="modo percentual: %% do tamanho original")
    ap.add_argument("--preset", choices=list(PRESETS), default="medio")
    ap.add_argument("--crf", type=float, help="modo crf: qualidade constante (escala do x264)")
    ap.add_argument("--bitrate-kbps", type=int, help="modo bitrate: bitrate de vídeo")
    ap.add_argument("--codec", choices=list(CODECS), default="h264")
    ap.add_argument("--velocidade", choices=list(VELOCIDADES), default="equilibrada")
    ap.add_argument("--altura", type=_altura_cli, help="auto | original | 2160 | 1440 | 1080 | 720 | 540 | 480 | 360")
    ap.add_argument("--fps", help="original | 60 | 30 | 24 ...")
    ap.add_argument("--audio", choices=list(AUDIOS))
    ap.add_argument("--container", choices=CONTAINERS, default="mp4")
    ap.add_argument("--saida", help="arquivo de saída (padrão: saida_video/<nome>__<modo>_<codec>.mp4)")
    ap.add_argument("--pasta-saida")
    ap.add_argument("--medir-qualidade", action="store_true", help="calcula SSIM contra o original")
    ap.add_argument("--listar", action="store_true", help="lista vídeos encontrados e codecs disponíveis")
    a = ap.parse_args(argv)

    if a.listar or not a.entrada:
        ff, probe = ferramentas()
        print(f"FFmpeg: {ff}\nffprobe: {probe or '(ausente — usando ffmpeg -i)'}\n\nCodecs:")
        for k, ok in codecs_disponiveis().items():
            print(f"  {'OK ' if ok else ' - '} {k:<9} {CODECS[k]['descricao']}")
        print("\nVídeos encontrados:")
        for p in listar_videos():
            print(f"  {p.stat().st_size / MB:8.1f} MB  {p}")
        return 0

    opcoes = dict(codec=a.codec, velocidade=a.velocidade, container=a.container, altura=a.altura, fps=a.fps,
                  audio=a.audio, pasta_saida=a.pasta_saida, progresso=_barra, medir_qualidade=a.medir_qualidade)
    if a.modo == "comparar":
        opcoes["alvo_mb"] = a.alvo_mb
    else:
        opcoes.update(alvo_mb=a.alvo_mb, percentual=a.percentual, preset=a.preset, crf=a.crf,
                      bitrate_kbps=a.bitrate_kbps, saida=a.saida)
    info = analisar(a.entrada)
    print(f"{info['nome']}: {info['tamanho_mb']} MB · {info['duracao_s']:.1f} s · {info['largura']}x{info['altura']} "
          f"@ {info['fps']:g} fps · {info['bitrate_total_kbps']} kbps")
    for r in executar(a.entrada, modo=a.modo, **opcoes):
        print(resumo(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
