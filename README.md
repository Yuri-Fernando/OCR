# 🔍 OCR — Document Intelligence, Diagramas e Transcrição Local

### Python · OpenCV · Tesseract · IBM Docling · faster-whisper · BPMN · Mermaid · draw.io

Pipeline multimodal para transformar documentos, fluxogramas, áudio, vídeo e mídias web em conteúdo estruturado, pesquisável e reutilizável por automações, análise de dados, RAG e agentes de IA.

![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![Status](https://img.shields.io/badge/status-P%26D-f59e0b)
![Processing](https://img.shields.io/badge/processing-local-16a34a)
![Tests](https://img.shields.io/badge/tests-97%20passing-16a34a)
![Versão](https://img.shields.io/badge/vers%C3%A3o-3.1.0-4a5563)
![Licença](https://img.shields.io/badge/licen%C3%A7a-n%C3%A3o%20definida-4a5563)

---

## Status

🟡 **Em desenvolvimento — projeto de pesquisa e engenharia experimental**

| Área | Estado atual |
|---|---|
| OCR e análise estrutural | Implementados em gerações OCR3, OCR4 e OCR5 |
| Document AI | Pacote `ocr_core` (contrato JSON versionado) + CLI `docling_pipeline_v4.py`; Docling v3 preservado |
| Transcrição local | Gerações Whisper v1, faster-whisper v2 e multimodal v3 preservadas |
| Diagramas editáveis | Exportação Mermaid, draw.io e BPMN 2.0 implementada |
| Orquestração | Central v4: idempotência por conteúdo+pipeline+config, debounce, timeout, DLQ (v3 preservada) |
| Auditoria da trilha documental | 13 achados verificados com arquivo:linha em [`docs/AUDIT_VERIFIED.md`](docs/AUDIT_VERIFIED.md) |
| Validação | 97 testes aprovados com Python 3.10 (execução de 22/10/2026: 84 + 13 do áudio v4) + 1 teste Docling real opt-in aprovado em 20/10; lab v5 não conclui neste ambiente (NOT_RUN) |
| Benchmark Whisper | Executado (small/medium/large-v3, GPU e CPU, áudio sintético); RTF, latência e VRAM **provisórios** (carga externa alta) — ver [Resultados](#-resultados) |
| Benchmark público de OCR | Ainda não realizado |
| Empacotamento reproduzível | `pyproject.toml` para `ocr_core`; sem lockfile das gerações antigas |

> O projeto já contém componentes executáveis, mas não é apresentado como serviço pronto para produção. Modelos, GPU, drivers, rede, documentos reais e pipelines pesados têm requisitos próprios descritos nas limitações.

---

## Descrição / contexto

Documentos digitalizados, fluxogramas, apresentações, reuniões e vídeos normalmente chegam como arquivos sem estrutura diretamente aproveitável. Extrair apenas texto não preserva relações visuais, hierarquia, ordem de leitura, tabelas, timestamps ou conexões entre etapas de um processo.

O OCR pesquisa uma camada local de **Document Intelligence e Speech Processing** capaz de:

- extrair texto, layout, tabelas, nós e conectores;
- reconstruir documentos e processos em formatos editáveis;
- transcrever áudio, vídeo e fontes web com timestamps;
- produzir contratos estruturados para sistemas downstream;
- rotear entradas automaticamente para o pipeline adequado;
- manter histórico, fila e deduplicação sem depender de uma API paga.

---

## 🌱 Como nasceu

O repositório começou como um notebook para OCR de PDFs digitalizados com Tesseract. A necessidade de preservar estrutura visual levou à criação do docflow, dos detectores OCR3–OCR5 e de um manifesto intermediário. Em paralelo, a trilha de áudio evoluiu do Whisper original para faster-whisper com aceleração e ingestão web.

Essa evolução originou quatro frentes integradas:

1. **OCR e visão computacional:** texto, formas, cores, regiões e conectores.
2. **Document AI:** layout profundo, tabelas e ordem de leitura com Docling.
3. **Audio Intelligence:** transcrição, legendas, timestamps e relatórios.
4. **Reconstrução e automação:** manifestos, diagramas editáveis e central de processamento.

As gerações continuam lado a lado para preservar experimentos reproduzíveis e decisões técnicas.

---

## 🎯 Objetivos

- Processar documentos que não possuem camada de texto confiável.
- Preservar estrutura, posição e relações visuais além do OCR textual.
- Converter fluxogramas em grafos com nós, conectores e semântica preliminar BPMN.
- Extrair tabelas e conteúdo hierárquico para análise e RAG.
- Transcrever mídia local sem enviar o conteúdo a serviços de nuvem.
- Gerar saídas abertas e interoperáveis.
- Medir qualidade com confiança, ground truth, WER e CER.
- Manter um laboratório versionado para comparar técnicas tradicionais e modelos modernos.

---

## 🔬 Linha de pesquisa e desenvolvimento

```mermaid
flowchart TB
    a["Aquisição local"] --> b["OCR / Speech-to-Text"] --> c["Layout, regiões e relações"]
    c --> d["Representação intermediária estruturada"] --> e["Métricas e validação"]
    e --> f["Exportação / reconstrução / RAG"] --> g["Automação de workflows e agentes de IA"]
```

O foco não é somente reconhecer caracteres. O objetivo é investigar quanto da estrutura original pode ser recuperada, validada e convertida para formatos que continuem úteis depois da extração.

---

## 🏗️ Arquitetura geral

```text
                         FONTES DE ENTRADA
       ┌────────────────────────┼────────────────────────┐
       ▼                        ▼                        ▼
 PDF · DOCX · PPTX        Áudio · Vídeo           URL de mídia
 PNG · JPG · TIFF             local                   web
       │                        │                        │
       └───────────────┬────────┴──────────────┬─────────┘
                       ▼                       │
             ┌─────────────────────┐           │
             │ Central Cognitiva   │           │
             │ tipo · hash · fila  │           │
             │ SQLite · watcher    │           │
             └──────────┬──────────┘           │
                        │                      │
          ┌─────────────┴─────────────┐        │
          ▼                           ▼        ▼
 ┌──────────────────┐      ┌──────────────────────────┐
 │ Document pipeline│      │ Multimodal transcription│
 │ Docling / OCR5   │      │ FFmpeg / yt-dlp         │
 │ OpenCV / docflow │      │ faster-whisper / VAD    │
 └─────────┬────────┘      └────────────┬─────────────┘
           │                            │
           ▼                            ▼
 Markdown · JSON · chunks       TXT · SRT · VTT · JSON
 manifesto · render             XLSX · HTML interativo
           │
           ▼
 Mermaid · draw.io · BPMN · PPTX · DOCX · SVG · PNG
```

### Princípios de projeto

- **Local-first:** documentos e mídia local permanecem na máquina.
- **Sem LLM obrigatório:** OCR, parsing, detecção e exportação funcionam sem API generativa.
- **Representação intermediária:** o manifesto JSON desacopla extração e reconstrução.
- **Fallbacks explícitos:** CPU/GPU, Tesseract/EasyOCR e watchdog/polling.
- **Preservação de gerações:** arquivos funcionais não são sobrescritos durante mudanças arquiteturais.
- **Saídas abertas:** Markdown, JSON, XML BPMN, Mermaid, draw.io, legendas e documentos Office.

---

## 🧩 Módulos principais

| Módulo | Responsabilidade | Saídas principais |
|---|---|---|
| src/ocr_core/ | motor documental reutilizável: `extract(path, config) -> DocumentResult` | `document_result.json` (schema em `schemas/`), Markdown, chunks ancorados |
| scripts/docling_pipeline_v4.py | CLI do `ocr_core` (sucessor do v3) | idem; exit 0/3/2 = COMPLETED/PARTIAL/FAILED |
| scripts/central_cognitiva_v4.py | watcher com debounce, idempotência por pipeline/config, timeout, DLQ | diretórios por job + `central_cognitiva_v4.sqlite` |
| scripts/central_cognitiva_v3.py | watcher, roteamento, fila e auditoria (preservado) | diretórios por job + SQLite |
| scripts/docling_pipeline_v3.py | layout, tabelas, reading order e chunks (preservado) | Markdown, JSON e chunks RAG |
| scripts/extrator_multimodal_v3.py | mídia local/web e transcrição | TXT, SRT, VTT, JSON, XLSX e HTML |
| scripts/extrator_audio_v4.py | diagnóstico DSP, tratamento de voz e transcrição com confiança | TXT com tempo, TXT, SRT, VTT, JSON e XLSX |
| scripts/laboratorio_audio_v5.py + scripts/matlab, scripts/octave | comparação de 19 tratamentos de sinal, diarização e alinhamento | JSON/CSV de métricas, WAVs tratados, relatório Markdown |
| scripts/compressor_video_v1.py | compressão de vídeo por alvo em MB, %, presets, CRF ou bitrate (CPU/NVENC) | MP4/MKV + SSIM + relatório JSONL |
| scripts/manifest_to_diagram.py | reconstrução de processos | MMD, MD, draw.io e BPMN |
| scripts/docflow.py | análise e reconstrução local sem LLM | JSON, PNG, SVG, PPTX e DOCX |
| scripts/run_ocr3_backtest.py | pipeline OCR3 e comparação | artefatos OCR e métricas |
| scripts/run_ocr4_superocr.py | OCR regional e EasyOCR | manifesto e relatórios |
| scripts/gerar_ocr5_notebook.py | fonte versionável do notebook OCR5 v2 | notebook IPYNB |
| notebooks/OCR Document | experimentos documentais por geração | análises e artefatos |
| notebooks/OCR Audio | experimentos de transcrição por geração | transcrições e relatórios |
| tests/test_v3_components.py | testes locais dos componentes v3 | validação unitária leve |
| tests/test_extrator_audio_v4.py | DSP com sinal sintético, heurísticas de confiança e exportação v4 (sem GPU) | validação unitária leve |
| tests/test_compressor_video_v1.py | planejamento de bitrate/presets e compressão real de vídeo sintético | 16 testes |
| tests/test_ocr_core.py | roteamento, PDF nativo, OCR, idempotência, schema e chunks do `ocr_core` | 19 testes |
| tests/test_central_cognitiva_v4.py | verificação por manifesto, idempotência, colisão, timeout, DLQ e debounce | 15 testes |
| tests/test_docling_pipeline_v4.py | CLI v4 ponta a ponta (Docling real opt-in) | 3 testes + 1 opt-in |

Os scripts gerar_*.py restantes preservam estudos de reconstrução de apresentações, fluxos, organogramas e shapes editáveis que serviram como casos de desenvolvimento do pipeline.

---

## ⚙️ Funcionamento

### 1. Central Cognitiva

A Central Cognitiva oferece um ponto de entrada comum para os pipelines. A **v4** (`scripts/central_cognitiva_v4.py`, recomendada) corrige os achados A-04 a A-08 da auditoria; a v3 continua no repositório:

1. monitora uma pasta com watchdog ou polling; rajadas de eventos passam por **debounce**;
2. aguarda o arquivo ficar estável (tamanho, mtime e abertura);
3. identifica documentos, imagens, áudio, vídeo ou arquivos contendo URL;
4. calcula a chave de idempotência `sha256(arquivo) + versão do pipeline + hash da configuração` — mudar engine ou modelo reprocessa, sem apagar o histórico;
5. registra o job; um índice único impede dois jobs da mesma chave em andamento, inclusive entre processos;
6. delega ao CLI especializado **com timeout**, gravando stdout/stderr em `processamento.log`;
7. decide o status pelo **manifesto de saída** (`document_result.json`), não pelo exit code: `COMPLETED`, `NEEDS_REVIEW` (documento parcial) ou `FAILED` com `reason_code`;
8. grava em `<categoria>/<job>_<sha12>_<nome>` via pasta temporária + rename (sem colisão de nomes iguais);
9. após `--max-attempts` falhas a chave vai para `DEAD_LETTER`; jobs órfãos de um crash viram `LEASE_EXPIRED`.

Extensões reconhecidas:

| Categoria | Extensões |
|---|---|
| Documento/imagem | PDF, DOCX, PPTX, PNG, JPG, JPEG, TIFF, BMP, WEBP |
| Áudio | MP3, WAV, M4A, AAC, FLAC, OGG, WMA |
| Vídeo | MP4, MKV, AVI, MOV, WEBM, FLV, M4V |
| Link web | URL, TXT ou LINK cuja primeira linha seja HTTP/HTTPS |

### 2. Document Intelligence

```mermaid
flowchart TB
    a["Documento"] --> b["Parsing / renderização"] --> c["OCR híbrido e pré-processamento"]
    c --> d["Layout, tabelas, regiões<br/>e ordem de leitura"] --> e["Grafo visual: nós, conectores,<br/>fases e lanes"]
    e --> f["Markdown · JSON · chunks<br/>· manifesto · render"]
```

- **`ocr_core` (v4):** motor reutilizável por import. Roteia pelo conteúdo (magic bytes): PDF com camada de texto via PyMuPDF (blocos com bbox em pt), páginas escaneadas e imagens via Tesseract (linhas com bbox e confiança do próprio motor), DOCX/PPTX e layout profundo via Docling. Toda falha vira `reason_code`; **nenhum texto substituto é gerado** e documento `FAILED` não produz chunks.
- **Docling v3 (preservado):** processa PDF, DOCX, PPTX e imagens; exporta Markdown estruturado, JSON e chunks. Seus fallbacks podem gravar texto genérico e engolir erros (A-01/A-02 em `docs/AUDIT_VERIFIED.md`) — para novos usos prefira o v4.
- **OCR5:** representa elementos visuais com coordenadas, dimensões, cores, texto, tipo semântico e confiança.
- **docflow:** analisa imagem/PPTX/DOCX, salva analysis.json e pode renderizar ou exportar PPTX/DOCX.
- **Métricas:** os notebooks OCR suportam comparação por WER, CER, fuzzy ratio e ground truth manual.

### 3. Audio Intelligence

```mermaid
flowchart LR
    a["Arquivo local ou URL"] --> b["yt-dlp / FFmpeg"] --> c["WAV temporário"]
    c --> d["faster-whisper + CTranslate2"] --> e["VAD + batch quando disponível"]
    e --> f["TXT · SRT · VTT · JSON · XLSX · HTML"]
```

O motor escolhe CUDA com float16 quando uma GPU compatível está disponível e usa CPU com int8 como fallback. O cache SQLite diferencia conteúdo por hash e evita transcrições idênticas, salvo quando a execução usa a opção de ignorar cache.

**Áudio ruidoso (v4).** Para gravações de celular em sala (fala distante, várias pessoas, ventilação), o `extrator_audio_v4.py` acrescenta uma etapa de processamento digital de sinais antes do reconhecimento e uma de verificação depois:

```mermaid
flowchart TB
    a["Diagnóstico DSP"] --> b["Tratamento FFmpeg voz"] --> c["faster-whisper large-v3<br/>anti-alucinação"]
    c --> d["Confiança por palavra<br/>e trechos com [?]"] --> e["2ª passada nas<br/>regiões duvidosas"]
    e --> f["Saídas com confiança"]
```

| Etapa | Detalhe |
|---|---|
| Diagnóstico DSP | RMS por segundo em dBFS, SNR estimado, crest factor, PSD piso × fala por banda, picos tonais |
| Tratamento FFmpeg "voz" | passa-alta 100 Hz → compressor 4:1 → limitador |
| faster-whisper large-v3 | decodificação anti-alucinação: sem condicionar no texto anterior, fallback de temperatura, limiar de compressão, VAD calibrado |
| Confiança | confiança por palavra + detector de repetição/caixa-alta → trechos duvidosos marcados com `[?]` |
| 2ª passada | só nas regiões duvidosas, a partir de cadeias alternativas (fica a de maior confiança) |
| Saídas | TXT com tempo · TXT corrido · SRT · VTT · JSON (com palavras) · XLSX com confiança |

O compressor ajuda porque o Whisper limita o espectrograma a 8 dB abaixo do pico de cada janela de 30 s: um transiente forte "apaga" a fala baixa da mesma janela. Na gravação usada para calibrar, a redução de ruído espectral (`afftdn`) e a normalização dinâmica agressiva (`dynaudnorm`) **pioraram** o reconhecimento e ficaram só como opções de comparação.

**Laboratório de tratamento de sinal (v5).** O `laboratorio_audio_v5.py` compara 19 tratamentos nos mesmos trechos, todos avaliados pelo mesmo Whisper:

| Família | Métodos | Execução |
|---|---|---|
| Base | áudio bruto, cadeia `voz` do v4 | FFmpeg |
| DSP clássico | Wiener na STFT (*decision-directed*), wavelet BayesShrink, **EMD** e **VMD** (decompõe em componentes e reconstrói só a faixa da voz), spectral gating | Python (SciPy, PyWavelets, PyEMD, vmdpy, noisereduce) |
| MATLAB R2023a | `wdenoise`, `vmd` por quadros, Wiener + `detectSpeech` | MATLAB Engine (`scripts/matlab/*.m`) |
| GNU Octave 11 | Wiener com STFT própria, wavelet LTFAT | `octave-cli` (`scripts/octave/*.m`) |
| Realce neural | DeepFilterNet3, Demucs (faixa de voz), MetricGAN+, SepFormer, MossFormer2, FRCRN, MossFormerGAN | GPU |
| Pós-processamento | diarização ECAPA + clustering (pyannote com `HF_TOKEN`), alinhamento WhisperX, separação MossFormer2 | GPU |

Métricas: confiança média por palavra, % suspeito, DNSMOS (qualidade perceptual sem referência), divergência do texto vs. áudio bruto e — quando existe gabarito humano em `saida_transcricao/laboratorio_v5/referencias/<trecho>.txt` — WER/CER. APIs pagas (AssemblyAI, Deepgram, Google, Azure, OpenAI, pyannoteAI, correção por LLM) ficam registradas em `CAMINHOS_API`, sem execução.

Resultado na gravação de referência (reunião de 73 min, 4 trechos de 60 s):

| Grupo | Métodos | Ganho médio de confiança vs. controles |
|---|---|---|
| Acima do piso de ruído | EMD (Python), MossFormerGAN, cadeia `voz` do v4 | +0,014 a +0,018 (quase todo no trecho mais difícil) |
| Dentro do ruído | MossFormer2, DeepFilterNet3, wavelet | −0,012 a +0,004 |
| Pioram | Wiener (Python/MATLAB/Octave), VMD, LTFAT, Demucs, noisereduce | −0,014 a −0,072 |
| Destrutivos | FRCRN, `wdenoise`, MetricGAN+, SepFormer | −0,09 a −0,24 |

Dois cuidados que o laboratório revelou: (1) o Whisper muda a saída com ruído inaudível a −50 dB — por isso a base é a média de 3 controles com ruído e só contam trechos onde eles concordam; (2) qualidade perceptual (DNSMOS) não prevê transcrição — as redes neurais "soam" melhor sem transcrever melhor. Confiança do modelo não é acerto: a conclusão definitiva exige WER contra gabarito humano.

#### Benchmark Whisper v1 (2026-10-22)

`python scripts/benchmark_whisper_v1.py` compara faster-whisper `small` / `medium` / `large-v3` em GPU (`float16`; `int8_float16` só no `large-v3`) e CPU (`int8`) sobre **áudio sintético de 94 s** (voz SAPI local, roteiro de 187 palavras em `benchmarks/whisper_v1/texto_verdade.txt`) limpo e com ruído a 10 dB. As referências `_RASCUNHO` do laboratório v5 são saída do próprio Whisper e **não** foram usadas como verdade. Resultados em `benchmarks/whisper_v1/` (`RELATORIO.md`, CSV, JSON, gráfico).

| Modelo | Disp./compute | WER limpo | WER ruído 10 dB | CER limpo | RTF limpo* | VRAM pico Δ* |
|---|---|---|---|---|---|---|
| small | GPU float16 | 0,032 | 0,048 | 0,019 | 0,045 | 898 MiB |
| medium | GPU float16 | 0,021 | 0,043 | 0,013 | 0,066 | 2152 MiB |
| large-v3 | GPU float16 | 0,021 | 0,032 | 0,016 | 0,115 | 4101 MiB |
| large-v3 | GPU int8_float16 | 0,021 | 0,027 | 0,016 | 0,096 | 2248 MiB |
| small | CPU int8 | 0,032 | — | 0,019 | 0,544 | — |
| medium | CPU int8 | 0,032 | — | 0,021 | 2,202 | — |
| large-v3 | CPU int8 | 0,021 | — | 0,016 | 3,849 | — |

**Leitura honesta:** WER/CER são determinísticos (parâmetros fixos, `temperature=0`) e se repetiram entre execuções. `*` **RTF, latência e pico de VRAM são provisórios**: nas 11 medições a máquina estava com carga externa alta (outros trabalhos usando CPU/GPU; marcadas ⚠ no relatório), então não sustentam ranking de velocidade. Uma execução anterior, também sob concorrência, variou ~8× no RTF do mesmo modelo e ficou arquivada em `benchmarks/whisper_v1/historico_execucao_concorrente_2026-10-21/`. Fala sintética limpa não representa reunião real: o WER serve para comparar modelos entre si, não como taxa de erro de produção. Para números limpos, rode com a máquina ociosa e `--esperar-ocioso`; para fala real, `--audio` + `--referencia` (transcrição revisada por humano).

### 4. Reconstrução de diagramas

O exportador recebe um replication_manifest.json com nós e conectores e gera:

- Mermaid em arquivo MMD;
- Markdown contendo bloco Mermaid;
- XML nativo draw.io/diagrams.net;
- BPMN 2.0 com nós, sequence flows e informação gráfica.

A Central tenta essa exportação depois do pipeline documental somente quando encontra um manifesto compatível na saída. O CLI Docling atual não produz esse manifesto sozinho; essa ponte permanece parcial e depende da saída OCR5.

### 5. Compressão de vídeo

`scripts/compressor_video_v1.py` e o notebook `notebooks/OCR Video/Compressor_Video_v1.ipynb` (input do vídeo + seleção do modo por widgets) reproduzem localmente, via FFmpeg, os modos dos compressores online pagos:

| Modo | Como funciona |
|---|---|
| Tamanho alvo (MB) | bitrate calculado pela duração; *two-pass* em H.264/H.265; recalibra e recodifica se passar do alvo; resolução escolhida pelo bitrate disponível |
| Percentual do original | mesmo motor, alvo = % × tamanho original |
| Preset pequeno / médio / grande | CRF 30/26/21, resolução máxima 720p/1080p/original, AAC 96/128/192k |
| Qualidade constante (CRF) | escala do x264, convertida para a escala de cada encoder |
| Bitrate fixo | bitrate de vídeo em kbps |
| Comparar | gera todos os presets (+ alvo em MB) e mostra a tabela |

Codecs H.264, H.265 e AV1 em CPU e NVENC (GPU NVIDIA), detectados por teste na máquina. Opções de velocidade, resolução, FPS, áudio e container (MP4/MKV). Nunca aumenta resolução, FPS nem o bitrate além do original; nunca sobrescreve saídas (`_v2`, `_v3`); mede SSIM contra o original e registra cada execução em `saida_video/relatorio_compressao.jsonl`.

Caso real: vídeo de 100,3 MB (113 s, 1918×1078) comprimido para 50 MB em H.264 two-pass → **46,9 MB, resolução mantida, SSIM 0,991**, em 134 s numa CPU de desktop.

```bash
python scripts/compressor_video_v1.py "video.mp4" --modo alvo --alvo-mb 50 --medir-qualidade
python scripts/compressor_video_v1.py "video.mp4" --modo comparar --alvo-mb 50 --codec h265
python scripts/compressor_video_v1.py --listar   # vídeos encontrados e codecs disponíveis
```

---

## 🧪 Validação

### Verificado em 2026-10-22 (suíte completa, versão 3.1.0)

Comando: `py -3.10 -m pytest -q -p no:cacheprovider <arquivos>` com `PYTHONPATH=src` (Python 3.10, Windows 11).

| Execução | Resultado |
|---|---|
| `test_ocr_core`, `test_central_cognitiva_v4`, `test_docling_pipeline_v4`, `test_benchmark_whisper_v1`, `test_v3_components`, `test_compressor_video_v1` | **84 passed, 1 skipped** em 246 s (o skip é o teste Docling real, que exige `OCR_RUN_DOCLING=1`) |
| `test_extrator_audio_v4` | **13 passed** em 72 s |
| `test_laboratorio_audio_v5` | NOT_RUN — não conclui neste ambiente |

Total: **97 aprovados**. O teste de Docling real (opt-in) foi aprovado em 20/10 (309 s), abaixo.

### Verificado na revisão da trilha documental (2026-10-20)

Comando: `py -3.10 -m pytest tests -q` (por arquivo, Python 3.10, Windows 11).

| Suíte | Resultado |
|---|---|
| `tests/test_ocr_core.py` | 19 PASS (inclui OCR Tesseract real em imagem sintética) |
| `tests/test_central_cognitiva_v4.py` | 15 PASS (processadores falsos; sem GPU/Whisper) |
| `tests/test_docling_pipeline_v4.py` | 3 PASS + 1 opt-in `OCR_RUN_DOCLING=1` PASS (Docling 2.107 real, 309 s com carga de modelos) |
| `tests/test_v3_components.py` | 6 PASS |
| `tests/test_compressor_video_v1.py` | 16 PASS |
| `tests/test_extrator_audio_v4.py` | 13 PASS |
| `tests/test_laboratorio_audio_v5.py` | NOT_RUN — não conclui neste ambiente (trava após 10 testes; problema pré-existente, fora desta revisão) |

- os 13 achados da auditoria estão em [`docs/AUDIT_VERIFIED.md`](docs/AUDIT_VERIFIED.md); A-01 e A-02 foram reproduzidos executando o v3;
- fixtures geradas em tempo de teste (PyMuPDF/Pillow) — nenhum documento real ou binário novo versionado;
- **não verificado**: documentos reais escaneados em lote, desempenho por página, EasyOCR dentro do `ocr_core` (não é usado), Central v4 com Whisper real.

### Verificado na revisão de 2026-09-29

- compilação dos dois componentes v3 e da suíte de testes;
- 6 testes aprovados com Python 3.10;
- geração Mermaid;
- XML draw.io sintaticamente válido;
- XML BPMN sintaticamente válido;
- escrita dos quatro formatos do exportador;
- CRUD, transições e estatísticas da fila SQLite;
- classificação de documentos, mídia e arquivos com URL;
- existência dos links locais do README;
- sincronização do commit local com origin/main.

### Não verificado nesta revisão

- download e inferência dos modelos Docling;
- execução completa de Tesseract/EasyOCR em documentos reais;
- transcrição Whisper em CPU ou GPU;
- CUDA, CTranslate2 e drivers NVIDIA;
- ingestão real por yt-dlp;
- fidelidade visual dos formatos reconstruídos em ferramentas externas;
- notebooks executados de ponta a ponta;
- desempenho histórico registrado para a RTX 3060 Ti.

Os registros do projeto relatam ganhos expressivos do faster-whisper batched no hardware original, mas esses números devem ser tratados como observação experimental, não como benchmark reproduzido ou garantia de desempenho.

### Verificado na revisão de áudio v4 (2026-10-08)

- 19 testes aprovados (`tests/`), incluindo 13 do v4 com sinal sintético e sem GPU;
- transcrição real em GPU (RTX 3060 Ti, CUDA, CTranslate2) de uma gravação de reunião de 73 min: 9,1–9,6× tempo real com `large-v3`, confiança média por palavra 0,84 e 0,7–0,8% do tempo marcado como duvidoso, em duas execuções;
- `Extrator_Audio_Profissional_v4.ipynb` executado de ponta a ponta com `jupyter nbconvert --execute`;
- benchmark isolado (um processo por configuração) do lote v3 e dos modos v4 em trechos de 5 min;
- cache do v3: acerto em 0,03 s, mas a chave ignora o modelo (ver CHANGELOG › Conhecido).

Esses números vêm de **uma** gravação; servem para comparar configurações entre si, não como garantia para outros áudios.

### Verificado no laboratório v5 (2026-10-08)

- 30 testes aprovados (`tests/`), incluindo 11 do laboratório com sinal sintético;
- 19 tratamentos + 3 controles × 4 trechos transcritos sem erro (88 combinações), com DNSMOS e métricas de texto;
- `Laboratorio_Audio_v5.ipynb` (Python), `Laboratorio_Audio_v5_MATLAB.ipynb` (kernel MATLAB) e `Laboratorio_Audio_v5_Octave.ipynb` (kernel Octave) executados de ponta a ponta com `nbconvert`;
- diarização ECAPA (3 falantes no trecho típico, plausível mas sem gabarito), alinhamento WhisperX (195 palavras) e separação MossFormer2 executados;
- **não verificado**: WER/CER (aguarda gabarito humano), diarização pyannote (`BLOCKED_BY_CONFIGURATION`: sem `HF_TOKEN`), APIs pagas (apenas registradas).

---

## 🧩 Evolução por geração

### Documentos

| Geração | Motor principal | Evolução | Situação |
|---|---|---|---|
| OCR3 | Tesseract + docflow | Otsu/Sauvola, análise visual e backtest | Preservado |
| OCR4 | RegionOCR + EasyOCR | crop por nó, upscale LANCZOS, DPI 450 e manifesto v2 | Preservado |
| OCR5 | OpenCV + Hough + regras BPMN | NodeDetector, ConnectorDetector e manifesto v3 | Preservado |
| OCR5 v2 | OCR5 + paralelismo | from_node/to_node, ground truth e filtro de falsos positivos | Ativo |
| Docling v3 | Docling + DocLayNet + TableFormer | layout, tabelas, reading order e chunks RAG | Preservado |
| v4 / `ocr_core` | PyMuPDF + Tesseract + Docling (adapters) | contrato JSON versionado, erros tipados, chunks ancorados, `max_pages` real, idempotência por config | **Recomendado para documentos gerais** |

### Áudio, vídeo e web

| Geração | Motor principal | Evolução | Situação |
|---|---|---|---|
| v1 | openai-whisper | fluxo sequencial e exportação básica | Preservado |
| v2 | faster-whisper | CTranslate2, VAD e float16/int8 | Ativo |
| v3 | faster-whisper batched + yt-dlp | mídia web, cache SHA-256 e relatório interativo | Recomendado para mídia web |
| v4 | faster-whisper large-v3 + DSP FFmpeg | diagnóstico de sinal, tratamento de voz, confiança por palavra, refinamento em 2 passadas, modelo carregado uma vez | Recomendado para áudio local ruidoso |

---

## 🛠️ Tecnologias

| Camada | Tecnologias |
|---|---|
| Linguagem e experimentação | Python 3.10, Jupyter Notebook |
| OCR | Tesseract, pytesseract, EasyOCR |
| Visão computacional | OpenCV, Pillow, NumPy, scikit-image |
| Document AI | IBM Docling, DocLayNet, TableFormer |
| PDF e Office | Poppler, pdf2image, pdfplumber, PyMuPDF, python-pptx, python-docx |
| Transcrição | faster-whisper, openai-whisper, CTranslate2, Silero VAD |
| Mídia | FFmpeg, imageio-ffmpeg, yt-dlp |
| Dados e métricas | pandas, openpyxl, jiwer, rapidfuzz, SQLite |
| Renderização | matplotlib, reportlab, SVG, HTML |
| Diagramas | Mermaid, draw.io XML, BPMN 2.0 XML |
| Aceleração opcional | PyTorch, NVIDIA CUDA, float16 |

---

## 📦 Contratos de saída

| Pipeline | Artefato | Uso downstream |
|---|---|---|
| ocr_core / v4 | `document_result.json` — contrato `ocr-core/document-result/1.0.0` ([schema](schemas/document_result.schema.json)) | integração por outros repositórios: status, proveniência (sha256, parser e versão medida, config_hash, idempotency_key), páginas, blocos com bbox/âncora, tabelas, erros |
| ocr_core / v4 | `<nome>_chunks_rag.json` (só se utilizável) | embeddings com `document_id`, páginas e âncoras de origem |
| Docling | Markdown estruturado | leitura humana, indexação e RAG |
| Docling | JSON hierárquico | integração programática |
| Docling | chunks RAG em JSON | embeddings e recuperação |
| OCR5 | manifesto estrutural | reconstrução e análise de grafos |
| docflow | analysis.json | renderização e exportação desacopladas |
| Transcrição | TXT/SRT/VTT | texto e legendas |
| Transcrição | JSON/XLSX | análise temporal e automação |
| Transcrição | HTML | revisão com player sincronizado |
| Diagram exporter | MMD/draw.io/BPMN | edição e interoperabilidade |

---

## 📊 Resultados

O repositório entrega hoje:

- uma trilha completa de evolução de OCR tradicional para Document AI;
- um manifesto estrutural para representar diagramas;
- exportação independente para três ecossistemas de diagramas;
- transcrição multimodal com cache e seis formatos de saída;
- uma central local que unifica roteamento, auditoria e deduplicação;
- CLIs para uso fora do Jupyter;
- notebooks para exploração e comparação;
- documentação histórica e roadmap rastreável;
- testes leves que não exigem modelo, câmera, GPU ou rede.

O resultado mais importante é a separação entre **extração**, **representação estruturada** e **exportação**. Isso permite evoluir cada etapa sem acoplar toda a solução a um único motor.

### Trilha documental v4 (`ocr_core`)

- 19 testes do `ocr_core` (incluem OCR Tesseract real em imagem sintética), 15 da Central v4 e 3 do pipeline v4 aprovados em 22/10/2026; Docling 2.107 real aprovado em 20/10 (309 s com carga de modelos);
- A-01 e A-02 da auditoria foram **reproduzidos** no v3 antes da correção: um `.docx` virava o texto `"Processamento de relatorio.docx"` e um Tesseract inexistente virava `texto: ''` sem erro registrado — origem em [`docs/AUDIT_VERIFIED.md`](docs/AUDIT_VERIFIED.md).

### Benchmark Whisper v1 (faster-whisper, RTX 3060 Ti, áudio sintético de 94 s)

Fonte: [`benchmarks/whisper_v1/RELATORIO.md`](benchmarks/whisper_v1/RELATORIO.md), gerado por `scripts/benchmark_whisper_v1.py` em 22/10/2026. O áudio é fala sintética (voz SAPI local) de 187 palavras, com texto-verdade conhecido: o **WER/CER compara os modelos entre si numa fala limpa e regular**; não representa fala espontânea de reunião.

| Modelo | Disp. / compute | Condição | WER | CER | RTF* | VRAM pico Δ* (MiB) |
|---|---|---|---|---|---|---|
| small | GPU float16 | limpo | 0,032 | 0,019 | 0,045 | 898 |
| small | GPU float16 | ruído 10 dB | 0,048 | 0,021 | 0,049 | 759 |
| medium | GPU float16 | limpo | 0,021 | 0,013 | 0,066 | 2152 |
| medium | GPU float16 | ruído 10 dB | 0,043 | 0,029 | 0,060 | 2156 |
| large-v3 | GPU float16 | limpo | 0,021 | 0,016 | 0,115 | 4101 |
| large-v3 | GPU float16 | ruído 10 dB | 0,032 | 0,026 | 0,102 | 4036 |
| large-v3 | GPU int8_float16 | limpo | 0,021 | 0,016 | 0,096 | 2248 |
| large-v3 | GPU int8_float16 | ruído 10 dB | 0,027 | 0,022 | 0,185 | 2288 |
| small | CPU int8 | limpo | 0,032 | 0,019 | 0,544 | — |
| medium | CPU int8 | limpo | 0,032 | 0,021 | 2,202 | — |
| large-v3 | CPU int8 | limpo | 0,021 | 0,016 | 3,849 | — |

\* **Provisórios.** As 11 linhas foram medidas com carga externa alta (outros processos usando CPU e GPU), sinalizadas com ⚠ no relatório. RTF e latência **não devem ser usados para ranquear modelos**: numa rodada anterior, também sob concorrência (arquivada em [`benchmarks/whisper_v1/historico_execucao_concorrente_2026-10-21/`](benchmarks/whisper_v1/historico_execucao_concorrente_2026-10-21/)), o mesmo modelo variou cerca de 8× em RTF. A VRAM é o pico do dispositivo menos a linha de base (NVML no Windows não separa por processo). O que sustenta leitura: WER/CER entre modelos, e a ordem de grandeza GPU (RTF 0,05–0,19) contra CPU (RTF 0,54–3,85).

---

## 🖼️ Evidências

<p align="center">
  <a href="benchmarks/whisper_v1/benchmark_whisper_v1.png"><img src="benchmarks/whisper_v1/benchmark_whisper_v1.png" width="100%" alt="Benchmark Whisper v1"></a>
  <br><sub>Benchmark Whisper v1 em áudio sintético com texto-verdade conhecido: WER, RTF e pico de VRAM por modelo e dispositivo. RTF, latência e VRAM são provisórios (carga externa alta); WER/CER são válidos. Dados em <code>benchmarks/whisper_v1/</code>.</sub>
</p>

A auditoria da trilha documental, com evidência por arquivo e linha, está em [docs/AUDIT_VERIFIED.md](docs/AUDIT_VERIFIED.md).

---

## 🚀 Aplicações

### Digitalização e arquivo

- tornar PDFs escaneados pesquisáveis;
- extrair conteúdo de formulários e relatórios;
- organizar acervos documentais locais;
- converter tabelas em dados analisáveis.

### Engenharia de processos

- recuperar fluxogramas rasterizados;
- mapear nós e relações de processos;
- criar uma base editável em Mermaid, draw.io ou BPMN;
- comparar versões futuras de manifestos.

### Pesquisa e conhecimento

- preparar documentos para RAG;
- gerar chunks com contexto documental;
- produzir corpus estruturado para análise;
- transcrever entrevistas, aulas, reuniões e webinars.

### Automação local

- monitorar uma pasta de entrada;
- classificar e encaminhar arquivos;
- evitar processamento duplicado;
- registrar status e duração dos jobs em SQLite.

---

## 🔭 Visão de longo prazo

A direção do projeto é uma plataforma local em que documentos e mídia entram por uma fila única e saem como evidências estruturadas, versionadas e interoperáveis. Nesse desenho, OCR e transcrição são apenas a primeira camada; o valor maior está na recuperação de relações, validação de qualidade e preparação segura para sistemas analíticos e agentes.

---

## 🗺️ Roadmap

### Curto prazo

- consolidar dependências por perfil de execução (o `ocr_core` já tem extras `ocr`, `docling`, `central`, `test`);
- benchmark do `ocr_core` em documentos escaneados públicos (CER/WER por resolução e tempo por página);
- ligar a saída do `ocr_core` ao OCR5 (ponte de diagramas, A-14);
- validar notebooks de ponta a ponta em ambiente limpo;
- documentar instalação de Tesseract, Poppler, FFmpeg, Docling e CUDA;
- corrigir ou isolar o hang histórico do EasyOCR no script OCR4 standalone.

### Médio prazo

- benchmark público de OCR, layout e diagramas;
- teste de fidelidade visual para Mermaid, draw.io e BPMN;
- detecção de diferenças entre versões de manifesto;
- melhorar associação de conectores e nós;
- comparar modelos Whisper destilados.

### Longo prazo

- detector treinado para diagramas, como YOLO ou DETR;
- conectores baseados em modelo aprendido;
- reconstrução ponta a ponta com shapes editáveis;
- fila distribuída e observabilidade operacional;
- integração segura com bancos vetoriais e agentes.

O backlog detalhado, incluindo itens implementados, descartados e suas justificativas, está em [ROADMAP.md](ROADMAP.md).

---

## 🕓 Histórico e Mudanças

| Versão | Data | O que mudou |
|---|---|---|
| 3.1.0 | 2026-10-22 | trilha documental v4 (pacote `ocr_core`), áudio v4/v5, compressor de vídeo e benchmark Whisper; nenhum arquivo v2/v3 alterado |
| 3.0.0 | 2026-09-29 | motor multimodal de transcrição e mídias web (v3): ingestão via `yt-dlp` e inferência em lote no `faster-whisper` |
| 2.1.0 | 2026-08-24 | `from_node`/`to_node` nos conectores do manifesto OCR5, ground truth manual (WER/CER real), filtro de plausibilidade no `NodeDetector` |
| 2.0.0 | 2026-08-01 | pipeline OCR5 com `NodeDetector`, `ConnectorDetector` (Hough) e `SemanticTyper` |
| 1.0.0 | — | extrator inicial com Tesseract e Poppler, notebook Whisper original e `docflow.py` |

Detalhes em [CHANGELOG.md](CHANGELOG.md) e evolução cronológica em [HISTORICO.md](HISTORICO.md).

---

## 🧱 Versionamento por geração

Este laboratório não sobrescreve deliberadamente notebooks funcionais ao mudar de arquitetura. Novas gerações recebem sufixos como _v2 e _v3.

O Git continua sendo a fonte do histórico fino, enquanto a preservação lado a lado permite:

- comparar decisões de implementação;
- reproduzir experimentos antigos;
- demonstrar a evolução dos motores;
- manter um fallback conhecido durante pesquisa.

O notebook OCR5 v2 é gerado por scripts/gerar_ocr5_notebook.py. Para alterá-lo, edite o gerador e regenere o IPYNB, evitando mudanças manuais difíceis de revisar.

---

## 🔮 Próximos Passos

**Concluídos nesta versão (3.1.0)**
- ✅ `ocr_core` com contrato JSON versionado, proveniência e erros tipados; Docling/Central v4 sem texto fictício;
- ✅ auditoria da trilha documental com evidência por linha (`docs/AUDIT_VERIFIED.md`);
- ✅ compressor de vídeo v1, laboratório de áudio v5 e benchmark Whisper v1.

**Dependem de terceiros ou de material externo**
- gabarito humano revisado para WER/CER do laboratório de áudio v5 (as referências atuais são rascunhos);
- `HF_TOKEN` para a diarização pyannote (`BLOCKED_BY_CONFIGURATION`);
- pacote de idioma `por` do Tesseract (hoje só `eng` instalado nesta máquina);
- documentos escaneados reais e públicos para benchmark de OCR.

**Próximos passos técnicos**
- refazer o benchmark Whisper numa máquina realmente ociosa (`--esperar-ocioso`) para RTF/latência/VRAM confiáveis;
- repetir o benchmark com fala real e referência revisada por humano (`--audio` + `--referencia`);
- ligar a saída do `ocr_core` ao OCR5 (ponte Docling→OCR5, achado A-14 do `docs/AUDIT_VERIFIED.md`);
- consumo do `ocr_core` pelo [Engineering-CAD-AI](https://github.com/Yuri-Fernando/Engineering-CAD-AI) por adapter opcional (já implementado lá; falta empacotar o `ocr_core` como dependência versionada).

---

## ⚡ Quickstart

### Requisitos

- Windows 10/11 ou ambiente compatível com Python;
- Python 3.10 de 64 bits;
- espaço para modelos e artefatos;
- Tesseract/Poppler para os fluxos OCR clássicos;
- FFmpeg para mídia;
- GPU NVIDIA e CUDA apenas para aceleração, não como requisito universal.

O repositório ainda não possui um requirements.txt ou lockfile único porque as gerações preservadas usam stacks diferentes. Os notebooks incluem células de preparação, mas recomenda-se instalar somente as dependências do pipeline escolhido.

### 1. Clone

```powershell
git clone https://github.com/Yuri-Fernando/OCR.git
Set-Location OCR
```

### 2. Valide os componentes leves

```powershell
py -3.10 -m py_compile `
  scripts/central_cognitiva_v3.py `
  scripts/manifest_to_diagram.py `
  tests/test_v3_components.py

py -3.10 -m unittest discover -s tests -v
```

### 3. Converta um manifesto em diagramas editáveis

Esse caminho usa somente a biblioteca padrão do Python:

```powershell
py -3.10 scripts/manifest_to_diagram.py caminho/replication_manifest.json `
  --saida saida_diagramas `
  --nome processo_reconstruido
```

Arquivos esperados:

```text
saida_diagramas/
├── processo_reconstruido.mmd
├── processo_reconstruido_mermaid.md
├── processo_reconstruido.drawio
└── processo_reconstruido.bpmn
```

### 4. Analise ou reconstrua com docflow

```powershell
# Analisa e produz analysis.json
py -3.10 scripts/docflow.py analyze entrada.png --out saida_docflow --render

# Pipeline completo: análise, render, PPTX e DOCX
py -3.10 scripts/docflow.py process entrada.pptx --out saida_docflow

# Renderiza uma análise já existente
py -3.10 scripts/docflow.py render saida_docflow/analysis.json --out render

# Exportações individuais
py -3.10 scripts/docflow.py export-pptx saida_docflow/analysis.json --out reconstruido.pptx
py -3.10 scripts/docflow.py export-docx saida_docflow/analysis.json --out reconstruido.docx
```

### 5. Processe um documento (v4 / `ocr_core`)

```powershell
# CLI v4: auto = PDF nativo (PyMuPDF) + OCR Tesseract em páginas escaneadas; imagens via Tesseract
py -3.10 scripts/docling_pipeline_v4.py documento.pdf --saida saida_docling --max-pages 20

# layout profundo e tabelas com Docling (modelos baixados no 1º uso)
py -3.10 scripts/docling_pipeline_v4.py documento.pdf --saida saida_docling --engine docling

# Central v4 processando uma pasta uma vez
py -3.10 scripts/central_cognitiva_v4.py --watch-dir central_entrada --out-dir central_saida --run-once
```

Uso como biblioteca (outro repositório):

```powershell
py -3.10 -m pip install -e .          # instala o pacote ocr-core em modo editável
```

```python
from ocr_core import extract, ExtractionConfig, Status
from ocr_core.chunking import chunks_for_index

r = extract("desenho.pdf", ExtractionConfig(max_pages=5))
if r.status is not Status.FAILED:
    for b in r.blocks:
        print(b.page, b.bbox, b.evidence.anchor, b.text)
    chunks = chunks_for_index(r)   # levanta NotIndexableError se não houver conteúdo utilizável
```

O Docling v3 continua disponível (`scripts/docling_pipeline_v3.py ... --ocr tesseract`), com as limitações registradas na auditoria.

### 6. Transcreva áudio, vídeo ou mídia web

```powershell
# Arquivo local
py -3.10 scripts/extrator_multimodal_v3.py entrevista.mp4 `
  --modelo medium `
  --idioma pt `
  --saida saida_transcricao

# URL aceita pelo yt-dlp
py -3.10 scripts/extrator_multimodal_v3.py "https://exemplo/video" `
  --modelo medium `
  --saida saida_transcricao

# Reprocessar sem consultar o cache
py -3.10 scripts/extrator_multimodal_v3.py entrevista.mp4 --no-cache
```

Modelos disponíveis pelo CLI: tiny, small, medium e large-v3. A primeira execução pode baixar pesos; fontes web dependem de conexão e das regras da plataforma.

Para gravação local ruidosa (reunião, celular, sala com eco), use o v4:

```powershell
# diagnóstico DSP + tratamento "voz" + large-v3 + refinamento dos trechos duvidosos
py -3.10 scripts/extrator_audio_v4.py "tessdata/reuniao.mp4" --diagnostico

# testar só um trecho, sem tratamento, com o modelo turbo em lote (mais rápido)
py -3.10 scripts/extrator_audio_v4.py "tessdata/reuniao.mp4" --inicio 0 --duracao 180 `
  --tratamento nenhum --modelo large-v3-turbo --modo rapido

# contexto opcional de vocabulário (nomes próprios, siglas)
py -3.10 scripts/extrator_audio_v4.py audio.m4a --prompt "Reunião sobre varejo, ruptura e estoque."
```

Opções de tratamento: `nenhum`, `voz` (padrão), `voz_denoise`, `voz_forte`. As saídas nunca sobrescrevem execuções anteriores (sufixo `_v4`, `_v4_2`...).

Laboratório comparativo de tratamentos (v5):

```powershell
py -3.10 scripts/laboratorio_audio_v5.py --listar                     # métodos disponíveis
py -3.10 scripts/laboratorio_audio_v5.py                              # 19 métodos x 4 trechos de 60 s
py -3.10 scripts/laboratorio_audio_v5.py --metodos nenhum voz_v4 nn_deepfilternet3 --trechos limpo_min9
py -3.10 scripts/laboratorio_audio_v5.py --combinar nn_deepfilternet3   # realce neural seguido da cadeia voz
```

Ambiente usado (Python 3.10 global, Windows, RTX 3060 Ti): `torch 2.13+cu126` não tem `torchaudio` correspondente (a série terminou na 2.11), então o `torchaudio 2.11` foi instalado sem dependências — reamostragem, transforms e `forced_align` funcionam; `torchaudio.load` não (o código lê com `soundfile`). DeepFilterNet, ClearerVoice e WhisperX declaram travas antigas (`numpy<2`, `torch~=2.8`) e foram instalados com `--no-deps` e validados por teste funcional; o DeepFilterNet precisa de um *shim* de `torchaudio.backend` criado em tempo de execução pelo laboratório. MATLAB via `matlabengine 9.14`; Octave 11.3 via `winget` com `OCTAVE_EXECUTABLE` apontando para `octave.exe` (necessário para gráficos `qt` no kernel Jupyter). Notebooks com kernel MATLAB usam `MWI_USE_EXISTING_LICENSE=True`.

### 7. Use a Central Cognitiva

Coloque os arquivos em central_entrada e execute uma varredura:

```powershell
py -3.10 scripts/central_cognitiva_v4.py `
  --watch-dir central_entrada `
  --out-dir central_saida `
  --modelo medium `
  --doc-engine auto `
  --timeout 3600 `
  --run-once
```

Para manter o monitoramento ativo, retire --run-once. O pacote watchdog ativa eventos de filesystem (com debounce); sem ele, o processo usa polling por assinatura de tamanho/mtime. A opção --force reprocessa mesmo com a chave já concluída; `--max-attempts` define quantas falhas levam a `DEAD_LETTER`. A v3 (`central_cognitiva_v3.py`) segue disponível com os mesmos argumentos de antes e banco próprio.

### 8. Explore os notebooks

| Objetivo | Notebook recomendado |
|---|---|
| Documento geral e tabelas | notebooks/OCR Document/Docling_DocumentIntelligence_v3.ipynb |
| Fluxogramas e BPMN | notebooks/OCR Document/OCR5_DocumentIntelligence_Profissional_v2.ipynb |
| Comparação OCR3 | notebooks/OCR Document/OCR3_Pipeline_Profissional.ipynb |
| Comparação OCR4 | notebooks/OCR Document/OCR4_SuperOCR_Profissional.ipynb |
| Áudio, vídeo e web | notebooks/OCR Audio/Extrator_Audio_Video_Internet_v3.ipynb |
| Laboratório de tratamentos (DSP Python/MATLAB/Octave, realce neural, diarização) | notebooks/OCR Audio/Laboratorio_Audio_v5.ipynb |
| Decomposição e Wiener em MATLAB (kernel MATLAB) | notebooks/OCR Audio/Laboratorio_Audio_v5_MATLAB.ipynb |
| Decomposição e Wiener em Octave (kernel Octave) | notebooks/OCR Audio/Laboratorio_Audio_v5_Octave.ipynb |
| Áudio local ruidoso (testes de sinal, modelo, tratamento e comparação) | notebooks/OCR Audio/Extrator_Audio_Profissional_v4.ipynb |
| Áudio local (fluxo v2 com barra de progresso) | notebooks/OCR Audio/Extrator_Audio_Profissional_v3.ipynb |
| Áudio local (fluxo v2 original) | notebooks/OCR Audio/Extrator_Audio_Profissional_v2.ipynb |

---

## 📁 Estrutura do repositório

```text
OCR/
├── notebooks/
│   ├── OCR Document/
│   │   ├── Docling_DocumentIntelligence_v3.ipynb
│   │   ├── OCR5_DocumentIntelligence_Profissional_v2.ipynb
│   │   ├── OCR5_DocumentIntelligence_Profissional.ipynb
│   │   ├── OCR4_SuperOCR_Profissional.ipynb
│   │   ├── OCR3_Pipeline_Profissional.ipynb
│   │   └── DocContextEngine.ipynb
│   └── OCR Audio/
│       ├── Extrator_Audio_Video_Internet_v3.ipynb
│       ├── Laboratorio_Audio_v5.ipynb
│       ├── Laboratorio_Audio_v5_MATLAB.ipynb
│       ├── Laboratorio_Audio_v5_Octave.ipynb
│       ├── Extrator_Audio_Profissional_v4.ipynb
│       ├── Extrator_Audio_Profissional_v3.ipynb
│       ├── Extrator_Audio_Profissional_v2.ipynb
│       ├── Extrator_Audio_Profissional.ipynb
│       └── Extrator_OCR_Profissional.ipynb
├── scripts/
│   ├── central_cognitiva_v4.py
│   ├── docling_pipeline_v4.py
│   ├── central_cognitiva_v3.py
│   ├── docling_pipeline_v3.py
│   ├── extrator_multimodal_v3.py
│   ├── extrator_audio_v4.py
│   ├── laboratorio_audio_v5.py
│   ├── matlab/                 (lab_wdenoise, lab_vmd, lab_wiener_vad)
│   ├── octave/                 (lab_octave_wiener, lab_octave_wavelet)
│   ├── manifest_to_diagram.py
│   ├── docflow.py
│   ├── run_ocr3_backtest.py
│   ├── run_ocr4_superocr.py
│   ├── gerar_ocr5_notebook.py
│   └── gerar_*.py
├── src/ocr_core/              (motor documental: extract, adapters, schema, chunking, CLI)
├── schemas/
│   └── document_result.schema.json
├── docs/
│   ├── AUDIT_VERIFIED.md
│   └── adr/                    (0001 motor reutilizável, 0002 local × nuvem)
├── tests/
│   ├── test_ocr_core.py
│   ├── test_central_cognitiva_v4.py
│   ├── test_docling_pipeline_v4.py
│   ├── test_v3_components.py
│   ├── test_compressor_video_v1.py
│   ├── test_extrator_audio_v4.py
│   └── test_laboratorio_audio_v5.py
├── pyproject.toml              (pacote ocr-core)
├── historico/
│   ├── README.md
│   ├── anotacoes_originais/
│   └── snapshots/
├── ffmpeg_bin/
├── poppler_bin/
├── CHANGELOG.md
├── HISTORICO.md
├── PAINEL_MESTRE.md
├── ROADMAP.md
└── README.md
```

Diretórios de entrada, saída, caches, bancos SQLite, ambientes virtuais, anotações locais e dados pessoais são excluídos pelo .gitignore.

---

## 📚 Documentação

| Documento | Conteúdo |
|---|---|
| [CHANGELOG.md](CHANGELOG.md) | versões e mudanças notáveis |
| [HISTORICO.md](HISTORICO.md) | evolução cronológica e decisões |
| [PAINEL_MESTRE.md](PAINEL_MESTRE.md) | matriz de módulos, ambiente e registro mestre |
| [ROADMAP.md](ROADMAP.md) | backlog priorizado e itens descartados |
| [historico/README.md](historico/README.md) | política de preservação histórica |
| [docs/AUDIT_VERIFIED.md](docs/AUDIT_VERIFIED.md) | auditoria da trilha documental com evidência por linha |
| [docs/adr/](docs/adr/) | decisões: motor reutilizável e política local × nuvem |
| [schemas/document_result.schema.json](schemas/document_result.schema.json) | contrato JSON do `ocr_core` |

---

## ⚠️ Limitações e uso responsável

### Engenharia

- só o `ocr_core` tem `pyproject.toml`; as gerações antigas não têm lockfile;
- algumas células de notebook instalam pacotes dinamicamente;
- binários Windows de FFmpeg e Poppler estão versionados e aumentam o tamanho do repositório;
- a Central Cognitiva é local e single-host, sem Redis, workers distribuídos, API ou autenticação; a v4 processa um job por vez;
- a Central v3 (preservada) ainda tem os defeitos A-04 a A-08 — use a v4;
- a ponte automática Docling → diagramas depende de um `replication_manifest.json` que o pipeline documental não gera (A-14);
- os notebooks históricos podem exigir versões diferentes de bibliotecas.

### Documentos

- precisão depende de resolução, contraste, idioma, ruído e layout;
- tabelas, fórmulas e múltiplas colunas dependem dos modelos Docling disponíveis;
- conectores curvos, cruzados ou com múltiplos cotovelos desafiam a heurística Hough;
- classificação BPMN é baseada em regras e vocabulário limitado;
- a qualidade dos diagramas exportados depende da qualidade do manifesto;
- docflow ainda não garante shapes 100% nativos e editáveis em todas as reconstruções.

### Áudio e web

- modelos maiores consomem mais memória e tempo;
- CUDA exige combinação compatível de GPU, driver, PyTorch e CTranslate2;
- CPU funciona como fallback, mas pode ser consideravelmente mais lenta;
- URLs dependem da rede, do yt-dlp e das políticas da fonte;
- transcrições podem conter erros, especialmente com ruído, sobreposição de vozes ou vocabulário especializado.

### Privacidade e direitos

- use apenas documentos e mídias que você tenha autorização para processar;
- revise saídas antes de decisões críticas;
- não trate OCR ou transcrição automática como prova sem conferência humana;
- arquivos web podem estar sujeitos a direitos autorais e termos de uso.

---

## Status

🟡 **Em desenvolvimento — projeto de pesquisa e engenharia experimental.** 97 testes aprovados com Python 3.10
(execução de 22/10/2026); benchmark público de OCR ainda não realizado; o projeto não é apresentado como serviço
pronto para produção.

---

## Contexto / Observações

Projeto pessoal de pesquisa e portfólio, com processamento local e sem dependência de API paga. As gerações antigas
ficam preservadas lado a lado por decisão de projeto (ver [Versionamento por geração](#-versionamento-por-geração)).
Os números de RTF, latência e VRAM do benchmark Whisper são provisórios por causa da carga externa durante a medição;
WER e CER foram medidos em áudio sintético e não representam fala real.

---

## 🔗 Projetos Relacionados

| Projeto | Relação |
|---|---|
| [Engineering-CAD-AI](https://github.com/Yuri-Fernando/Engineering-CAD-AI) | usa o `ocr_core` (adapter opcional, feature flag) para extrair carimbo e texto de PDFs antes de montar o Engineering IR |
| [OmniMind_AI_OS](https://github.com/Yuri-Fernando/OmniMind_AI_OS) | runtime de agentes e RAG que pode consumir os chunks ancorados do `ocr_core` |
| [RealTime-ML-Inference-Lab](https://github.com/Yuri-Fernando/RealTime-ML-Inference-Lab) | serving de inferência em GPU; o runner do benchmark de quantização também espera a GPU ficar ociosa antes de medir |

---

## 🤖 Autor

**Yuri Fernando Dubbern**

Engenharia Elétrica · Ciência da Computação · Inteligência Artificial ·
Sistemas Embarcados · Projeto de Hardware · Pesquisa e Desenvolvimento

[LinkedIn](https://www.linkedin.com/in/yuridubbern) · [GitHub](https://github.com/Yuri-Fernando) · [Lattes](http://lattes.cnpq.br/7151392692642166) · [Linktree](https://linktr.ee/yuri.f.dubbern)

---

## Licença

MIT — ver [LICENSE](LICENSE).
