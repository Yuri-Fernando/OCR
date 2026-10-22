#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Benchmark Whisper v1 — faster-whisper small / medium / large-v3, GPU x CPU.

Mede, por modelo, dispositivo e tipo de computacao:
  WER, CER, latencia, RTF (tempo de processamento / duracao do audio), tempo de
  carga do modelo, pico de VRAM (NVML) e pico de RAM do processo.

Verdade de referencia
---------------------
Por padrao o benchmark usa AUDIO SINTETICO com texto-verdade conhecido: um roteiro em
portugues (`benchmarks/whisper_v1/texto_verdade.txt`, versionado) lido pela voz local
"Microsoft Maria Desktop" (SAPI do Windows), em duas condicoes: limpo e com ruido
gaussiano a SNR de 10 dB. O WER dessa fala sintetica NAO e o WER de reunioes reais —
serve para comparar modelos entre si; latencia, RTF e VRAM sao os numeros mais confiaveis.

As referencias `*_RASCUNHO.txt` do laboratorio v5 sao saida do proprio Whisper, nao revisada
por humano, e por isso NAO sao usadas como verdade. Para medir em fala real, passe um audio
e uma transcricao revisada por humano: `--audio arq.wav --referencia arq.txt`.

O audio gerado fica fora do repositorio (D:\\Claude Temp\\staging\\ocr-whisper-bench ou
$OCR_BENCH_AUDIO_DIR). Versionam-se so o roteiro e os resultados (JSON/CSV/MD/PNG).

Uso:
    python scripts/benchmark_whisper_v1.py                      # matriz completa
    python scripts/benchmark_whisper_v1.py --modelos small --dispositivos cuda --repeticoes 1
    python scripts/benchmark_whisper_v1.py --so-audio           # so gera os WAVs
