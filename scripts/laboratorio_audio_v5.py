"""
Laboratorio de Audio v5 — compara tratamentos de sinal antes da transcricao.

Familias testadas nos mesmos trechos e avaliadas pelo mesmo Whisper (large-v3, modo preciso do v4):
  - DSP classico em Python: Wiener na STFT, wavelet (PyWavelets), EMD, VMD, spectral gating
  - MATLAB R2023a (Engine): wdenoise, VMD por quadros, Wiener com detectSpeech
  - GNU Octave: Wiener com STFT propria, wavelet LTFAT
  - Redes neurais de realce: DeepFilterNet3, Demucs (voz), MetricGAN+, SepFormer, MossFormer2, FRCRN, MossFormerGAN
  - Pos-processamento: diarizacao (ECAPA + clustering; pyannote se houver HF_TOKEN), alinhamento WhisperX

Uso:
    python scripts/laboratorio_audio_v5.py                      # todos os metodos, 4 trechos padrao
    python scripts/laboratorio_audio_v5.py --metodos nenhum voz_v4 nn_deepfilternet3 --trechos limpo_min9
    python scripts/laboratorio_audio_v5.py --listar
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path

import numpy as np
import soundfile as sf

# torch/ctranslate2 antes de qualquer import de matlab.engine: as DLLs do MATLAB carregadas primeiro
# impedem o c10.dll do torch de inicializar (WinError 1114)
try:
    import ctranslate2  # noqa: F401
    import torch  # noqa: F401
except ImportError:
    pass

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extrator_audio_v4 as v4  # noqa: E402

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

RAIZ = Path(__file__).resolve().parent.parent
PASTA_LAB = RAIZ / "saida_transcricao" / "laboratorio_v5"
MODELOS_DIR = Path(os.environ.get("AUDIO_LAB_MODELOS", Path.home() / ".cache" / "audio_lab_v5"))
SR = 16000
ENTRADA_PADRAO = RAIZ / "tessdata" / "WhatsApp Audio 2026-10-07 at 17.13.56.mp4"
TRECHOS_PADRAO = {
    "inicio_ruidoso": (0, 60),       # conversa paralela + abertura (pior confianca no v4)
    "dificil_min69": (4140, 60),     # minuto 69: segundo pior
    "tipico_min30": (1800, 60),      # trecho tipico
    "limpo_min9": (540, 60),         # controle: melhor minuto (metodo nao pode piorar aqui)
}
OCTAVE_CLI = os.environ.get("OCTAVE_EXECUTABLE") or str(
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "GNU Octave" / "Octave-11.3.0" / "mingw64" / "bin" / "octave-cli.exe")


# ---------------------------------------------------------------------------
# E/S
# ---------------------------------------------------------------------------

def ler(caminho, sr=SR):
    x, s = sf.read(caminho, dtype="float32", always_2d=True)
    x = x.mean(axis=1)
    if s != sr:
        import librosa
        x = librosa.resample(x, orig_sr=s, target_sr=sr)
    return x.astype("float32")


def gravar(caminho, x, sr=SR):
    x = np.asarray(x, dtype="float32").reshape(-1)
    pico = float(np.max(np.abs(x))) if x.size else 0.0
    if pico > 1.0:
        x = x / pico
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    sf.write(caminho, x, sr, subtype="PCM_16")


def _resample(x, de, para):
    if de == para:
        return x
    import librosa
    return librosa.resample(np.asarray(x, dtype="float32"), orig_sr=de, target_sr=para)


def _liberar_gpu():
    import gc
    gc.collect()
    try:
        import torch
        torch.cuda.empty_cache()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# DSP classico em Python
# ---------------------------------------------------------------------------

def _wiener_dd(x, sr, n_fft=512, hop=128, alpha=0.98, g_min=0.1, pct_ruido=10):
    """Wiener com SNR a priori decision-directed (Ephraim-Malah); ruido = quadros de menor energia."""
    from scipy.signal import stft, istft
    _, _, S = stft(x, sr, window="hann", nperseg=n_fft, noverlap=n_fft - hop)
    P = np.abs(S) ** 2
    e = P.sum(axis=0)
    ruido = P[:, e <= np.percentile(e, pct_ruido)].mean(axis=1) + 1e-12
    G = np.empty_like(P)
    g_prev, p_prev = np.ones(P.shape[0]), P[:, 0]
    for t in range(P.shape[1]):
        gamma = P[:, t] / ruido
        xi = alpha * g_prev ** 2 * p_prev / ruido + (1 - alpha) * np.maximum(gamma - 1, 0)
        g = np.maximum(xi / (1 + xi), g_min)
        G[:, t], g_prev, p_prev = g, g, P[:, t]
    _, y = istft(S * G, sr, window="hann", nperseg=n_fft, noverlap=n_fft - hop)
    return y[: len(x)]


def py_wiener_dd(entrada, saida):
    x = ler(entrada)
    gravar(saida, _wiener_dd(x, SR))


def py_wavelet_bayes(entrada, saida, wavelet="sym8", nivel=6):
    """Quebra em sub-bandas wavelet, limiar BayesShrink suave por nivel, reconstroi."""
    import pywt
    x = ler(entrada)
    c = pywt.wavedec(x, wavelet, level=nivel)
    sigma = np.median(np.abs(c[-1])) / 0.6745
    for k in range(1, len(c)):
        t = sigma ** 2 / np.sqrt(max(np.var(c[k]) - sigma ** 2, 1e-12))
        c[k] = pywt.threshold(c[k], t, mode="soft")
    gravar(saida, pywt.waverec(c, wavelet)[: len(x)])


def _ola(x, sr, quadro_s, processa):
    """Overlap-add com janela de Hann (50%): processa(quadro) -> quadro reconstruido."""
    L = int(quadro_s * sr)
    H = L // 2
    w = np.hanning(L + 1)[:-1].astype("float32")
    xp = np.concatenate([np.zeros(L, "float32"), x, np.zeros(L, "float32")])
    y = np.zeros_like(xp)
    ws = np.zeros_like(xp)
    for i in range(0, len(xp) - L + 1, H):
        seg = xp[i:i + L] * w
        ws[i:i + L] += w ** 2
        if np.sqrt(np.mean(seg ** 2)) < 1e-5:
            continue
        y[i:i + L] += processa(seg) * w
    return (y / np.maximum(ws, 1e-3))[L:L + len(x)]


def _freq_central(sinal, sr):
    spec = np.abs(np.fft.rfft(sinal)) ** 2
    f = np.fft.rfftfreq(len(sinal), 1 / sr)
    return float((f * spec).sum() / (spec.sum() + 1e-12))


def py_emd(entrada, saida, f_min=80, f_max=4000):
    """EMD por quadros de 1 s: mantem so as IMFs com frequencia central na faixa da voz."""
    from PyEMD import EMD
    emd = EMD()
    x = ler(entrada)

    def proc(seg):
        imfs = emd.emd(seg.astype("float64"), max_imf=8)
        manter = [imf for imf in imfs if f_min <= _freq_central(imf, SR) <= f_max]
        return np.sum(manter, axis=0).astype("float32") if manter else np.zeros_like(seg)

    gravar(saida, _ola(x, SR, 1.0, proc))


def py_vmd(entrada, saida, k=6, f_min=80, f_max=4000):
    """VMD por quadros de 0,5 s: K modos de banda estreita, soma os modos da faixa da voz."""
    from vmdpy import VMD
    x = ler(entrada)

    def proc(seg):
        n = len(seg) - len(seg) % 2
        u, _, omega = VMD(seg[:n].astype("float64"), 2000, 0.0, k, 0, 1, 1e-6)
        fc = omega[-1] * SR
        manter = (fc >= f_min) & (fc <= f_max)
        out = np.zeros_like(seg)
        if manter.any():
            out[:u.shape[1]] = u[manter].sum(axis=0)
        return out

    gravar(saida, _ola(x, SR, 0.5, proc))


def py_noisereduce(entrada, saida):
    import noisereduce as nr
    x = ler(entrada)
    gravar(saida, nr.reduce_noise(y=x, sr=SR, stationary=False, prop_decrease=0.8))


def voz_v4(entrada, saida):
    """Cadeia FFmpeg do v4 (passa-alta 100 Hz + compressor + limitador) — referencia."""
    cmd = [v4.ffmpeg_bin(), "-y", "-loglevel", "error", "-i", entrada, "-ac", "1", "-ar", str(SR),
           "-af", v4.CADEIAS_TRATAMENTO["voz"], saida]
    subprocess.run(cmd, check=True)


def nenhum(entrada, saida):
    shutil.copyfile(entrada, saida)


# ---------------------------------------------------------------------------
# MATLAB (Engine, uma sessao por processo) e Octave (octave-cli)
# ---------------------------------------------------------------------------

_ENG = None


def matlab_engine():
    global _ENG
    if _ENG is None:
        # torch/ctranslate2 ANTES do MATLAB: se a Engine sobe primeiro, as DLLs dela (MKL/OpenMP) impedem
        # o c10.dll do torch de inicializar (WinError 1114) e toda transcricao seguinte falha
        import ctranslate2  # noqa: F401
        import torch  # noqa: F401
        import matlab.engine
        t0 = time.time()
        _ENG = matlab.engine.start_matlab("-nodesktop -nosplash")
        _ENG.addpath(str(RAIZ / "scripts" / "matlab"), nargout=0)
        print(f"[MATLAB] engine pronta em {time.time() - t0:.0f}s")
    return _ENG


def fechar_matlab():
    global _ENG
    if _ENG is not None:
        try:
            _ENG.quit()
        except Exception:
            pass   # processo ja morreu
        _ENG = None


def _matlab(funcao):
    def f(entrada, saida):
        import io
        for tentativa in (1, 2):    # a sessao MATLAB pode morrer em execucoes longas: reinicia uma vez
            err = io.StringIO()
            try:
                getattr(matlab_engine(), funcao)(str(entrada), str(saida), nargout=0,
                                                 stdout=io.StringIO(), stderr=err)
                return
            except Exception as e:
                fechar_matlab()
                if tentativa == 2:
                    raise RuntimeError(f"{e} | MATLAB: {err.getvalue()[-400:]}") from e
    f.__name__ = f"matlab_{funcao}"
    return f


PASTA_ASCII = Path(tempfile.gettempdir()) / "laboratorio_v5"   # Octave/libsndfile no Windows nao abre caminhos com acento


def _octave(funcao):
    def f(entrada, saida):
        os.makedirs(PASTA_ASCII, exist_ok=True)
        tmp_in, tmp_out = PASTA_ASCII / f"_oct_in_{os.getpid()}.wav", PASTA_ASCII / f"_oct_out_{os.getpid()}.wav"
        shutil.copyfile(entrada, tmp_in)
        pasta = str(RAIZ / "scripts" / "octave").replace("\\", "/")
        cmd = [OCTAVE_CLI, "--no-gui", "--quiet", "--eval",
               f"addpath('{pasta}'); {funcao}('{tmp_in.as_posix()}', '{tmp_out.as_posix()}')"]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        try:
            if not tmp_out.exists():
                raise RuntimeError(f"Octave falhou: {p.stderr[-500:]}")
            shutil.copyfile(tmp_out, saida)
        finally:
            for t in (tmp_in, tmp_out):
                if t.exists():
                    t.unlink()
    f.__name__ = f"octave_{funcao}"
    return f


# ---------------------------------------------------------------------------
# Redes neurais de realce de fala
# ---------------------------------------------------------------------------

_NN = {}


def _permitir_checkpoints_oficiais():
    # checkpoints oficiais (Meta/Alibaba) gravam objetos alem de tensores; torch>=2.6 bloqueia por padrao
    os.environ["TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD"] = "1"


def _shim_torchaudio_backend():
    """DeepFilterNet importa torchaudio.backend.common, removido no torchaudio 2.x recente."""
    if "torchaudio.backend.common" in sys.modules:
        return
    import torchaudio  # noqa: F401
    b = types.ModuleType("torchaudio.backend")
    c = types.ModuleType("torchaudio.backend.common")

    class AudioMetaData:
        def __init__(self, sample_rate=0, num_frames=0, num_channels=0, bits_per_sample=0, encoding=""):
            self.sample_rate, self.num_frames, self.num_channels = sample_rate, num_frames, num_channels
            self.bits_per_sample, self.encoding = bits_per_sample, encoding

    c.AudioMetaData = AudioMetaData
    b.common = c
    sys.modules["torchaudio.backend"] = b
    sys.modules["torchaudio.backend.common"] = c


def nn_deepfilternet3(entrada, saida):
    import torch
    _shim_torchaudio_backend()
    _permitir_checkpoints_oficiais()
    from df.enhance import enhance, init_df
    if "df" not in _NN:
        _NN["df"] = init_df(log_level="ERROR")
    model, state, _ = _NN["df"]
    x48 = _resample(ler(entrada), SR, state.sr())
    with torch.no_grad():
        y = enhance(model, state, torch.from_numpy(x48).unsqueeze(0))
    gravar(saida, _resample(y.squeeze(0).cpu().numpy(), state.sr(), SR))


def nn_demucs_vocals(entrada, saida):
    import torch
    _permitir_checkpoints_oficiais()
    from demucs.api import Separator
    if "demucs" not in _NN:
        _NN["demucs"] = Separator(model="htdemucs", device="cuda" if torch.cuda.is_available() else "cpu",
                                  segment=7.8, progress=False)
    sep = _NN["demucs"]
    x = _resample(ler(entrada), SR, sep.samplerate)
    wav = torch.from_numpy(np.stack([x, x]))
    _, fontes = sep.separate_tensor(wav, sep.samplerate)
    voz = fontes["vocals"].mean(dim=0).cpu().numpy()
    gravar(saida, _resample(voz, sep.samplerate, SR))


def _speechbrain(classe, fonte):
    from speechbrain.utils.fetching import LocalStrategy
    import torch
    chave = f"sb:{fonte}"
    if chave not in _NN:
        _NN[chave] = classe.from_hparams(
            source=fonte, savedir=str(MODELOS_DIR / "speechbrain" / fonte.split("/")[-1]),
            run_opts={"device": "cuda" if torch.cuda.is_available() else "cpu"},
            local_strategy=LocalStrategy.COPY)
    return _NN[chave]


def _por_blocos(x, bloco_s, fn, casar_rms=False):
    """Processa em blocos. casar_rms: modelos treinados com perda invariante a escala (SI-SNR) devolvem
    ganho arbitrario por bloco; reescala cada saida para o RMS do bloco de entrada."""
    n = int(bloco_s * SR)
    saidas = []
    for i in range(0, len(x), n):
        b = x[i:i + n]
        y = np.asarray(fn(b), dtype="float32")[: len(b)]
        if casar_rms:
            ry = np.sqrt(np.mean(y ** 2)) + 1e-9
            y = y * (np.sqrt(np.mean(b ** 2)) / ry)
        saidas.append(y)
    return np.concatenate(saidas)[: len(x)]


def _controle_dither(semente, db_abaixo=50):
    """Controle de instabilidade: original + ruido branco imperceptivel (db_abaixo do RMS).
    A variacao das metricas entre sementes e o piso de ruido da comparacao."""
    def f(entrada, saida):
        x = ler(entrada)
        rng = np.random.default_rng(semente)
        rms = np.sqrt(np.mean(x ** 2))
        gravar(saida, x + rng.standard_normal(len(x)).astype("float32") * rms * 10 ** (-db_abaixo / 20))
    f.__name__ = f"controle_dither_s{semente}"
    return f


def nn_metricgan_plus(entrada, saida):
    import torch
    from speechbrain.inference.enhancement import SpectralMaskEnhancement
    m = _speechbrain(SpectralMaskEnhancement, "speechbrain/metricgan-plus-voicebank")

    def fn(b):
        with torch.no_grad():
            t = torch.from_numpy(b).unsqueeze(0).to(m.device)
            return m.enhance_batch(t, lengths=torch.tensor([1.0], device=m.device)).squeeze(0).cpu().numpy()

    gravar(saida, _por_blocos(ler(entrada), 20, fn, casar_rms=True))


def nn_sepformer_enh(entrada, saida):
    import torch
    from speechbrain.inference.separation import SepformerSeparation
    m = _speechbrain(SepformerSeparation, "speechbrain/sepformer-wham16k-enhancement")

    def fn(b):
        with torch.no_grad():
            return m.separate_batch(torch.from_numpy(b).unsqueeze(0).to(m.device))[0, :, 0].cpu().numpy()

    gravar(saida, _por_blocos(ler(entrada), 10, fn, casar_rms=True))


def _clearvoice(tarefa, modelo):
    from clearvoice import ClearVoice
    chave = f"cv:{modelo}"
    if chave not in _NN:
        _permitir_checkpoints_oficiais()
        os.makedirs(MODELOS_DIR / "clearvoice", exist_ok=True)
        anterior = os.getcwd()
        os.chdir(MODELOS_DIR / "clearvoice")   # ClearVoice baixa checkpoints em ./checkpoints
        try:
            _NN[chave] = ClearVoice(task=tarefa, model_names=[modelo])
        finally:
            os.chdir(anterior)
    return _NN[chave]


def _sr_modelo_clearvoice(modelo):
    return 48000 if "48K" in modelo else 16000


def _cv_enh(modelo):
    def f(entrada, saida):
        cv = _clearvoice("speech_enhancement", modelo)
        sr_m = _sr_modelo_clearvoice(modelo)
        tmp = str(Path(saida).with_suffix(f".in{sr_m}.wav"))
        gravar(tmp, _resample(ler(entrada), SR, sr_m), sr_m)
        anterior = os.getcwd()
        os.chdir(MODELOS_DIR / "clearvoice")
        try:
            y = cv(input_path=tmp, online_write=False)
        finally:
            os.chdir(anterior)
            os.remove(tmp)
        y = np.asarray(y, dtype="float32").reshape(-1)
        gravar(saida, _resample(y, sr_m, SR))
    f.__name__ = f"nn_{modelo.lower()}"
    return f


def separar_mossformer2(entrada, pasta_saida):
    """Separacao de 2 fontes (MossFormer2_SS_16K). Retorna lista de WAVs (experimental: reuniao tem >2 vozes)."""
    cv = _clearvoice("speech_separation", "MossFormer2_SS_16K")
    anterior = os.getcwd()
    os.chdir(MODELOS_DIR / "clearvoice")
    try:
        out = cv(input_path=str(entrada), online_write=False)
    finally:
        os.chdir(anterior)
    fontes = out if isinstance(out, (list, tuple)) else [out[i] for i in range(np.asarray(out).shape[0])]
    caminhos = []
    for i, y in enumerate(fontes, 1):
        p = os.path.join(pasta_saida, f"{Path(entrada).stem}_fonte{i}.wav")
        gravar(p, np.asarray(y, dtype="float32").reshape(-1))
        caminhos.append(p)
    return caminhos


def liberar_modelos_neurais():
    _NN.clear()
    _liberar_gpu()


# ---------------------------------------------------------------------------
# Registro de metodos
# ---------------------------------------------------------------------------

METODOS = {
    "nenhum": ("base", "audio bruto 16 kHz mono", nenhum),
    "controle_dither_s1": ("controle", "original + ruido branco a -50 dB (semente 1)", _controle_dither(1)),
    "controle_dither_s2": ("controle", "original + ruido branco a -50 dB (semente 2)", _controle_dither(2)),
    "controle_dither_s3": ("controle", "original + ruido branco a -50 dB (semente 3)", _controle_dither(3)),
    "voz_v4": ("base", "FFmpeg: passa-alta 100 Hz + compressor + limitador (padrao v4)", voz_v4),
    "py_wiener_dd": ("python_dsp", "Wiener STFT decision-directed (scipy)", py_wiener_dd),
    "py_wavelet_bayes": ("python_dsp", "wavelet sym8 6 niveis + BayesShrink (PyWavelets)", py_wavelet_bayes),
    "py_emd": ("python_dsp", "EMD por quadros, IMFs 80-4000 Hz (PyEMD)", py_emd),
    "py_vmd": ("python_dsp", "VMD por quadros, modos 80-4000 Hz (vmdpy)", py_vmd),
    "py_noisereduce": ("python_dsp", "spectral gating nao estacionario (noisereduce)", py_noisereduce),
    "matlab_wdenoise": ("matlab", "wdenoise sym8 Bayes (Wavelet Toolbox)", _matlab("lab_wdenoise")),
    "matlab_vmd": ("matlab", "vmd por quadros, modos 80-4000 Hz (Signal Processing Toolbox)", _matlab("lab_vmd")),
    "matlab_wiener_vad": ("matlab", "Wiener STFT + detectSpeech (Audio Toolbox)", _matlab("lab_wiener_vad")),
    "octave_wiener": ("octave", "Wiener STFT implementado a mao (Octave core)", _octave("lab_octave_wiener")),
    "octave_wavelet_ltfat": ("octave", "wavelet sym8 + BayesShrink (LTFAT)", _octave("lab_octave_wavelet")),
    "nn_deepfilternet3": ("neural", "DeepFilterNet3 (48 kHz)", nn_deepfilternet3),
    "nn_demucs_vocals": ("neural", "Demucs htdemucs, faixa 'vocals'", nn_demucs_vocals),
    "nn_metricgan_plus": ("neural", "MetricGAN+ (SpeechBrain)", nn_metricgan_plus),
    "nn_sepformer_enh": ("neural", "SepFormer WHAM! enhancement (SpeechBrain)", nn_sepformer_enh),
    "nn_mossformer2_se48k": ("neural", "MossFormer2_SE_48K (ClearerVoice)", _cv_enh("MossFormer2_SE_48K")),
    "nn_frcrn_se16k": ("neural", "FRCRN_SE_16K (ClearerVoice)", _cv_enh("FRCRN_SE_16K")),
    "nn_mossformergan_se16k": ("neural", "MossFormerGAN_SE_16K (ClearerVoice)", _cv_enh("MossFormerGAN_SE_16K")),
}


def metodo_combinado(base, pos="voz_v4"):
    """Encadeia dois metodos: ex. nn_deepfilternet3 -> voz_v4."""
    def f(entrada, saida):
        tmp = str(Path(saida).with_suffix(".etapa1.wav"))
        METODOS[base][2](entrada, tmp)
        METODOS[pos][2](tmp, saida)
        os.remove(tmp)
    return ("combinado", f"{base} -> {pos}", f)


# ---------------------------------------------------------------------------
# Avaliacao
# ---------------------------------------------------------------------------

def _normalizar_texto(t):
    t = t.lower()
    t = re.sub(r"\[\?\]|\[trecho inaudível\]", " ", t)
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def dnsmos(wav):
    """DNSMOS (Microsoft, sem referencia): SIG = fala, BAK = fundo, OVRL = geral (escala 1-5)."""
    try:
        import torch
        from torchmetrics.functional.audio.dnsmos import deep_noise_suppression_mean_opinion_score as f
        x = torch.from_numpy(ler(wav))
        r = f(x, SR, personalized=False, device="cuda" if torch.cuda.is_available() else "cpu")
        r = r.reshape(-1, 4).mean(dim=0).tolist()
        return dict(dnsmos_p808=round(r[0], 2), dnsmos_sig=round(r[1], 2),
                    dnsmos_bak=round(r[2], 2), dnsmos_ovrl=round(r[3], 2))
    except Exception as e:
        return dict(dnsmos_erro=f"{type(e).__name__}: {str(e)[:120]}")


def recortar(entrada, nome, inicio, duracao):
    destino = PASTA_LAB / "audio" / nome / "_original.wav"
    if not destino.exists():
        w = v4.preparar_audio(str(entrada), "nenhum", inicio, duracao, str(PASTA_LAB / "audio" / "_cache"))
        os.makedirs(destino.parent, exist_ok=True)
        shutil.copyfile(w, destino)
    espelho = PASTA_ASCII / f"{nome}.wav"      # lido pelos notebooks MATLAB/Octave
    if not espelho.exists():
        os.makedirs(PASTA_ASCII, exist_ok=True)
        shutil.copyfile(destino, espelho)
    return str(destino)


def _wav_valido(caminho, referencia):
    """Cache so vale se o arquivo abre e tem a mesma duracao do original (processo pode morrer no meio da escrita)."""
    try:
        return abs(sf.info(caminho).duration - sf.info(referencia).duration) < 0.1
    except Exception:
        return False


def aplicar(metodo, wav_original, forcar=False):
    cat, desc, fn = METODOS[metodo]
    saida = str(Path(wav_original).parent / f"{metodo}.wav")
    if os.path.exists(saida) and not forcar and _wav_valido(saida, wav_original):
        return saida, None
    t0 = time.time()
    fn(wav_original, saida)
    return saida, round(time.time() - t0, 2)


def _arquivo_resultados():
    return PASTA_LAB / "resultados_lab_v5.json"


def carregar_resultados():
    p = _arquivo_resultados()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def salvar_resultados(res):
    os.makedirs(PASTA_LAB, exist_ok=True)
    _arquivo_resultados().write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


def rodar(entrada=ENTRADA_PADRAO, trechos=None, metodos=None, modelo="large-v3", forcar=False):
    """Fase 1: aplica todos os tratamentos (GPU livre do Whisper). Fase 2: transcreve e mede."""
    trechos = trechos or TRECHOS_PADRAO
    metodos = metodos or list(METODOS)
    res = carregar_resultados()
    originais = {n: recortar(entrada, n, a, d) for n, (a, d) in trechos.items()}

    print(f"[FASE 1] tratamento: {len(metodos)} metodos x {len(trechos)} trechos")
    tempos = {}
    for m in metodos:
        for n, wav in originais.items():
            chave = f"{n}|{m}"
            try:
                saida, dt = aplicar(m, wav, forcar)
                tempos[chave] = dt if dt is not None else res.get(chave, {}).get("tempo_tratamento_s")
                print(f"  ok   {chave:45s} {tempos[chave]}s")
            except Exception as e:
                res[chave] = dict(trecho=n, metodo=m, categoria=METODOS[m][0], erro=f"{type(e).__name__}: {str(e)[:300]}")
                print(f"  ERRO {chave:45s} {res[chave]['erro'][:160]}")
        if m.startswith("nn_"):
            liberar_modelos_neurais()
    fechar_matlab()
    salvar_resultados(res)

    print(f"[FASE 2] transcricao ({modelo}) e metricas")
    for m in metodos:
        for n, wav in originais.items():
            chave = f"{n}|{m}"
            saida = str(Path(wav).parent / f"{m}.wav")
            if not _wav_valido(saida, wav):
                continue
            if chave in res and "confianca_media" in res[chave] and not forcar:
                continue
            try:
                r = v4.transcrever(saida, modelo, "pt", "preciso", progresso=False)
            except Exception as e:
                res[chave] = dict(trecho=n, metodo=m, categoria=METODOS[m][0],
                                  erro=f"transcricao: {type(e).__name__}: {str(e)[:300]}")
                print(f"  ERRO {chave:45s} {res[chave]['erro'][:160]}")
                continue
            txt = PASTA_LAB / "transcricoes" / n / f"{m}.txt"
            os.makedirs(txt.parent, exist_ok=True)
            txt.write_text("\n".join(f"[{s['inicio']:6.1f}] {'[?] ' if s['suspeito'] else ''}{s['texto']}"
                                     for s in r["segmentos"]), encoding="utf-8")
            sinal = v4.metricas_sinal(saida)
            res[chave] = dict(
                trecho=n, metodo=m, categoria=METODOS[m][0], descricao=METODOS[m][1],
                tempo_tratamento_s=tempos.get(chave), tempo_whisper_s=r["tempo_proc_s"],
                palavras=sum(len(s["palavras"]) for s in r["segmentos"]),
                texto=" ".join(s["texto"] for s in r["segmentos"] if not s["suspeito"]),
                texto_completo=" ".join(s["texto"] for s in r["segmentos"]),
                snr_estimado_db=sinal["snr_estimado_db"], crest_db=sinal["crest_db"],
                **r["metricas"], **dnsmos(saida))
            print(f"  {chave:45s} conf={r['metricas']['confianca_media']} susp={r['metricas']['suspeito_pct']}%")
            salvar_resultados(res)
    _comparar_textos(res)
    salvar_resultados(res)
    return res


def _comparar_textos(res):
    """Divergencia de cada metodo vs. audio bruto e WER/CER vs. referencia humana (se existir)."""
    import jiwer
    for chave, r in res.items():
        if "texto_completo" not in r:
            continue
        base = res.get(f"{r['trecho']}|nenhum", {}).get("texto_completo")
        if base is not None:
            import difflib
            a, b = _normalizar_texto(base).split(), _normalizar_texto(r["texto_completo"]).split()
            # 0 = mesmo texto, 1 = nada em comum (limitado, ao contrario do WER contra base curta)
            r["divergencia_vs_bruto"] = round(1 - difflib.SequenceMatcher(None, a, b, autojunk=False).ratio(), 3)
        ref = PASTA_LAB / "referencias" / f"{r['trecho']}.txt"
        if ref.exists():
            gt = _normalizar_texto(ref.read_text(encoding="utf-8"))
            hip = _normalizar_texto(r["texto_completo"])
            r["wer_ref"] = round(jiwer.wer(gt, hip), 3)
            r["cer_ref"] = round(jiwer.cer(gt, hip), 3)


def tabela(res=None):
    import pandas as pd
    res = res or carregar_resultados()
    df = pd.DataFrame([r for r in res.values() if "confianca_media" in r])
    if df.empty:
        return df
    cols = ["trecho", "metodo", "categoria", "confianca_media", "suspeito_pct", "palavras", "cobertura_pct",
            "divergencia_vs_bruto", "wer_ref", "cer_ref", "dnsmos_sig", "dnsmos_bak", "dnsmos_ovrl",
            "snr_estimado_db", "tempo_tratamento_s", "tempo_whisper_s"]
    return df[[c for c in cols if c in df.columns]]


MIN_PALAVRAS_BASE = 20
MAX_STD_CONTROLE = 0.03


def piso_ruido(res=None):
    """Desvio-padrao da confianca entre os controles (original + ruido imperceptivel) por trecho.
    Diferencas menores que ~2x esse valor nao distinguem metodos."""
    df = tabela(res)
    ctrl = df[df.metodo.isin([m for m in METODOS if m.startswith("controle_")])]
    if ctrl.empty:
        return None
    por_trecho = ctrl.groupby("trecho").agg(conf_std=("confianca_media", "std"), conf_min=("confianca_media", "min"),
                                            conf_max=("confianca_media", "max"), palavras_min=("palavras", "min"),
                                            palavras_max=("palavras", "max")).round(3)
    return por_trecho


def ranking(res=None):
    """Ranking nos trechos em que o audio bruto rende texto (>= MIN_PALAVRAS_BASE palavras).

    ganho_vs_controle: confianca do metodo - confianca do bruto (mesmo trecho);
    retencao_palavras: palavras do metodo / palavras do bruto (< 0,8 = metodo apagando fala);
    acima_do_piso: ganho medio > 2x o desvio dos controles de instabilidade."""
    df = tabela(res)
    if df.empty:
        return df
    # linha de base = media dos controles (original + ruido imperceptivel); sem controles, o bruto.
    # O arquivo bruto sozinho e um ponto da distribuicao instavel do Whisper, nao a referencia.
    ctrl = df[df.categoria == "controle"]
    ref = ctrl if not ctrl.empty else df[df.metodo == "nenhum"]
    base = ref.groupby("trecho")[["confianca_media", "palavras"]].mean()
    std = ctrl.groupby("trecho")["confianca_media"].std() if not ctrl.empty else None
    # trecho valido: base rende texto E e estavel (controles concordam); senao nao distingue metodos
    validos = [t for t in base.index if base.loc[t, "palavras"] >= MIN_PALAVRAS_BASE
               and (std is None or std.get(t, 0) <= MAX_STD_CONTROLE)]
    d = df[df.trecho.isin(validos)].copy()
    d["ganho_vs_controle"] = d.confianca_media - d.trecho.map(base["confianca_media"])
    d["retencao_palavras"] = d.palavras / d.trecho.map(base["palavras"])
    agg = dict(confianca_media=("confianca_media", "mean"), ganho_vs_controle=("ganho_vs_controle", "mean"),
               pior_trecho_ganho=("ganho_vs_controle", "min"), retencao_palavras=("retencao_palavras", "mean"),
               suspeito_pct=("suspeito_pct", "mean"))
    for c in ("wer_ref", "cer_ref", "dnsmos_ovrl", "divergencia_vs_bruto"):
        if c in d.columns:
            agg[c] = (c, "mean")
    r = d.groupby(["metodo", "categoria"]).agg(**agg).round(3).reset_index()
    piso = piso_ruido(res)
    if piso is not None:
        ruido = float(piso.loc[piso.index.isin(validos), "conf_std"].mean())
        r["acima_do_piso"] = r.ganho_vs_controle > 2 * ruido
    ordem = "wer_ref" if "wer_ref" in r.columns and r["wer_ref"].notna().any() else "ganho_vs_controle"
    r = r.sort_values(ordem, ascending=(ordem == "wer_ref")).reset_index(drop=True)
    r.attrs["trechos_validos"] = validos
    return r


def recuperacao_trecho(res=None, trecho="inicio_ruidoso"):
    """Trecho em que o bruto quase nao rende texto: quantas palavras cada metodo recupera e com que confianca."""
    df = tabela(res)
    return (df[df.trecho == trecho][["metodo", "categoria", "palavras", "confianca_media", "suspeito_pct", "dnsmos_ovrl"]]
            .sort_values("palavras", ascending=False).reset_index(drop=True))


def relatorio_md(res=None, destino=None):
    """Relatorio so com metricas (sem texto transcrito) — seguro para versionar."""
    res = res or carregar_resultados()
    rk = ranking(res)
    tab = tabela(res)
    piv = tab.pivot_table(index="metodo", columns="trecho", values="confianca_media").round(3)
    erros = {k: v["erro"] for k, v in res.items() if "erro" in v}
    linhas = [
        "# Laboratório de Áudio v5 — resultados", "",
        f"Trechos: {', '.join(f'{k} ({a}s, {d}s)' for k, (a, d) in TRECHOS_PADRAO.items())}. "
        "Transcrição: faster-whisper large-v3, modo preciso do v4.", "",
        "Métricas sem gabarito (confiança do modelo ≠ acerto). `ganho_vs_controle` compara com o áudio "
        "bruto no mesmo trecho; `pior_trecho_ganho` < 0 indica que o método piorou algum trecho.", "",
        f"## Ranking por método (trechos válidos: {', '.join(rk.attrs.get('trechos_validos', []))})", "",
        rk.to_markdown(index=False), "",
        "## Piso de ruído (controles: original + ruído branco a −50 dB, 3 sementes)", "",
        "Diferenças de confiança menores que ~2× `conf_std` não distinguem métodos.", "",
        piso_ruido(res).to_markdown(), "",
        "## Trecho inicial (bruto quase não rende texto): palavras recuperadas", "",
        recuperacao_trecho(res).to_markdown(index=False), "",
        "## Confiança média por trecho", "", piv.to_markdown(), "",
    ]
    if erros:
        linhas += ["## Erros", ""] + [f"- `{k}`: {v}" for k, v in erros.items()] + [""]
    linhas += ["## Caminhos registrados (não executados)", "", pd_from(CAMINHOS_API).to_markdown(index=False), ""]
    texto = "\n".join(linhas)
    if destino:
        Path(destino).write_text(texto, encoding="utf-8")
    return texto


def pd_from(registros):
    import pandas as pd
    return pd.DataFrame(registros)


def gerar_rascunhos_referencia(res=None, metodo=None):
    """Cria referencias/<trecho>_RASCUNHO.txt a partir do melhor metodo; corrija ouvindo e salve como <trecho>.txt."""
    res = res or carregar_resultados()
    rk = ranking(res)
    metodo = metodo or (rk.iloc[0]["metodo"] if not rk.empty else "voz_v4")
    pasta = PASTA_LAB / "referencias"
    os.makedirs(pasta, exist_ok=True)
    feitos = []
    for chave, r in res.items():
        if r.get("metodo") == metodo and "texto_completo" in r:
            p = pasta / f"{r['trecho']}_RASCUNHO.txt"
            p.write_text(r["texto_completo"].strip() + "\n", encoding="utf-8")
            feitos.append(str(p))
    return metodo, feitos


# ---------------------------------------------------------------------------
# Pos-processamento: diarizacao e alinhamento
# ---------------------------------------------------------------------------

def diarizar_ecapa(wav, segmentos, n_falantes=None, limiar=0.75, min_s=0.8):
    """Quem fala: embedding ECAPA (SpeechBrain) por segmento do Whisper + clustering aglomerativo por cosseno."""
    import torch
    from sklearn.cluster import AgglomerativeClustering
    from speechbrain.inference.speaker import EncoderClassifier
    enc = _speechbrain(EncoderClassifier, "speechbrain/spkrec-ecapa-voxceleb")
    x = ler(wav)
    idx, embs = [], []
    for i, s in enumerate(segmentos):
        a, b = int(s["inicio"] * SR), int(s["fim"] * SR)
        if (b - a) / SR < min_s:
            continue
        with torch.no_grad():
            e = enc.encode_batch(torch.from_numpy(x[a:b]).unsqueeze(0).to(enc.device)).squeeze().cpu().numpy()
        idx.append(i)
        embs.append(e / (np.linalg.norm(e) + 1e-9))
    if len(embs) < 2:
        return [dict(s, falante="P1") for s in segmentos]
    kw = dict(n_clusters=n_falantes) if n_falantes else dict(n_clusters=None, distance_threshold=limiar)
    rot = AgglomerativeClustering(metric="cosine", linkage="average", **kw).fit_predict(np.array(embs))
    ordem = {}
    for r in rot:
        ordem.setdefault(r, f"P{len(ordem) + 1}")
    rotulo = {i: ordem[r] for i, r in zip(idx, rot)}
    out, ultimo = [], "P1"
    for i, s in enumerate(segmentos):      # segmentos curtos herdam o falante anterior
        ultimo = rotulo.get(i, ultimo)
        out.append(dict(s, falante=ultimo))
    return out


def diarizar_pyannote(wav, token=None):
    """pyannote community-1. Requer HF_TOKEN e aceite dos termos do modelo no Hugging Face."""
    token = token or os.environ.get("HF_TOKEN")
    if not token:
        raise RuntimeError("BLOCKED_BY_CONFIGURATION: defina HF_TOKEN e aceite os termos de "
                           "pyannote/speaker-diarization-community-1 no Hugging Face")
    import torch
    from pyannote.audio import Pipeline
    pipe = Pipeline.from_pretrained("pyannote/speaker-diarization-community-1", token=token)
    pipe.to(torch.device("cuda" if torch.cuda.is_available() else "cpu"))
    x = torch.from_numpy(ler(wav)).unsqueeze(0)
    diar = pipe({"waveform": x, "sample_rate": SR})
    ann = getattr(diar, "speaker_diarization", diar)
    return [dict(inicio=round(t.start, 2), fim=round(t.end, 2), falante=sp)
            for t, _, sp in ann.itertracks(yield_label=True)]


def alinhar_whisperx(wav, segmentos, idioma="pt"):
    """Alinhamento forcado (wav2vec2 PT) dos segmentos do Whisper -> timestamps de palavra refinados."""
    import torch
    import whisperx
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if "wx_align" not in _NN:
        _NN["wx_align"] = whisperx.load_align_model(language_code=idioma, device=dev)
    modelo, meta = _NN["wx_align"]
    entrada = [dict(start=s["inicio"], end=s["fim"], text=s["texto"]) for s in segmentos]
    r = whisperx.align(entrada, modelo, meta, ler(wav), dev, return_char_alignments=False)
    return r["segments"]


# ---------------------------------------------------------------------------
# Caminhos registrados (nao executados): APIs pagas/externas
# ---------------------------------------------------------------------------

CAMINHOS_API = [
    dict(caminho="AssemblyAI Universal", tipo="ASR em nuvem", variavel="ASSEMBLYAI_API_KEY",
         observacao="diarizacao e pt-BR nativos; cobrado por hora de audio"),
    dict(caminho="Deepgram Nova", tipo="ASR em nuvem", variavel="DEEPGRAM_API_KEY",
         observacao="rapido, diarizacao; cobrado por minuto"),
    dict(caminho="Google Cloud Speech (Chirp)", tipo="ASR em nuvem", variavel="GOOGLE_APPLICATION_CREDENTIALS",
         observacao="modelo USM multilingue"),
    dict(caminho="Azure AI Speech", tipo="ASR em nuvem", variavel="AZURE_SPEECH_KEY / AZURE_SPEECH_REGION",
         observacao="diarizacao de conversa; tambem usavel pelo speech2text do MATLAB Audio Toolbox"),
    dict(caminho="OpenAI transcription API", tipo="ASR em nuvem", variavel="OPENAI_API_KEY",
         observacao="Whisper/GPT-4o transcribe hospedado"),
    dict(caminho="pyannoteAI (API)", tipo="diarizacao em nuvem", variavel="PYANNOTEAI_API_KEY",
         observacao="versao hospedada do pyannote; SDK ja instalado (pyannoteai-sdk)"),
    dict(caminho="Correcao por LLM (Claude API)", tipo="pos-correcao de texto", variavel="ANTHROPIC_API_KEY",
         observacao="corrige termos com glossario; manter marcas [?] para nao inventar"),
    dict(caminho="pyannote local (community-1)", tipo="diarizacao local", variavel="HF_TOKEN",
         observacao="gratuito; so precisa de token e aceite dos termos — codigo pronto em diarizar_pyannote()"),
]


def main():
    ap = argparse.ArgumentParser(description="Laboratorio de audio v5 — comparacao de tratamentos")
    ap.add_argument("--entrada", default=str(ENTRADA_PADRAO))
    ap.add_argument("--metodos", nargs="*", default=None)
    ap.add_argument("--trechos", nargs="*", default=None, help=f"subconjunto de {list(TRECHOS_PADRAO)}")
    ap.add_argument("--combinar", nargs="*", default=[], help="metodos a encadear com voz_v4 depois")
    ap.add_argument("--forcar", action="store_true")
    ap.add_argument("--listar", action="store_true")
    a = ap.parse_args()
    if a.listar:
        for k, (c, d, _) in METODOS.items():
            print(f"{k:24s} {c:11s} {d}")
        return
    for b in a.combinar:
        METODOS[f"{b}+voz"] = metodo_combinado(b)
    metodos = (a.metodos or list(METODOS)) + [f"{b}+voz" for b in a.combinar if f"{b}+voz" not in (a.metodos or [])]
    trechos = {k: TRECHOS_PADRAO[k] for k in a.trechos} if a.trechos else None
    res = rodar(a.entrada, trechos, metodos, forcar=a.forcar)
    import pandas as pd
    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 20)
    print(ranking(res).to_string(index=False))


if __name__ == "__main__":
    main()
