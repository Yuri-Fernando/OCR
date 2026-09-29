Como aumentar a exatidão nas imagens
Sim, tem várias formas. Em ordem de impacto:

1. OCR por região (maior ganho imediato)
Em vez de OCR na imagem inteira, recortar cada nó individualmente e OCR separadamente. Texto pequeno em imagem grande = Tesseract perde resolução efetiva.


# Para cada nó detectado, recortar e OCR separadamente
for node in manifest['nodes']:
    x, y, w, h = node['position']['x'], node['position']['y'], node['size']['w'], node['size']['h']
    crop = img.crop((x-5, y-5, x+w+5, y+h+5))
    # Upscale o crop antes de OCR
    crop = crop.resize((crop.width*3, crop.height*3), Image.LANCZOS)
    text = pytesseract.image_to_string(crop, lang='por+eng', config='--psm 6')
2. Instalar EasyOCR (melhor para texto em caixas coloridas)

pip install easyocr
EasyOCR usa deep learning e é significativamente melhor que Tesseract em:

Texto sobre fundos coloridos
Fontes variadas
Texto em ângulo
3. DPI mais alto
No CONFIG, mudar 'dpi': 300 para 'dpi': 400 ou 450. Para imagens já em alta resolução, isso não ajuda, mas para slides PPTX renderizados, sim.

4. Upscale com AI antes do OCR

pip install super-image
Usar ESRGAN (super resolução) para 4x antes de passar pro Tesseract — especialmente eficaz para texto pequeno.

5. Tesseract com config específica por elemento
Tipo de elemento	Config ideal
Texto de nó (bloco curto)	--psm 6 --oem 3
Texto de lane (vertical)	--psm 5 (orientação vertical)
Título grande	--psm 7 (linha única)
Texto no diamond	--psm 8 (palavra única)


A resposta direta: troque openai-whisper por faster-whisper.

É a mesma tecnologia por baixo, mas usa CTranslate2 — na prática 2x a 4x mais rápido no CPU e ainda mais rápido no GPU, com menos RAM.

Instala uma vez:


pip install faster-whisper
Substitui o worker _transcrever_arquivo por isso:


from faster_whisper import WhisperModel

def _transcrever_arquivo(args):
    arq_atual, modelo_whisper, idioma_alvo, pasta_saida, idx, total = args

    if not os.path.exists(arq_atual):
        return idx, arq_atual, "ERRO: arquivo nao encontrado", None

    try:
        import torch
        device      = "cuda" if torch.cuda.is_available() else "cpu"
        # float16 no GPU, int8 no CPU — ambos mais rapidos que float32
        compute     = "float16" if device == "cuda" else "int8"

        model = WhisperModel(modelo_whisper, device=device, compute_type=compute)

        t0 = time.time()
        segments_gen, info = model.transcribe(
            arq_atual,
            language=idioma_alvo,
            beam_size=5,          # 1 = mais rapido, menos preciso | 5 = balanceado
            vad_filter=True,      # pula silencio automaticamente
        )
        segments    = list(segments_gen)          # materializa o generator
        tempo_total = time.time() - t0

        texto_completo = " ".join(s.text.strip() for s in segments)
        nome_base      = os.path.splitext(os.path.basename(arq_atual))[0]

        os.makedirs(pasta_saida, exist_ok=True)

        txt_path  = os.path.join(pasta_saida, f"{nome_base}_transcricao.txt")
        srt_path  = os.path.join(pasta_saida, f"{nome_base}_legendas.srt")
        vtt_path  = os.path.join(pasta_saida, f"{nome_base}_legendas.vtt")
        xlsx_path = os.path.join(pasta_saida, f"{nome_base}_analise.xlsx")

        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(texto_completo)

        with open(srt_path, "w", encoding="utf-8") as f:
            for i, seg in enumerate(segments, 1):
                f.write(f"{i}\n{format_seconds_to_srt(seg.start)} --> {format_seconds_to_srt(seg.end)}\n{seg.text.strip()}\n\n")

        with open(vtt_path, "w", encoding="utf-8") as f:
            f.write("WEBVTT\n\n")
            for i, seg in enumerate(segments, 1):
                f.write(f"{i}\n{format_seconds_to_vtt(seg.start)} --> {format_seconds_to_vtt(seg.end)}\n{seg.text.strip()}\n\n")

        rows = [{"Segmento": i+1,
                 "Tempo Inicio": format_time_readable(s.start),
                 "Tempo Fim":    format_time_readable(s.end),
                 "Duracao (s)":  round(s.end - s.start, 2),
                 "Texto Transcrito": s.text.strip()} for i, s in enumerate(segments)]
        pd.DataFrame(rows).to_excel(xlsx_path, index=False)

        resumo = (f"[OK] {tempo_total:.1f}s — {len(segments)} segmentos — "
                  f"idioma: {info.language.upper()}\n"
                  f"  [txt]  {os.path.basename(txt_path)}\n"
                  f"  [srt]  {os.path.basename(srt_path)}\n"
                  f"  [vtt]  {os.path.basename(vtt_path)}\n"
                  f"  [xlsx] {os.path.basename(xlsx_path)}")

        return idx, arq_atual, resumo, None

    except Exception as e:
        return idx, arq_atual, None, str(e)