"""

import argparse
import csv
import gc
import hashlib
import json
import math
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

RAIZ = Path(__file__).resolve().parent.parent
PASTA_BENCH = RAIZ / "benchmarks" / "whisper_v1"
ROTEIRO = PASTA_BENCH / "texto_verdade.txt"

VOZ_TTS = "Microsoft Maria Desktop"
SNR_RUIDO_DB = 10.0
SEMENTE_RUIDO = 20261021
SR = 16000

# Matriz padrao: (dispositivo, compute_type). large-v3 em float16 ocupa ~3 GB; int8_float16 e
# a alternativa para GPUs de 4-6 GB. CPU usa int8 (float16 nao e suportado em CPU).
CONFIG_COMPUTE = {
    "cuda": ["float16", "int8_float16"],
    "cpu": ["int8"],
}
# int8_float16 so e medido para o maior modelo (onde a economia de VRAM importa)
MODELOS_INT8_GPU = {"large-v3"}

# Mesmos parametros em todos os modelos: o que muda e so o modelo/dispositivo.
PARAMS_TRANSCRICAO = dict(
    beam_size=5,
    temperature=0.0,
    condition_on_previous_text=False,
    vad_filter=False,
    word_timestamps=False,
)


def _pasta_audio():
    env = os.environ.get("OCR_BENCH_AUDIO_DIR")
    if env:
        return Path(env)
    if Path("D:/").exists():
        return Path("D:/Claude Temp/staging/ocr-whisper-bench")
    return Path(tempfile.gettempdir()) / "ocr-whisper-bench"


# ---------------------------------------------------------------------------
# Texto e metricas
# ---------------------------------------------------------------------------

def normalizar(texto):
    """Mesma normalizacao do laboratorio v5: minusculas, sem pontuacao, espacos colapsados."""
    t = texto.lower()
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def calcular_wer_cer(referencia, hipotese):
    """WER e CER (jiwer) apos normalizar ambos. Referencia vazia e erro, nunca 0."""
    import jiwer
    ref, hip = normalizar(referencia), normalizar(hipotese)
    if not ref:
        raise ValueError("referencia vazia: WER indefinido")
    if not hip:
        return dict(wer=1.0, cer=1.0, n_palavras_ref=len(ref.split()))
    return dict(wer=round(float(jiwer.wer(ref, hip)), 4), cer=round(float(jiwer.cer(ref, hip)), 4),
                n_palavras_ref=len(ref.split()))


def adicionar_ruido(x, snr_db, semente=SEMENTE_RUIDO):
    """Soma ruido gaussiano branco para atingir `snr_db` sobre a potencia media do sinal."""
    import numpy as np
    x = np.asarray(x, dtype=np.float64)
    p_sinal = float(np.mean(x ** 2))
    if p_sinal <= 0:
        raise ValueError("sinal sem energia")
    p_ruido = p_sinal / (10 ** (snr_db / 10.0))
    rng = np.random.default_rng(semente)
    y = x + rng.normal(0.0, math.sqrt(p_ruido), size=x.shape)
    pico = float(np.max(np.abs(y)))
    if pico > 0.99:
        y = y * (0.99 / pico)
    return y.astype(np.float32)


def snr_medido_db(limpo, ruidoso):
    import numpy as np
    limpo = np.asarray(limpo, dtype=np.float64)
    ruido = np.asarray(ruidoso, dtype=np.float64) - limpo
    return 10 * math.log10(float(np.mean(limpo ** 2)) / float(np.mean(ruido ** 2)))


# ---------------------------------------------------------------------------
# Audio sintetico
# ---------------------------------------------------------------------------

def _ffmpeg():
    sys.path.insert(0, str(RAIZ / "scripts"))
    from extrator_audio_v4 import ffmpeg_bin
    return ffmpeg_bin()


def sintetizar_sapi(texto, destino_wav, voz=VOZ_TTS):
    """Fala `texto` com a voz SAPI local e grava WAV 16 kHz mono. So Windows."""
    if platform.system() != "Windows":
        raise RuntimeError("sintese SAPI so existe no Windows; forneca --audio/--referencia")
    destino_wav = Path(destino_wav)
    destino_wav.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src, bruto = Path(tmp) / "texto.txt", Path(tmp) / "bruto.wav"
        src.write_text(texto, encoding="utf-8")
        ps = ("Add-Type -AssemblyName System.Speech; "
              "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
              "$s.SelectVoice($env:BENCH_VOZ); $s.SetOutputToWaveFile($env:BENCH_DST); "
              "$s.Speak([IO.File]::ReadAllText($env:BENCH_SRC, [Text.Encoding]::UTF8)); $s.Dispose()")
        env = dict(os.environ, BENCH_VOZ=voz, BENCH_DST=str(bruto), BENCH_SRC=str(src))
        r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps],
                           env=env, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        if r.returncode != 0 or not bruto.exists():
            raise RuntimeError(f"falha na sintese SAPI (voz '{voz}'): {r.stderr.strip()[:300]}")
        subprocess.run([_ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-i", str(bruto),
                        "-ac", "1", "-ar", str(SR), str(destino_wav)], check=True)
    return destino_wav


def preparar_audios(condicoes, pasta=None, regenerar=False):
    """Garante os WAVs de cada condicao e devolve {condicao: Path}. Roteiro vem do arquivo versionado."""
    import soundfile as sf
    pasta = Path(pasta or _pasta_audio())
    pasta.mkdir(parents=True, exist_ok=True)
    texto = ROTEIRO.read_text(encoding="utf-8")
    limpo = pasta / "sintetico_limpo.wav"
    if regenerar or not limpo.exists():
        sintetizar_sapi(texto, limpo)
    saida = {"limpo": limpo}
    if any(c.startswith("ruido") for c in condicoes):
        x, sr = sf.read(str(limpo), dtype="float32")
        ruidoso = pasta / f"sintetico_ruido_{int(SNR_RUIDO_DB)}db.wav"
        if regenerar or not ruidoso.exists():
            sf.write(str(ruidoso), adicionar_ruido(x, SNR_RUIDO_DB), sr)
        saida[f"ruido_{int(SNR_RUIDO_DB)}db"] = ruidoso
    return saida


# ---------------------------------------------------------------------------
# Monitor de recursos
# ---------------------------------------------------------------------------

def _amostra_vram_mib():
    """Memoria de GPU usada no dispositivo 0, via NVML. None se indisponivel."""
    try:
        import pynvml
        pynvml.nvmlInit()
        h = pynvml.nvmlDeviceGetHandleByIndex(0)
        return pynvml.nvmlDeviceGetMemoryInfo(h).used / 2 ** 20
    except Exception:
        return None


def _amostra_ram_mib():
    try:
        import psutil
        return psutil.Process().memory_info().rss / 2 ** 20
    except Exception:
        return None


class MonitorRecursos:
    """Amostra VRAM (nivel do dispositivo) e RAM (nivel do processo) em thread.

    O pico de VRAM e relatado como DELTA sobre a linha de base medida antes de carregar o
    modelo, porque o NVML no Windows (WDDM) nao separa memoria por processo e outros programas
    ocupam a GPU (navegador, desktop). O valor absoluto tambem e guardado.
    """

    def __init__(self, intervalo=0.05, amostra_vram=_amostra_vram_mib, amostra_ram=_amostra_ram_mib):
        self.intervalo, self._vram, self._ram = intervalo, amostra_vram, amostra_ram
        self.vram_base = self.vram_pico = self.ram_pico = None
        self._parar = threading.Event()
        self._thread = None

    def _amostrar(self):
        v, r = self._vram(), self._ram()
        if v is not None:
            self.vram_pico = v if self.vram_pico is None else max(self.vram_pico, v)
        if r is not None:
            self.ram_pico = r if self.ram_pico is None else max(self.ram_pico, r)

    def iniciar(self):
        self.vram_base = self._vram()
        self._amostrar()
        self._parar.clear()

        def laco():
            while not self._parar.wait(self.intervalo):
                self._amostrar()
        self._thread = threading.Thread(target=laco, daemon=True)
        self._thread.start()
        return self

    def parar(self):
        self._parar.set()
        if self._thread:
            self._thread.join(timeout=2)
        self._amostrar()
        delta = None
        if self.vram_base is not None and self.vram_pico is not None:
            delta = max(0.0, self.vram_pico - self.vram_base)
        return dict(vram_base_mib=_r(self.vram_base), vram_pico_abs_mib=_r(self.vram_pico),
                    vram_pico_delta_mib=_r(delta), ram_pico_mib=_r(self.ram_pico))


def _r(v, n=0):
    return None if v is None else round(float(v), n)


# ---------------------------------------------------------------------------
# Carga externa (a maquina precisa estar ociosa para a medicao valer)
# ---------------------------------------------------------------------------

LIMITE_CPU_PCT = 25.0       # CPU acima disso antes de comecar = outro trabalho competindo
LIMITE_GPU_PCT = 15.0       # utilizacao de GPU acima disso antes de carregar o modelo
LIMITE_VRAM_BASE_MIB = 3000.0  # desktop costuma ocupar 1-2 GiB; acima disso ha outro processo na GPU


def _carga_externa(intervalo=1.0):
    """Instantaneo da maquina ANTES de carregar o modelo: CPU %, utilizacao de GPU % e VRAM usada."""
    out = dict(cpu_pct=None, gpu_pct=None, vram_usada_mib=None)
    try:
        import psutil
        out["cpu_pct"] = float(psutil.cpu_percent(interval=intervalo))
    except Exception:
        pass
    try:
        import pynvml
        pynvml.nvmlInit()
        h = pynvml.nvmlDeviceGetHandleByIndex(0)
        out["gpu_pct"] = float(pynvml.nvmlDeviceGetUtilizationRates(h).gpu)
        out["vram_usada_mib"] = pynvml.nvmlDeviceGetMemoryInfo(h).used / 2 ** 20
    except Exception:
        pass
    return out


def carga_alta(carga, device):
    """True se a carga medida antes da execucao compromete a comparacao. None = sem medida (nao presume)."""
    cpu, gpu, vram = carga.get("cpu_pct"), carga.get("gpu_pct"), carga.get("vram_usada_mib")
    if cpu is not None and cpu > LIMITE_CPU_PCT:
        return True
    if device == "cuda":
        if gpu is not None and gpu > LIMITE_GPU_PCT:
            return True
        if vram is not None and vram > LIMITE_VRAM_BASE_MIB:
            return True
    return False


def esperar_ociosa(device, timeout_s, intervalo_s=20.0, consecutivas=2, carga=_carga_externa, dormir=time.sleep):
    """Espera ate `consecutivas` leituras seguidas abaixo dos limites. Devolve True se ficou ociosa."""
    t0, ok = time.monotonic(), 0
    while True:
        ok = ok + 1 if not carga_alta(carga(), device) else 0
        if ok >= consecutivas:
            return True
        if time.monotonic() - t0 >= timeout_s:
            return False
        dormir(intervalo_s)


# ---------------------------------------------------------------------------
# Medicao
# ---------------------------------------------------------------------------

def fabrica_whisper(modelo, device, compute_type):
    from faster_whisper import WhisperModel
    try:
        return WhisperModel(modelo, device=device, compute_type=compute_type, local_files_only=True)
    except Exception:
        return WhisperModel(modelo, device=device, compute_type=compute_type)


def _transcrever(modelo_obj, wav, idioma, params):
    segs, _info = modelo_obj.transcribe(str(wav), language=idioma, **params)
    return " ".join(s.text.strip() for s in segs).strip()


def _trecho_aquecimento(wav, segundos=5.0):
    import soundfile as sf
    x, sr = sf.read(str(wav), dtype="float32")
    destino = Path(wav).with_name(Path(wav).stem + "_aquecimento.wav")
    sf.write(str(destino), x[: int(sr * segundos)], sr)
    return destino


def medir_config(modelo, device, compute_type, wav, texto_ref, repeticoes=2, idioma="pt",
                 fabrica=fabrica_whisper, monitor_cls=MonitorRecursos, params=None, condicao="",
                 carga=_carga_externa):
    """Carrega o modelo, aquece, mede `repeticoes` transcricoes e calcula WER/CER.

    Antes de carregar, registra a carga externa da maquina (CPU/GPU/VRAM) e marca a linha com
    `carga_externa_alta` quando ela compromete a comparacao. Falha vira status 'ERRO' com a
    mensagem — nunca um numero inventado.
    """
    import soundfile as sf
    params = dict(PARAMS_TRANSCRICAO if params is None else params)
    info = sf.info(str(wav))
    duracao = info.frames / info.samplerate
    antes = carga()
    linha = dict(modelo=modelo, device=device, compute_type=compute_type, condicao=condicao,
                 duracao_audio_s=round(duracao, 2), repeticoes=repeticoes, status="OK", erro=None,
                 carga_cpu_pct=_r(antes.get("cpu_pct"), 1), carga_gpu_pct=_r(antes.get("gpu_pct"), 1),
                 carga_externa_alta=carga_alta(antes, device))
    mon = monitor_cls().iniciar()
    modelo_obj = None
    try:
        t0 = time.perf_counter()
        modelo_obj = fabrica(modelo, device, compute_type)
        linha["carga_modelo_s"] = round(time.perf_counter() - t0, 2)
        _transcrever(modelo_obj, _trecho_aquecimento(wav), idioma, params)  # aquecimento (kernels/cache)
        tempos, hip = [], ""
        for _ in range(max(1, repeticoes)):
            t0 = time.perf_counter()
            hip = _transcrever(modelo_obj, wav, idioma, params)
            tempos.append(time.perf_counter() - t0)
        media = statistics.mean(tempos)
        linha.update(latencia_media_s=round(media, 2), latencia_min_s=round(min(tempos), 2),
                     rtf=round(media / duracao, 4), **calcular_wer_cer(texto_ref, hip))
        linha["hipotese"] = hip
    except Exception as e:  # noqa: BLE001 - registrar a falha real, sem mascarar
        linha.update(status="ERRO", erro=f"{type(e).__name__}: {str(e)[:300]}")
    finally:
        modelo_obj = None
        gc.collect()
        recursos = mon.parar()
        time.sleep(0.5)
    if device != "cuda":
        recursos["vram_base_mib"] = recursos["vram_pico_abs_mib"] = recursos["vram_pico_delta_mib"] = None
    linha.update(recursos)
    return linha


def montar_matriz(modelos, dispositivos):
    """Lista (modelo, device, compute_type) respeitando a regra de int8_float16 so no maior modelo."""
    out = []
    for dev in dispositivos:
        for m in modelos:
            for ct in CONFIG_COMPUTE[dev]:
                if ct == "int8_float16" and m not in MODELOS_INT8_GPU:
                    continue
                out.append((m, dev, ct))
    return out


# ---------------------------------------------------------------------------
# Relatorio
# ---------------------------------------------------------------------------

def _gpu_info():
    try:
        import pynvml
        pynvml.nvmlInit()
        h = pynvml.nvmlDeviceGetHandleByIndex(0)
        nome = pynvml.nvmlDeviceGetName(h)
        nome = nome.decode() if isinstance(nome, bytes) else nome
        drv = pynvml.nvmlSystemGetDriverVersion()
        drv = drv.decode() if isinstance(drv, bytes) else drv
        return dict(gpu=nome, vram_total_mib=round(pynvml.nvmlDeviceGetMemoryInfo(h).total / 2 ** 20), driver=drv)
    except Exception:
        return dict(gpu=None, vram_total_mib=None, driver=None)


def _versao(pacote):
    try:
        from importlib.metadata import version
        return version(pacote)
    except Exception:
        return None


def coletar_meta(audios, texto_ref, repeticoes, repeticoes_cpu):
    meta = dict(
        data=datetime.now().isoformat(timespec="seconds"),
        python=platform.python_version(), sistema=platform.platform(),
        cpu=platform.processor(), nucleos=os.cpu_count(),
        faster_whisper=_versao("faster-whisper"), ctranslate2=_versao("ctranslate2"), jiwer=_versao("jiwer"),
        voz_tts=VOZ_TTS, snr_ruido_db=SNR_RUIDO_DB, semente_ruido=SEMENTE_RUIDO,
        roteiro_sha256=hashlib.sha256(texto_ref.encode("utf-8")).hexdigest()[:16],
        palavras_roteiro=len(normalizar(texto_ref).split()),
        params_transcricao=PARAMS_TRANSCRICAO, repeticoes_gpu=repeticoes, repeticoes_cpu=repeticoes_cpu,
        audios={k: dict(arquivo=Path(v).name,
                        sha256=hashlib.sha256(Path(v).read_bytes()).hexdigest()[:16]) for k, v in audios.items()},
        **_gpu_info(),
    )
    return meta


COLUNAS_CSV = ["modelo", "device", "compute_type", "condicao", "duracao_audio_s", "repeticoes", "status",
               "carga_modelo_s", "latencia_media_s", "latencia_min_s", "rtf", "wer", "cer", "n_palavras_ref",
               "vram_base_mib", "vram_pico_abs_mib", "vram_pico_delta_mib", "ram_pico_mib",
               "carga_cpu_pct", "carga_gpu_pct", "carga_externa_alta", "erro"]


def gravar_resultados(linhas, meta, pasta=PASTA_BENCH):
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    sem_hip = [{k: v for k, v in l.items() if k != "hipotese"} for l in linhas]
    (pasta / "resultados.json").write_text(
        json.dumps(dict(meta=meta, linhas=sem_hip), ensure_ascii=False, indent=2), encoding="utf-8")
    (pasta / "hipoteses.json").write_text(json.dumps(
        [dict(modelo=l["modelo"], device=l["device"], compute_type=l["compute_type"], condicao=l["condicao"],
              hipotese=l.get("hipotese")) for l in linhas], ensure_ascii=False, indent=2), encoding="utf-8")
    with open(pasta / "resultados.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS_CSV, extrasaction="ignore")
        w.writeheader()
        w.writerows(sem_hip)
    return pasta


def _fmt(v, nd=2, suf=""):
    return "—" if v is None else (f"{v:.{nd}f}{suf}" if isinstance(v, float) else f"{v}{suf}")


def tabela_markdown(linhas):
    cab = ("| Modelo | Disp. | Compute | Condição | WER | CER | RTF | Latência média (s) | Carga (s) "
           "| VRAM pico Δ (MiB) | RAM pico (MiB) | Carga externa antes (CPU%/GPU%) | Status |")
    out = [cab, "|" + "---|" * 13]
    for l in linhas:
        alta = l.get("carga_externa_alta")
        carga = "—" if l.get("carga_cpu_pct") is None and l.get("carga_gpu_pct") is None else \
            f"{_fmt(l.get('carga_cpu_pct'), 0)}/{_fmt(l.get('carga_gpu_pct'), 0)}" + (" ⚠ alta" if alta else "")
        out.append("| {m} | {d} | {c} | {co} | {w} | {ce} | {r} | {la} | {ca} | {v} | {ra} | {cg} | {s} |".format(
            m=l["modelo"], d=l["device"], c=l["compute_type"], co=l["condicao"],
            w=_fmt(l.get("wer"), 3), ce=_fmt(l.get("cer"), 3), r=_fmt(l.get("rtf"), 3),
            la=_fmt(l.get("latencia_media_s")), ca=_fmt(l.get("carga_modelo_s")),
            v=_fmt(l.get("vram_pico_delta_mib")), ra=_fmt(l.get("ram_pico_mib")), cg=carga,
            s=l["status"] if l["status"] == "OK" else f"ERRO ({l.get('erro')})"))
    return "\n".join(out)


def gerar_grafico(linhas, destino):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ok = [l for l in linhas if l["status"] == "OK"]
    if not ok:
        return None
    rot = lambda l: f"{l['modelo']}\n{l['device']}/{l['compute_type']}"
    chaves = list(dict.fromkeys(rot(l) for l in ok))
    condicoes = list(dict.fromkeys(l["condicao"] for l in ok))
    largura = 0.8 / max(1, len(condicoes))
    fig, eixos = plt.subplots(1, 3, figsize=(17, 5.2))
    for ax, campo, titulo, log in ((eixos[0], "wer", "WER (menor é melhor)", False),
                                   (eixos[1], "rtf", "RTF = tempo / duração do áudio (menor é mais rápido)", True),
                                   (eixos[2], "vram_pico_delta_mib", "Pico de VRAM Δ (MiB, só GPU)", False)):
        for j, cond in enumerate(condicoes):
            vals = []
            for k in chaves:
                v = next((l.get(campo) for l in ok if rot(l) == k and l["condicao"] == cond), None)
                vals.append(0 if v is None else v)
            ax.bar([i + j * largura for i in range(len(chaves))], vals, largura, label=cond)
        ax.set_xticks([i + largura * (len(condicoes) - 1) / 2 for i in range(len(chaves))])
        ax.set_xticklabels(chaves, fontsize=7)
        ax.set_title(titulo, fontsize=10)
        if log:
            ax.set_yscale("log")
        ax.grid(axis="y", alpha=0.3)
    eixos[0].legend(fontsize=8)
    fig.suptitle("Benchmark Whisper v1 — áudio sintético com texto-verdade conhecido", fontsize=11)
    fig.tight_layout()
    fig.savefig(destino, dpi=130)
    plt.close(fig)
    return destino


def gerar_relatorio_md(linhas, meta, destino):
    ok = [l for l in linhas if l["status"] == "OK"]
    partes = [
        "# Benchmark Whisper v1 — resultados medidos", "",
        f"Executado em {meta['data']} · faster-whisper {meta['faster_whisper']} · ctranslate2 "
        f"{meta['ctranslate2']} · {meta.get('gpu') or 'sem GPU'} "
        f"({meta.get('vram_total_mib')} MiB, driver {meta.get('driver')}) · CPU {meta['nucleos']} núcleos.", "",
        "## Como ler (limites honestos)", "",
        "- **Áudio sintético** (voz SAPI local `%s`) com roteiro de %d palavras. WER/CER aqui comparam os modelos "
        "entre si numa fala limpa e regular; **não** representam fala espontânea de reunião." % (
            meta["voz_tts"], meta["palavras_roteiro"]),
        "- **RTF** = latência média / duração do áudio (RTF < 1 é mais rápido que tempo real). "
        "GPU: %d repetição(ões) medida(s) após aquecimento; CPU: %s." % (
            meta["repeticoes_gpu"], meta["repeticoes_cpu"]),
        "- **VRAM pico Δ** é o pico do dispositivo menos a linha de base antes de carregar o modelo "
        "(NVML no Windows não separa por processo); inclui o crescimento de cache durante a inferência.",
        "- Parâmetros iguais para todos os modelos: " + json.dumps(meta["params_transcricao"]) + ".",
        "- `int8_float16` só foi medido em `large-v3`; CPU usa `int8`.",
        "- **Carga externa:** antes de cada configuração mede-se CPU %, utilização de GPU % e VRAM usada. "
        f"Acima de {LIMITE_CPU_PCT:.0f}% de CPU, {LIMITE_GPU_PCT:.0f}% de GPU ou {LIMITE_VRAM_BASE_MIB:.0f} MiB "
        "de VRAM em uso a linha recebe **⚠ alta** — outro trabalho competia pela máquina e o RTF/latência dessa "
        "linha **não deve ser usado para comparar modelos**. A medição é um instantâneo: carga que começa "
        "durante a execução não é detectada.", ""]
    alta = [l for l in linhas if l.get("carga_externa_alta")]
    if alta:
        partes += [f"> ⚠ {len(alta)} de {len(linhas)} linhas foram medidas com carga externa alta; "
                   "refaça com `--esperar-ocioso` numa máquina ociosa antes de citar RTF/latência.", ""]
    partes += ["## Tabela", "", tabela_markdown(linhas), ""]
    erros = [l for l in linhas if l["status"] != "OK"]
    if erros:
        partes += ["## Configurações que falharam (não entram nos gráficos)", ""] + [
            f"- {l['modelo']} {l['device']}/{l['compute_type']} {l['condicao']}: {l['erro']}" for l in erros] + [""]
    if ok:
        mais_rapida = min(ok, key=lambda l: l["rtf"])
        partes += ["## Leitura rápida (derivada dos números acima)", "",
                   f"- Menor RTF: {mais_rapida['modelo']} {mais_rapida['device']}/{mais_rapida['compute_type']} "
                   f"({mais_rapida['rtf']:.3f}, condição {mais_rapida['condicao']}).", ""]
    partes += ["![gráfico](benchmark_whisper_v1.png)", ""]
    Path(destino).write_text("\n".join(partes), encoding="utf-8")
    return destino


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description="Benchmark faster-whisper por tamanho e dispositivo")
    ap.add_argument("--modelos", nargs="+", default=["small", "medium", "large-v3"])
    ap.add_argument("--dispositivos", nargs="+", default=["cuda", "cpu"], choices=["cuda", "cpu"])
    ap.add_argument("--condicoes", nargs="+", default=["limpo", f"ruido_{int(SNR_RUIDO_DB)}db"])
    ap.add_argument("--repeticoes", type=int, default=2, help="repeticoes medidas em GPU")
    ap.add_argument("--repeticoes-cpu", type=int, default=1, help="repeticoes medidas em CPU")
    ap.add_argument("--cpu-todas-condicoes", action="store_true",
                    help="por padrao a CPU so mede a condicao 'limpo' (tempo)")
    ap.add_argument("--audio", help="audio real em vez do sintetico (exige --referencia)")
    ap.add_argument("--referencia", help="transcricao revisada por humano do --audio")
    ap.add_argument("--saida", default=str(PASTA_BENCH))
    ap.add_argument("--regenerar-audio", action="store_true")
    ap.add_argument("--so-audio", action="store_true")
    ap.add_argument("--esperar-ocioso", type=float, default=0.0, metavar="MIN",
                    help="antes de cada configuracao, espera ate MIN minutos a CPU/GPU ficarem ociosas; "
                         "se nao ficarem, mede mesmo assim e marca a linha com carga_externa_alta")
    a = ap.parse_args(argv)

    if bool(a.audio) != bool(a.referencia):
        ap.error("--audio e --referencia andam juntos")
    if a.audio:
        audios = {"real": Path(a.audio)}
        texto_ref = Path(a.referencia).read_text(encoding="utf-8")
    else:
        audios = preparar_audios(a.condicoes, regenerar=a.regenerar_audio)
        texto_ref = ROTEIRO.read_text(encoding="utf-8")
    print("[OK] audios:", {k: str(v) for k, v in audios.items()})
    if a.so_audio:
        return 0

    linhas = []
    for modelo, dev, ct in montar_matriz(a.modelos, a.dispositivos):
        for cond, wav in audios.items():
            if dev == "cpu" and cond != "limpo" and cond != "real" and not a.cpu_todas_condicoes:
                continue
            if a.esperar_ocioso > 0:
                ociosa = esperar_ociosa(dev, a.esperar_ocioso * 60)
                print(f"[..] maquina ociosa: {ociosa}", flush=True)
            print(f"[..] {modelo} {dev}/{ct} {cond}", flush=True)
            linha = medir_config(modelo, dev, ct, wav, texto_ref,
                                 repeticoes=a.repeticoes if dev == "cuda" else a.repeticoes_cpu, condicao=cond)
            print(f"     -> {linha['status']} rtf={linha.get('rtf')} wer={linha.get('wer')} "
                  f"vram_d={linha.get('vram_pico_delta_mib')} {linha.get('erro') or ''}", flush=True)
            linhas.append(linha)
            gravar_resultados(linhas, coletar_meta(audios, texto_ref, a.repeticoes, a.repeticoes_cpu), a.saida)

    meta = coletar_meta(audios, texto_ref, a.repeticoes, a.repeticoes_cpu)
    pasta = gravar_resultados(linhas, meta, a.saida)
    gerar_grafico(linhas, pasta / "benchmark_whisper_v1.png")
    gerar_relatorio_md(linhas, meta, pasta / "RELATORIO.md")
    print(f"[OK] resultados em {pasta}")
    return 0 if all(l["status"] == "OK" for l in linhas) else 1


if __name__ == "__main__":
    sys.exit(main())
