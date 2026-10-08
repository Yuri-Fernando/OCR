"""
Extrator de Audio v4 — transcricao robusta para gravacoes ruidosas.

Pipeline: tratamento de sinal (FFmpeg) -> faster-whisper com decodificacao
anti-alucinacao -> marcacao de confianca por palavra -> exportacao.

Uso CLI:
    python scripts/extrator_audio_v4.py "tessdata/audio.mp4"
    python scripts/extrator_audio_v4.py audio.mp4 --modelo large-v3-turbo --modo rapido
    python scripts/extrator_audio_v4.py audio.mp4 --tratamento nenhum --inicio 0 --duracao 180

Uso em notebook:
    import extrator_audio_v4 as ex
    wav = ex.preparar_audio("audio.mp4", "voz")
    res = ex.transcrever(wav, "large-v3")
    ex.exportar(res, "saida_transcricao")
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

RAIZ = Path(__file__).resolve().parent.parent

# Cadeias de tratamento validadas em gravacao de reuniao (celular, SNR ~12 dB):
#   voz        -> melhor resultado: corta ruido < 100 Hz (so 3 dB de fala ali) e comprime
#                 transientes; o Whisper limita o espectrograma a 8 dB abaixo do pico de
#                 cada janela de 30 s, entao batidas fortes "apagam" fala baixa.
#   voz_denoise-> + reducao de ruido FFT; piorou a confianca (artefatos espectrais).
#   voz_forte  -> normalizacao dinamica agressiva; amplifica conversa de fundo.
CADEIAS_TRATAMENTO = {
    "nenhum": None,
    "voz": ("highpass=f=100:poles=2,"
            "acompressor=threshold=-24dB:ratio=4:attack=5:release=150:makeup=6,"
            "alimiter=limit=0.9"),
    "voz_denoise": ("highpass=f=100:poles=2,afftdn=nr=10:nf=-40:tn=1,"
                    "acompressor=threshold=-24dB:ratio=4:attack=5:release=150:makeup=6,"
                    "alimiter=limit=0.9"),
    "voz_forte": ("highpass=f=90,lowpass=f=7800,afftdn=nf=-25:tn=1,"
                  "dynaudnorm=f=200:g=15:p=0.9:m=20,alimiter=limit=0.95"),
}

PARAMS_PRECISO = dict(
    beam_size=5,
    best_of=5,
    temperature=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
    condition_on_previous_text=False,   # evita propagar alucinacao entre janelas
    compression_ratio_threshold=2.4,    # detecta loops de repeticao
    log_prob_threshold=-1.0,
    no_speech_threshold=0.6,
    word_timestamps=True,
    hallucination_silence_threshold=2.0,
    vad_filter=True,
    vad_parameters=dict(threshold=0.3, min_speech_duration_ms=250,
                        min_silence_duration_ms=700, speech_pad_ms=400),
)

PARAMS_RAPIDO = dict(
    beam_size=5,
    word_timestamps=True,
    vad_filter=True,
    vad_parameters=dict(threshold=0.3, min_speech_duration_ms=250,
                        min_silence_duration_ms=700, speech_pad_ms=400),
)

LIMIAR_CONFIANCA = 0.55
FRASES_ALUCINACAO = {"obrigado.", "obrigada.", "tchau.", "legendas pela comunidade amara.org",
                     "e aí.", "valeu.", "inscreva-se no canal."}

# preservado em importlib.reload(): o modelo continua na GPU entre reexecucoes do notebook
_MODELOS = globals().get("_MODELOS", {})


def ffmpeg_bin():
    for c in (RAIZ / "ffmpeg_bin" / "ffmpeg.exe", RAIZ / "notebooks" / "OCR Audio" / "ffmpeg_bin" / "ffmpeg.exe"):
        if c.exists():
            return str(c)
    if shutil.which("ffmpeg"):
        return "ffmpeg"
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def duracao_audio(caminho):
    import soundfile as sf
    try:
        return sf.info(caminho).duration
    except Exception:
        out = subprocess.run([ffmpeg_bin(), "-hide_banner", "-i", caminho], capture_output=True, text=True,
                             encoding="utf-8", errors="ignore").stderr
        for linha in out.splitlines():
            if "Duration:" in linha:
                h, m, s = linha.split("Duration:")[1].split(",")[0].strip().split(":")
                return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def preparar_audio(entrada, tratamento="voz", inicio=None, duracao=None, pasta="saida_transcricao/audio_tratado"):
    """Converte para WAV 16 kHz mono aplicando a cadeia de tratamento. Reaproveita se ja existir."""
    if tratamento not in CADEIAS_TRATAMENTO:
        raise ValueError(f"tratamento '{tratamento}' invalido. Opcoes: {list(CADEIAS_TRATAMENTO)}")
    os.makedirs(pasta, exist_ok=True)
    st = os.stat(entrada)
    chave = hashlib.sha1(f"{os.path.abspath(entrada)}|{st.st_size}|{st.st_mtime}|{tratamento}|{inicio}|{duracao}"
                         .encode("utf-8")).hexdigest()[:10]
    trecho = f"_{int(inicio or 0)}s-{int(duracao)}s" if duracao else ""
    destino = os.path.join(pasta, f"{Path(entrada).stem}{trecho}_{tratamento}_{chave}.wav")
    if os.path.exists(destino):
        return destino
    cmd = [ffmpeg_bin(), "-y", "-hide_banner", "-loglevel", "error"]
    if inicio:
        cmd += ["-ss", str(inicio)]
    if duracao:
        cmd += ["-t", str(duracao)]
    cmd += ["-i", entrada, "-vn", "-ac", "1", "-ar", "16000"]
    if CADEIAS_TRATAMENTO[tratamento]:
        cmd += ["-af", CADEIAS_TRATAMENTO[tratamento]]
    subprocess.run(cmd + [destino], check=True)
    return destino


def carregar_modelo(nome="large-v3", device=None, compute_type=None):
    """Carrega o modelo uma unica vez por processo/kernel e reutiliza nas chamadas seguintes.

    Tenta primeiro so o cache local (sem consultar o Hugging Face); baixa apenas se faltar.
    """
    from faster_whisper import WhisperModel
    if device is None:
        import ctranslate2
        device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
    if compute_type is None:
        compute_type = "float16" if device == "cuda" else "int8"
    chave = (nome, device, compute_type)
    if chave in _MODELOS:
        return _MODELOS[chave]
    # libera outros modelos da GPU antes de carregar um novo (RTX 8 GB nao comporta dois large)
    for k in list(_MODELOS):
        if k[1] == "cuda" and device == "cuda":
            del _MODELOS[k]
    t0 = time.time()
    try:
        modelo = WhisperModel(nome, device=device, compute_type=compute_type, local_files_only=True)
        origem = "cache local"
    except Exception:
        modelo = WhisperModel(nome, device=device, compute_type=compute_type)
        origem = "download"
    _MODELOS[chave] = modelo
    print(f"[OK] Modelo '{nome}' em {device.upper()} ({compute_type}) — {origem}, {time.time() - t0:.1f}s")
    return modelo


def _repetitivo(texto):
    """Alucinacao tipica do Whisper: mesma palavra/frase em laco ('oi oi oi oi', 'vou la e vou la')."""
    tokens = [t.strip(".,!?…").lower() for t in texto.split()]
    tokens = [t for t in tokens if t]
    caixa_alta = sum(c.isalpha() for c in texto) >= 8 and texto.upper() == texto
    return caixa_alta or (len(tokens) >= 4 and len(set(tokens)) / len(tokens) < 0.5)


def _confianca(seg):
    words = seg.words or []
    if not words:
        return float(min(1.0, max(0.0, 1.0 + seg.avg_logprob)))
    return float(sum(w.probability for w in words) / len(words))


def transcrever(wav, modelo="large-v3", idioma="pt", modo="preciso", initial_prompt=None,
                limiar=LIMIAR_CONFIANCA, progresso=True, **extras):
    """Transcreve e devolve dict com segmentos, confianca e metricas.

    modo='preciso' -> decodificacao sequencial anti-alucinacao (recomendado para audio ruidoso)
    modo='rapido'  -> BatchedInferencePipeline (lote na GPU, ~2-4x mais rapido)
    """
    from faster_whisper import BatchedInferencePipeline
    m = carregar_modelo(modelo)
    dur = duracao_audio(wav)
    params = dict(PARAMS_PRECISO if modo == "preciso" else PARAMS_RAPIDO)
    params.update(extras)
    if initial_prompt:
        params["initial_prompt"] = initial_prompt

    t0 = time.time()
    if modo == "rapido":
        gen, info = BatchedInferencePipeline(model=m).transcribe(wav, language=idioma, batch_size=16, **params)
    else:
        gen, info = m.transcribe(wav, language=idioma, **params)

    barra = None
    if progresso:
        from tqdm.auto import tqdm
        barra = tqdm(total=round(dur, 1), unit="s", desc=f"Transcrevendo ({modelo}, {modo})",
                     bar_format="{l_bar}{bar}| {n:.0f}/{total:.0f}s [{elapsed}<{remaining}]")
    segmentos = []
    for s in gen:
        conf = _confianca(s)
        texto = s.text.strip()
        # janela inteira com logprob baixo (fala distante/sobreposta) exige confianca maior da palavra
        suspeito = (conf < limiar or (s.avg_logprob < -0.8 and conf < 0.75)
                    or texto.lower() in FRASES_ALUCINACAO or _repetitivo(texto))
        segmentos.append(dict(
            inicio=round(float(s.start), 2), fim=round(float(s.end), 2), texto=texto,
            confianca=round(conf, 3), avg_logprob=round(float(s.avg_logprob), 3),
            no_speech_prob=round(float(s.no_speech_prob), 3),
            compression_ratio=round(float(s.compression_ratio), 2),
            suspeito=bool(suspeito),
            palavras=[dict(p=w.word, i=round(float(w.start), 2), f=round(float(w.end), 2),
                           prob=round(float(w.probability), 3)) for w in (s.words or [])],
        ))
        if barra is not None:
            barra.n = round(min(float(s.end), barra.total), 1)
            barra.refresh()
    if barra is not None:
        barra.n = barra.total
        barra.refresh()
        barra.close()
    tempo = time.time() - t0

    return dict(
        arquivo=wav, modelo=modelo, modo=modo, idioma=info.language,
        duracao_audio_s=round(dur, 1), tempo_proc_s=round(tempo, 1),
        velocidade_x=round(dur / tempo, 1) if tempo else None,
        segmentos=segmentos, metricas=avaliar(segmentos, dur),
    )


def _confianca_regiao(segs):
    """Confianca media ponderada pela duracao; trechos repetitivos/alucinados contam como zero."""
    d = [s["fim"] - s["inicio"] for s in segs]
    tot = sum(d)
    c = [0.0 if (_repetitivo(s["texto"]) or s["texto"].lower() in FRASES_ALUCINACAO) else s["confianca"]
         for s in segs]
    return sum(ci * x for ci, x in zip(c, d)) / tot if tot else 0.0


def refinar_trechos_duvidosos(res, entrada, alternativas=("nenhum", "voz_denoise"), margem=0.05,
                              uniao_s=2.0, folga_s=1.0, pasta="saida_transcricao/audio_tratado"):
    """Segunda passada: re-decodifica so as regioes suspeitas a partir de outras cadeias de sinal
    e mantem, por regiao, a versao com maior confianca media por palavra (ensemble por confianca)."""
    segs = res["segmentos"]
    regioes = []
    for s in segs:
        if not s["suspeito"]:
            continue
        if regioes and s["inicio"] - regioes[-1][1] <= uniao_s:
            regioes[-1][1] = s["fim"]
        else:
            regioes.append([s["inicio"], s["fim"]])
    dur = res["duracao_audio_s"]
    trocas = []
    for ini, fim in regioes:
        a, b = max(0.0, ini - folga_s), min(dur, fim + folga_s)
        originais = [s for s in segs if s["fim"] > a and s["inicio"] < b]
        melhor, conf_melhor, origem = originais, _confianca_regiao(originais), "principal"
        for alt in alternativas:
            wav = preparar_audio(entrada, alt, a, b - a, pasta)
            r = transcrever(wav, res["modelo"], res["idioma"] or "pt", "preciso", progresso=False)
            novos = []
            for s in r["segmentos"]:
                s = dict(s, inicio=round(s["inicio"] + a, 2), fim=round(s["fim"] + a, 2))
                s["palavras"] = [dict(w, i=round(w["i"] + a, 2), f=round(w["f"] + a, 2)) for w in s["palavras"]]
                novos.append(s)
            c = _confianca_regiao(novos)
            fala_orig = sum(s["fim"] - s["inicio"] for s in originais)
            fala_nova = sum(s["fim"] - s["inicio"] for s in novos)
            # nao aceita alternativa que "ganha" confianca so por descartar fala
            if novos and fala_nova >= 0.5 * fala_orig and c > conf_melhor + margem:
                melhor, conf_melhor, origem = novos, c, alt
        if origem != "principal":
            ids = {id(s) for s in originais}
            segs = [s for s in segs if id(s) not in ids] + melhor
            segs.sort(key=lambda s: s["inicio"])
            trocas.append(dict(inicio=round(a, 1), fim=round(b, 1), origem=origem,
                               conf_antes=round(_confianca_regiao(originais), 3), conf_depois=round(conf_melhor, 3)))
    res["segmentos"] = segs
    res["refinamento"] = dict(regioes_duvidosas=len(regioes), regioes_substituidas=trocas)
    res["metricas"] = avaliar(segs, dur)
    return res


def avaliar(segmentos, duracao=None):
    """Metricas sem gabarito: cobertura, confianca media ponderada e % de tempo suspeito."""
    if not segmentos:
        return dict(segmentos=0, fala_s=0, confianca_media=None, suspeito_pct=None, cobertura_pct=0)
    d = [float(s["fim"] - s["inicio"]) for s in segmentos]
    tot = sum(d) or 1e-9
    conf = sum(s["confianca"] * x for s, x in zip(segmentos, d)) / tot
    susp = sum(x for s, x in zip(segmentos, d) if s["suspeito"]) / tot * 100
    return dict(segmentos=len(segmentos), fala_s=round(tot, 1), confianca_media=round(conf, 3),
                suspeito_pct=round(susp, 1),
                cobertura_pct=round(tot / duracao * 100, 1) if duracao else None)


# ---------------------------------------------------------------------------
# Processamento digital de sinais: diagnostico e comparacao de tratamentos
# ---------------------------------------------------------------------------

BANDAS_HZ = [(20, 80), (80, 150), (150, 300), (300, 1000), (1000, 3000), (3000, 5000), (5000, 8000)]


def _ler_wav(caminho):
    import numpy as np
    import soundfile as sf
    x, sr = sf.read(caminho, dtype="float32")
    if x.ndim > 1:
        x = x.mean(axis=1)
    return np.asarray(x), sr


def _rms_db_por_janela(x, sr, janela_s=1.0):
    import numpy as np
    w = int(sr * janela_s)
    n = len(x) // w
    if n == 0:
        return np.array([20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)])
    return 20 * np.log10(np.sqrt(np.mean(x[:n * w].reshape(n, w) ** 2, axis=1)) + 1e-9)


def metricas_sinal(caminho):
    """Metricas de nivel em dBFS de um WAV: pico, RMS, percentis por segundo, SNR estimado, crest factor."""
    import numpy as np
    x, sr = _ler_wav(caminho)
    db = _rms_db_por_janela(x, sr)
    pico = float(20 * np.log10(np.max(np.abs(x)) + 1e-9))
    rms = float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9))
    p10, p50, p90 = (float(np.percentile(db, q)) for q in (10, 50, 90))
    return dict(
        duracao_s=round(len(x) / sr, 1), pico_dbfs=round(pico, 1), rms_dbfs=round(rms, 1),
        crest_db=round(pico - rms, 1),
        rms_p10_db=round(p10, 1), rms_p50_db=round(p50, 1), rms_p90_db=round(p90, 1),
        snr_estimado_db=round(p90 - p10, 1),
        saturacao_pct=round(float(np.mean(np.abs(x) > 0.98) * 100), 4),
        dc_offset=round(float(np.mean(x)), 5),
    )


def espectro_piso_vs_fala(caminho, n_janelas_piso=None):
    """PSD (Welch) dos segundos mais silenciosos (piso de ruido) vs. trechos de fala tipica.

    Retorna (freqs, psd_piso_db, psd_fala_db, tabela_bandas, picos_tonais_hz).
    """
    import numpy as np
    from scipy import signal
    x, sr = _ler_wav(caminho)
    db = _rms_db_por_janela(x, sr)
    n = len(db)
    k = n_janelas_piso or max(3, n // 10)
    ordem = np.argsort(db)
    idx_piso = ordem[:k]
    idx_fala = ordem[n // 2: n // 2 + max(3, n // 5)]
    junta = lambda idx: np.concatenate([x[i * sr:(i + 1) * sr] for i in idx])
    f, lin_piso = signal.welch(junta(idx_piso), sr, nperseg=4096)
    _, lin_fala = signal.welch(junta(idx_fala), sr, nperseg=4096)
    p_piso, p_fala = 10 * np.log10(lin_piso + 1e-20), 10 * np.log10(lin_fala + 1e-20)
    bandas = []
    for a, b in BANDAS_HZ:
        m = (f >= a) & (f < b)
        # energia da banda: media da potencia linear, depois dB (media de dB subestima componentes estreitas)
        e_piso = 10 * np.log10(lin_piso[m].mean() + 1e-20)
        e_fala = 10 * np.log10(lin_fala[m].mean() + 1e-20)
        bandas.append(dict(banda=f"{a}-{b} Hz", piso_db=round(float(e_piso), 1),
                           fala_db=round(float(e_fala), 1), margem_db=round(float(e_fala - e_piso), 1)))
    pk, _ = signal.find_peaks(p_piso, prominence=8)
    return f, p_piso, p_fala, bandas, [int(round(f[i])) for i in pk[:15]]


def diagnosticar_sinal(entrada, inicio=None, duracao=None, pasta="saida_transcricao/audio_tratado"):
    """Diagnostico completo do audio bruto + recomendacao de tratamento baseada nas medidas."""
    import numpy as np
    wav = preparar_audio(entrada, "nenhum", inicio, duracao, pasta)
    met = metricas_sinal(wav)
    _, _, _, bandas, tons = espectro_piso_vs_fala(wav)
    x, sr = _ler_wav(wav)
    db = _rms_db_por_janela(x, sr)
    por_minuto = [dict(minuto=i, rms_p50_db=round(float(np.percentile(db[i * 60:(i + 1) * 60], 50)), 1),
                       snr_db=round(float(np.percentile(db[i * 60:(i + 1) * 60], 90)
                                          - np.percentile(db[i * 60:(i + 1) * 60], 10)), 1))
                  for i in range(int(np.ceil(len(db) / 60))) if len(db[i * 60:(i + 1) * 60]) > 5]

    rec = []
    graves = next(b for b in bandas if b["banda"].startswith("20-"))
    if graves["margem_db"] < 6:
        rec.append(f"passa-alta ~100 Hz: abaixo de 80 Hz a fala esta so {graves['margem_db']} dB acima do piso (ruido de baixa frequencia)")
    if met["crest_db"] > 18:
        rec.append(f"compressor + limitador: crest factor {met['crest_db']} dB (transientes fortes apagam fala baixa na janela de 30 s do Whisper)")
    if met["snr_estimado_db"] < 15:
        rec.append(f"evitar reducao de ruido espectral agressiva: SNR ~{met['snr_estimado_db']} dB, os artefatos tendem a piorar o reconhecimento")
    if met["saturacao_pct"] > 0.01:
        rec.append(f"saturacao em {met['saturacao_pct']}% das amostras: considerar declipping (adeclip)")
    if tons:
        rec.append(f"picos tonais estacionarios no piso em {tons} Hz (ventilacao/rede eletrica)")
    piores = sorted(por_minuto, key=lambda m: m["snr_db"])[:3]
    return dict(arquivo=wav, metricas=met, bandas=bandas, picos_tonais_hz=tons, por_minuto=por_minuto,
                minutos_mais_ruidosos=[m["minuto"] for m in piores],
                tratamento_recomendado="voz", recomendacoes=rec)


def comparar_tratamentos(entrada, tratamentos=None, inicio=None, duracao=None,
                         pasta="saida_transcricao/audio_tratado"):
    """Aplica cada cadeia e mede o sinal resultante (dBFS, SNR, crest, margem por banda)."""
    import pandas as pd
    linhas, wavs = [], {}
    for t in (tratamentos or list(CADEIAS_TRATAMENTO)):
        wav = preparar_audio(entrada, t, inicio, duracao, pasta)
        wavs[t] = wav
        met = metricas_sinal(wav)
        _, _, _, bandas, _ = espectro_piso_vs_fala(wav)
        linha = dict(tratamento=t, **met)
        for b in bandas:
            linha[f"margem {b['banda']}"] = b["margem_db"]
        linhas.append(linha)
    return pd.DataFrame(linhas), wavs


def _hms(s, sep=","):
    h, m = int(s // 3600), int((s % 3600) // 60)
    return f"{h:02d}:{m:02d}:{int(s % 60):02d}{sep}{int(round((s - int(s)) * 1000)) % 1000:03d}"


def _hms_curto(s):
    return f"{int(s // 3600):02d}:{int((s % 3600) // 60):02d}:{int(s % 60):02d}"


def exportar(res, pasta="saida_transcricao", nome_base=None, sufixo="v4"):
    """Gera TXT com tempo, TXT corrido, SRT, VTT, JSON e XLSX. Nunca sobrescreve: adiciona contador."""
    os.makedirs(pasta, exist_ok=True)
    nome_base = nome_base or Path(res["arquivo"]).stem
    base = os.path.join(pasta, f"{nome_base}_{sufixo}")
    n = 2
    while os.path.exists(base + "_transcricao_tempo.txt"):
        base = os.path.join(pasta, f"{nome_base}_{sufixo}_{n}")
        n += 1
    segs = res["segmentos"]
    arquivos = {}

    p = base + "_transcricao_tempo.txt"
    with open(p, "w", encoding="utf-8") as f:
        mt = res["metricas"]
        f.write(f"# Transcricao — modelo {res['modelo']} ({res['modo']}) | duracao {_hms_curto(res['duracao_audio_s'])} "
                f"| confianca media {mt['confianca_media']} | trechos duvidosos {mt['suspeito_pct']}% do tempo\n")
        f.write("# [?] = baixa confianca (ruido, fala distante ou sobreposta) — conferir no audio\n\n")
        anterior = None
        for s in segs:
            if anterior is not None and s["inicio"] - anterior > 2.0:
                f.write("\n")
            f.write(f"[{_hms_curto(s['inicio'])}] {'[?] ' if s['suspeito'] else ''}{s['texto']}\n")
            anterior = s["fim"]
    arquivos["txt_tempo"] = p

    p = base + "_transcricao.txt"
    with open(p, "w", encoding="utf-8") as f:
        partes, ultimo_inaud = [], False
        for s in segs:
            if s["suspeito"]:
                if not ultimo_inaud:
                    partes.append("[trecho inaudível]")
                ultimo_inaud = True
            else:
                partes.append(s["texto"])
                ultimo_inaud = False
        f.write(" ".join(partes).strip() + "\n")
    arquivos["txt"] = p

    for ext, sep, cab in (("srt", ",", ""), ("vtt", ".", "WEBVTT\n\n")):
        p = f"{base}_legendas.{ext}"
        with open(p, "w", encoding="utf-8") as f:
            f.write(cab)
            for i, s in enumerate(segs, 1):
                f.write(f"{i}\n{_hms(s['inicio'], sep)} --> {_hms(s['fim'], sep)}\n"
                        f"{'[?] ' if s['suspeito'] else ''}{s['texto']}\n\n")
        arquivos[ext] = p

    p = base + "_completo.json"
    with open(p, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    arquivos["json"] = p

    try:
        import pandas as pd
        p = base + "_analise.xlsx"
        pd.DataFrame([{"Inicio": _hms_curto(s["inicio"]), "Fim": _hms_curto(s["fim"]),
                       "Duracao (s)": round(s["fim"] - s["inicio"], 2), "Confianca": s["confianca"],
                       "Suspeito": "sim" if s["suspeito"] else "", "Texto": s["texto"]} for s in segs]
                     ).to_excel(p, index=False)
        arquivos["xlsx"] = p
    except ImportError:
        pass
    res["arquivos"] = arquivos
    return arquivos


def comparar(resultados):
    """Recebe {nome: resultado} e devolve DataFrame com metricas lado a lado.

    seg_medio_s mostra a granularidade: segmentos longos (modo em lote) diluem trechos duvidosos
    dentro da media, entao suspeito_pct so e comparavel entre variantes de granularidade parecida."""
    import pandas as pd
    linhas = []
    for nome, r in resultados.items():
        m = r["metricas"]
        linhas.append(dict(variante=nome, modelo=r["modelo"], modo=r["modo"], tempo_s=r["tempo_proc_s"],
                           velocidade_x=r["velocidade_x"],
                           seg_medio_s=round(m["fala_s"] / m["segmentos"], 1) if m["segmentos"] else None, **m))
    return pd.DataFrame(linhas).sort_values("confianca_media", ascending=False)


def main():
    ap = argparse.ArgumentParser(description="Extrator de Audio v4 — transcricao robusta para audio ruidoso")
    ap.add_argument("entrada")
    ap.add_argument("--modelo", default="large-v3",
                    choices=["tiny", "base", "small", "medium", "large-v3", "large-v3-turbo"])
    ap.add_argument("--modo", default="preciso", choices=["preciso", "rapido"])
    ap.add_argument("--tratamento", default="voz", choices=list(CADEIAS_TRATAMENTO))
    ap.add_argument("--idioma", default="pt")
    ap.add_argument("--prompt", default=None, help="contexto/vocabulario opcional (ex.: nomes e termos tecnicos)")
    ap.add_argument("--inicio", type=float, default=None, help="segundos — processa so um trecho")
    ap.add_argument("--duracao", type=float, default=None)
    ap.add_argument("--saida", default=str(RAIZ / "saida_transcricao"))
    ap.add_argument("--diagnostico", action="store_true", help="imprime analise DSP do sinal antes de transcrever")
    ap.add_argument("--sem-refino", action="store_true", help="desliga a 2a passada nos trechos duvidosos")
    a = ap.parse_args()

    wav = preparar_audio(a.entrada, a.tratamento, a.inicio, a.duracao,
                         pasta=os.path.join(a.saida, "audio_tratado"))
    if a.diagnostico:
        diag = diagnosticar_sinal(a.entrada, a.inicio, a.duracao, os.path.join(a.saida, "audio_tratado"))
        print("\n[DSP] Diagnostico do sinal:", json.dumps(diag["metricas"], ensure_ascii=False))
        for b in diag["bandas"]:
            print(f"      {b['banda']:>12}: piso {b['piso_db']:7.1f} dB | fala {b['fala_db']:7.1f} dB | margem {b['margem_db']:5.1f} dB")
        for r in diag["recomendacoes"]:
            print("      ->", r)
    res = transcrever(wav, a.modelo, a.idioma, a.modo, a.prompt)
    if not a.sem_refino:
        n_antes = res["metricas"]["suspeito_pct"]
        res = refinar_trechos_duvidosos(res, a.entrada, pasta=os.path.join(a.saida, "audio_tratado"))
        print(f"[REFINO] duvidoso {n_antes}% -> {res['metricas']['suspeito_pct']}% "
              f"({len(res['refinamento']['regioes_substituidas'])}/{res['refinamento']['regioes_duvidosas']} regioes melhoradas)")
    res["fonte"] = os.path.abspath(a.entrada)
    res["tratamento"] = a.tratamento
    arquivos = exportar(res, a.saida, Path(a.entrada).stem)
    mt = res["metricas"]
    print(f"\n[OK] {res['duracao_audio_s'] / 60:.1f} min em {res['tempo_proc_s']}s ({res['velocidade_x']}x tempo real)")
    print(f"     confianca media {mt['confianca_media']} | duvidoso {mt['suspeito_pct']}% | {mt['segmentos']} segmentos")
    for k, v in arquivos.items():
        print(f"     [{k}] {v}")


if __name__ == "__main__":
    main()