Tabela de velocidade por combinação:

Configuração	Velocidade relativa
openai-whisper + CPU + float32	1x (base)
faster-whisper + CPU + int8	~3x
faster-whisper + GPU + float16	~6–10x
faster-whisper + GPU + float16 + vad_filter=True	~8–12x
beam_size: se quiser priorizar velocidade sobre precisão, mude para beam_size=1. Para transcrições longas com clareza razoável, beam_size=5 é o ponto ótimo.

Sim, existem técnicas mais refinadas. Aqui está a hierarquia atual:

Nível 1 — O que você já tem
openai-whisper → lento, referência base

Nível 2 — O que sugeri
faster-whisper + int8/float16 → 3–10x mais rápido, mesma qualidade

Nível 3 — Mais refinado ainda
WhisperX (melhor custo-benefício)

pip install whisperx
Usa faster-whisper por baixo + VAD silêncio + inferência em lote (batches de chunks de áudio em paralelo no mesmo processo)
Adiciona timestamps por palavra automaticamente
~4x mais rápido que faster-whisper puro em áudios longos

import whisperx

model = whisperx.load_model("large-v2", device="cuda", compute_type="float16")
audio = whisperx.load_audio(arquivo)
result = model.transcribe(audio, batch_size=16)  # 16 chunks em paralelo
Distil-Whisper (menor modelo, qualidade próxima do large)

pip install transformers
Modelo destilado da Hugging Face — 6x mais rápido que Whisper large-v2
Perde ~2% de precisão
Ideal para CPU ou GPU com pouca VRAM

from transformers import pipeline

pipe = pipeline(
    "automatic-speech-recognition",
    model="distil-whisper/distil-large-v3",
    device="cuda",
    torch_dtype=torch.float16,
)
result = pipe(arquivo, chunk_length_s=30, batch_size=24)
Comparativo real
Técnica	Velocidade	Qualidade	RAM/VRAM
openai-whisper tiny CPU	1x	baixa	500 MB
faster-whisper tiny int8	3x	baixa	200 MB
faster-whisper large int8	2x	alta	1.5 GB
WhisperX large float16 GPU	8–15x	alta	4 GB VRAM
Distil-Whisper large-v3 GPU	10–20x	alta	3 GB VRAM
Recomendação prática
Sua situação	Use
Só CPU disponível	faster-whisper + int8 + beam_size=1
GPU com 4+ GB VRAM	WhisperX com batch_size=16
GPU com 6+ GB VRAM	Distil-Whisper large-v3
Precisão máxima + velocidade	WhisperX com modelo large-v3
O gargalo real não é o algoritmo — é quanto do áudio cabe em paralelo na GPU. WhisperX e Distil-Whisper resolvem exatamente isso com batch processing interno, que é o refinamento mais significativo disponível hoje.

essa é a tecnica mais refina


Nível 4 — Mais rápido que tudo local
NVIDIA Parakeet (só inglês)
Modelo da NVIDIA via NeMo framework
20–40x mais rápido que Whisper no GPU
Porém: não suporta português — descartado pro seu caso
TensorRT-LLM + Whisper (setup complexo)
Compila o Whisper direto para o hardware da sua GPU NVIDIA
3–5x mais rápido que WhisperX
Requer CUDA Toolkit, TensorRT instalado, compilação manual — setup de 2–3 horas
APIs em nuvem (mais rápido de todos, mas pago)
Serviço	Velocidade	Custo
Deepgram Nova-2	tempo real	~$0.0043/min
AssemblyAI	tempo real	~$0.0065/min
Google Speech-to-Text	tempo real	~$0.016/min
Conclusão honesta
Para português + local + sem setup complexo, sim — WhisperX ou Distil-Whisper são o teto prático.

O próximo salto real exige:

GPU NVIDIA recente (RTX 3080+) com TensorRT, ou
Pagar por API de nuvem
Se seus áudios não são horas e horas de conteúdo por dia, WhisperX já vai resolver muito bem sem complicação adicional.

Sim, com a 3060 Ti você já está bem posicionado. Números reais:

O que sua 3060 Ti entrega hoje
8 GB VRAM — cabe qualquer modelo Whisper em float16 sem problema.

Técnica	Config	Velocidade estimada
faster-whisper large-v3	float16, beam=5	~15x real-time
WhisperX large-v3	float16, batch=16	~25–35x real-time
Distil-Whisper large-v3	float16, batch=24	~40–50x real-time
Na prática: 1 hora de áudio em 1–3 minutos.

Com upgrade de GPU
GPU	VRAM	Ganho vs 3060 Ti
RTX 4070 Ti	12 GB	~1.5x
RTX 4080	16 GB	~2.2x
RTX 4090	24 GB	~3.5x
O ganho real com upgrade vem do batch_size maior — mais chunks de áudio processados ao mesmo tempo. Com 24 GB de VRAM você pode dobrar o batch e quase dobrar a velocidade.

Configuração ideal pra você agora

# 3060 Ti — configuração otimizada
model = whisperx.load_model(
    "large-v3",
    device="cuda",
    compute_type="float16",
)
result = model.transcribe(audio, batch_size=16)
Com isso você já processa arquivos muito rápido. O upgrade de GPU vai ser perceptível só se você processar muitos arquivos em sequência ou áudios de horas.