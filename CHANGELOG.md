# Changelog

Todas as alterações notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
e este projeto adere ao versionamento semântico e por gerações de arquivos (`_v2`, `_v3`...).

---

## [Não lançado]

_Sem alterações pendentes._

---

## [3.1.0] - 2026-10-22

Reúne a trilha documental v4 (`ocr_core`), o áudio v4/v5, o compressor de vídeo e o benchmark Whisper. Nenhum arquivo v2/v3 foi alterado.

### Adicionado — benchmark Whisper v1 (2026-10-22)
- **`scripts/benchmark_whisper_v1.py`**: faster-whisper small/medium/large-v3 × GPU/CPU; mede WER, CER, RTF, latência, tempo de carga, pico de VRAM (NVML, delta sobre a linha de base) e RAM. Áudio sintético (voz SAPI local) com roteiro versionado em `benchmarks/whisper_v1/texto_verdade.txt`, condições limpo e ruído 10 dB; `--audio`/`--referencia` para fala real revisada. Mede a **carga externa** (CPU/GPU/VRAM) antes de cada configuração e marca ⚠ as linhas comprometidas; `--esperar-ocioso MIN`.
- `tests/test_benchmark_whisper_v1.py` (25 testes, sem GPU nem download).
- Resultados em `benchmarks/whisper_v1/`. **RTF/latência/VRAM provisórios** (11/11 linhas com carga externa alta); WER/CER válidos. Execução anterior sob concorrência arquivada em `historico_execucao_concorrente_2026-10-21/`.

### Adicionado — trilha documental v4 (2026-10-20)
- **Pacote `ocr_core` 0.1.0** (`src/ocr_core/`, `pyproject.toml`): `extract(path, ExtractionConfig) -> DocumentResult`, instalável com `pip install -e .`. Adapters sobre PyMuPDF (texto nativo com bbox em pt), Tesseract (linhas com bbox e confiança do motor; OCR de páginas escaneadas) e Docling (layout + tabelas). Roteamento por magic bytes. Contrato `ocr-core/document-result/1.0.0` exportado em `schemas/document_result.schema.json` (validado em teste). CLI `python -m ocr_core extract|schema`.
- **`scripts/docling_pipeline_v4.py`**: sucessor do v3 sobre o `ocr_core`; `--engine auto|pymupdf|tesseract|docling`, `--max-pages`; exit 0/3/2 = COMPLETED/PARTIAL/FAILED.
- **`scripts/central_cognitiva_v4.py`**: sucessor da v3 com banco próprio (`central_cognitiva_v4.sqlite`).
- **`docs/AUDIT_VERIFIED.md`** (achados A-01..A-14 com arquivo:linha), **`docs/adr/0001-motor-documental-reutilizavel.md`**, **`docs/adr/0002-local-versus-cloud.md`**.
- Testes: `tests/test_ocr_core.py` (19), `tests/test_central_cognitiva_v4.py` (15), `tests/test_docling_pipeline_v4.py` (3 + 1 Docling real opt-in).

### Corrigido (nos sucessores v4; os arquivos v3 seguem preservados sem edição)
- A-01: fallback que gravava `"Extracao do documento …"` / `"Processamento de …"` como conteúdo → `UNSUPPORTED_FORMAT` / `MISSING_DEPENDENCY`, status FAILED, sem Markdown nem chunks.
- A-02: `except Exception` que virava texto vazio no OCR de imagens → erros tipados por página (`MISSING_DEPENDENCY`, `OCR_ENGINE_ERROR`, `NO_TEXT_FOUND`).
- A-03: chunks agora carregam `document_id`, `file_sha256`, páginas e âncoras; não cruzam páginas; documento FAILED não é indexável.
- A-04: a Central decide o status pelo `document_result.json`, não pelo exit code; documento parcial → `NEEDS_REVIEW`.
- A-05: idempotência por sha256 + versão do pipeline + hash da configuração.
- A-06: pasta de saída `<job>_<sha12>_<nome-seguro>` com escrita em pasta temporária + rename.
- A-07: debounce de eventos do watchdog e índice único que impede dois jobs da mesma chave em andamento.
- A-08: subprocesso com timeout e log em arquivo (só a cauda fica em memória).
- A-09: `max_pages` aplicado (PyMuPDF e `page_range` do Docling).
- A-10: falha de tabela registrada como `TABLE_EXTRACTION_FAILED` (documento PARTIAL).
- A-11: versões medidas do parser e do motor OCR registradas na proveniência.
- Novo: tentativas limitadas → `DEAD_LETTER`; jobs órfãos de crash → `LEASE_EXPIRED`.

### Conhecido
- `tests/test_laboratorio_audio_v5.py` não conclui neste ambiente (trava após 10 testes); pré-existente, não investigado nesta rodada.
- A ponte Docling → diagramas (`replication_manifest.json`) não é alimentada por nenhum pipeline documental (A-14).

### Adicionado
- **Compressor de Vídeo v1** (`scripts/compressor_video_v1.py`): modos tamanho alvo em MB (two-pass com recalibração), percentual do original, presets pequeno/médio/grande, CRF, bitrate fixo e comparação de todos; codecs H.264/H.265/AV1 em CPU e NVENC detectados na máquina; teto no bitrate do original; SSIM contra o original; saídas versionadas e relatório JSONL. Notebook `notebooks/OCR Video/Compressor_Video_v1.ipynb` com input do vídeo e seleção por widgets. Testes em `tests/test_compressor_video_v1.py` (16).
- **Central Cognitiva v3** (`scripts/central_cognitiva_v3.py`) para monitoramento de pasta, roteamento por tipo, fila auditável em SQLite e deduplicação por SHA-256.
- **Exportador de diagramas v3** (`scripts/manifest_to_diagram.py`) para Mermaid, Markdown, draw.io e BPMN 2.0 a partir do manifesto estrutural.
- **Suíte de testes v3** (`tests/test_v3_components.py`) cobrindo exportadores, persistência SQLite e classificação de entradas.
- **Extrator de Áudio v4 para gravações ruidosas** (`scripts/extrator_audio_v4.py`), criado após a transcrição v2 de uma reunião gravada no celular sair incoerente (primeiro minuto descartado, alucinações no início):
  - Diagnóstico de processamento digital de sinais: RMS por segundo em dBFS e percentis, SNR estimado (p90−p10), crest factor, saturação, PSD de Welch do piso de ruído × fala por banda (energia em potência linear) e picos tonais estacionários, com recomendação de tratamento derivada das medidas.
  - Cadeias de tratamento FFmpeg comparáveis (`nenhum`, `voz`, `voz_denoise`, `voz_forte`); padrão `voz` = passa-alta 100 Hz → compressor 4:1 → limitador.
  - Decodificação anti-alucinação (`condition_on_previous_text=False`, fallback de temperatura, limiar de compressão, `hallucination_silence_threshold`, VAD calibrado) com timestamps por palavra.
  - Confiança por palavra + detecção de laços repetitivos, texto em caixa-alta e frases-fantasma; trechos duvidosos marcados com `[?]`.
  - Refinamento em 2ª passada só nas regiões duvidosas a partir de cadeias alternativas, mantendo a versão de maior confiança (exige cobrir ≥50% da fala original).
  - Modelo carregado uma única vez por processo/kernel (preservado em `importlib.reload`), usando só o cache local do Hugging Face após o primeiro download.
  - Saídas sem sobrescrever execuções anteriores: TXT com tempo, TXT corrido, SRT, VTT, JSON com palavras e XLSX com confiança.
- **Notebook `Extrator_Audio_Profissional_v4.ipynb`**: seleção de áudio, diagnóstico DSP com gráficos, comparação de tratamentos (medidas, espectro e players), escolha de modelo, teste comparativo de variantes, transcrição completa com refinamento e comparação com a saída v2.
- **Notebook `Extrator_Audio_Profissional_v3.ipynb`**: fluxo v2 com barra de progresso por segundo de áudio transcrito.
- **Testes v4** (`tests/test_extrator_audio_v4.py`, 13 testes sem GPU): DSP com sinal sintético, heurísticas de confiança e exportação.

### Medido (uma gravação de reunião, 73 min, RTX 3060 Ti, Python 3.10)
- v2 (`medium`, sem tratamento): transcrição começava em 1:07 e alucinava no início.
- v4 (`large-v3`, `voz`, refinamento): 73 min em ~7,7 min (9,6× tempo real) na 1ª passada; confiança média por palavra 0,84; 0,8% do tempo marcado como duvidoso após o refinamento (2,0% antes).
- Trechos de 5 min, cada configuração em processo isolado: `large-v3` sequencial (`preciso`) 8–9×; `large-v3` em lote 7–19× (38× num trecho de 3 min no notebook — varia com o conteúdo); `large-v3-turbo` em lote 53–68×. Confiança média por palavra semelhante entre modos (0,80–0,87); o modo em lote gera segmentos de até 30 s (timestamps do TXT mais grossos).
- Na mesma gravação, `afftdn` e `dynaudnorm` pioraram a confiança; o resultado não deve ser generalizado para outros tipos de áudio sem novo teste.

### Adicionado — Laboratório de Áudio v5 (tratamento de sinal × transcrição)
- `scripts/laboratorio_audio_v5.py`: 19 tratamentos + 3 controles aplicados aos mesmos 4 trechos de 60 s e avaliados pelo mesmo Whisper `large-v3`:
  - DSP clássico em Python: Wiener STFT *decision-directed*, wavelet BayesShrink (PyWavelets), EMD (PyEMD) e VMD (vmdpy) por quadros com reconstrução só da faixa 80–4000 Hz, spectral gating (noisereduce).
  - MATLAB R2023a via Engine (`scripts/matlab/`): `wdenoise` Bayes, `vmd` por quadros, Wiener STFT com `detectSpeech`.
  - GNU Octave 11.3 (`scripts/octave/`): Wiener com STFT implementada à mão, wavelet LTFAT.
  - Realce neural: DeepFilterNet3, Demucs (faixa de voz), MetricGAN+, SepFormer, MossFormer2_SE_48K, FRCRN_SE_16K, MossFormerGAN_SE_16K.
  - **Controles de instabilidade**: original + ruído branco a −50 dB (3 sementes) — definem o piso de ruído da comparação.
  - Métricas: confiança por palavra, % suspeito, retenção de palavras, DNSMOS (SIG/BAK/OVRL), divergência textual limitada (0–1) e WER/CER quando houver gabarito humano (`referencias/<trecho>.txt`; rascunhos gerados automaticamente).
  - Pós-processamento: diarização ECAPA + clustering aglomerativo; pyannote community-1 (`BLOCKED_BY_CONFIGURATION` sem `HF_TOKEN`); alinhamento forçado WhisperX (wav2vec2 PT); separação MossFormer2_SS_16K.
  - APIs pagas registradas em `CAMINHOS_API` sem execução (AssemblyAI, Deepgram, Google Chirp, Azure, OpenAI, pyannoteAI, correção por LLM).
- Notebooks `Laboratorio_Audio_v5.ipynb` (Python), `Laboratorio_Audio_v5_MATLAB.ipynb` (kernel MATLAB) e `Laboratorio_Audio_v5_Octave.ipynb` (kernel Octave) com decomposição/reconstrução visual (EMD, VMD, wavelet), espectrogramas e players.
- `tests/test_laboratorio_audio_v5.py` (11 testes, sinal sintético com SNR real mensurável; Wiener Python e Octave melhoram > 3 dB).

### Medido — Laboratório v5 (uma gravação de reunião, 4 trechos de 60 s, RTX 3060 Ti)
- **O Whisper é instável a perturbações imperceptíveis**: ruído a −50 dB muda a confiança do trecho inicial de 0,54 (1 palavra) para 0,70–0,81 (50–150 palavras). Nos trechos estáveis o desvio dos controles é 0,003–0,008. O ranking usa a média dos controles como base e só os trechos estáveis.
- Acima do piso de ruído (ganho médio de confiança vs. controles, 3 trechos estáveis): EMD em Python +0,018, MossFormerGAN +0,017, cadeia `voz` do v4 +0,014 (a mais segura: pior trecho −0,004). Os ganhos vêm quase todos do trecho mais difícil (minuto 69: 0,764 → 0,807–0,829); no trecho limpo nenhum método supera os controles.
- Dentro do ruído: MossFormer2, DeepFilterNet3, wavelet Python. Abaixo: Wiener (Python, MATLAB, Octave), VMD (MATLAB e Python), wavelet LTFAT, Demucs, noisereduce.
- **Destrutivos**: SepFormer (−0,24; apaga quase toda a fala), MetricGAN+ (−0,22; retém 64% das palavras), `wdenoise` do MATLAB (−0,16), FRCRN (−0,09).
- **Soar melhor ≠ transcrever melhor**: as redes neurais têm o maior DNSMOS (2,2–2,5 contra 1,5 do original), mas só o MossFormerGAN melhora a transcrição; a cadeia `voz` tem o menor DNSMOS (1,24) e está entre as melhores.
- Sem gabarito humano, confiança do modelo não é acerto: a conclusão definitiva depende de WER nos rascunhos de referência corrigidos.

### Corrigido durante o laboratório
- Wiener do MATLAB: `istft` gerava picos nas bordas e a normalização final dividia o sinal inteiro por eles (RMS 0,0044 → 0,0245 após preencher bordas com zeros, igual ao Python).
- SepFormer/MetricGAN+: saída com ganho arbitrário por bloco (perda invariante à escala) — passou a casar o RMS de cada bloco.
- MATLAB Engine iniciada antes do torch quebrava o `c10.dll` (`WinError 1114`) — torch/ctranslate2 passam a ser importados antes.
- Octave/libsndfile não abre caminhos com acento no Windows — entrada/saída via pasta temporária ASCII.
- Cache de tratamentos passou a validar duração (processo MATLAB morto deixou WAV truncado).

### Ambiente (Python 3.10 global)
- Instalados: `torchaudio 2.11` (sem deps, com torch 2.13), `torchcodec`, `speechbrain`, `demucs`, `deepfilternet`/`deepfilterlib` e `clearvoice` (sem deps), `pyannote.audio 4.0.7`, `whisperx 3.8.6` (sem deps), `EMD-signal`, `vmdpy`, `noisereduce`, `jiwer`, `pystoi`, `torchmetrics`, `matlabengine 9.14`, `jupyter-matlab-proxy`, `octave_kernel`; GNU Octave 11.3 via winget. Backup do `pip freeze` anterior em `C:\tmp\pip_freeze_antes_lab_2026-10-08.txt`; versões de torch/faster-whisper/ctranslate2/numpy/scipy travadas por constraints. Conflitos novos no `pip check` são só de metadado dos pacotes instalados sem deps.

### Conhecido (v3, não corrigido nesta entrada)
- `extrator_multimodal_v3.py`: a chave do cache de arquivo local não inclui o modelo — pedir `large-v3-turbo` depois de `large-v3` devolve o resultado em cache do `large-v3`.
- `extrator_multimodal_v3.py`: no modo em lote a lista `words` sai sempre vazia (o pipeline não pede `word_timestamps`).
- Relatório HTML do v3: não contém player de áudio (a função `seekTo` chamada pelos cartões não existe) e o texto transcrito não é escapado para HTML.

### Alterado
- README ampliado no padrão dos projetos de portfólio, com contexto, objetivos, arquitetura, funcionamento por pipeline, evolução por geração, tecnologias, contratos de saída, quickstart, validação, aplicações, limites e roadmap.
- URL canônica do projeto alterada para `Yuri-Fernando/OCR`.

---

## [3.0.0] - 2026-09-29

### Adicionado
- **Motor Multimodal de Transcrição e Mídias Web (v3)**:
  - Ingestão direta de vídeos e podcasts da web (YouTube, Vimeo, redes sociais) via `yt-dlp` integrado, com extração de áudio diretamente da stream (sem necessidade de baixar vídeos de gigabytes).
  - Inferência em lote (`BatchedInferencePipeline`) no `faster-whisper`, acelerando a transcrição na GPU NVIDIA RTX 3060 Ti para até 25x tempo real.
  - Pré-filtragem de silêncio com Silero VAD.
  - Sistema de Cache inteligente baseado em SHA-256 e SQLite, prevenindo reprocessamento desnecessário.
  - Exportação adicional de relatórios interativos em HTML com player de áudio sincronizado à transcrição.
  - Novo notebook: [`Extrator_Audio_Video_Internet_v3.ipynb`](notebooks/OCR%20Audio/Extrator_Audio_Video_Internet_v3.ipynb).
  - Novo script CLI: [`scripts/extrator_multimodal_v3.py`](scripts/extrator_multimodal_v3.py).
- **Trilha de Document Intelligence com IBM Docling (v3)**:
  - Integração do motor IBM Docling v2 com modelos `DocLayNet` para detecção de layout complexo (seções, cabeçalhos, rodapés, fórmulas, códigos).
  - Extração de tabelas de alta fidelidade com `TableFormer` (preservação de cabeçalhos multinível e spans de células).
  - Chunking semântico nativo para agentes de IA e pipelines de RAG (Retrieval-Augmented Generation).
  - Ponte de integração híbrida entre o Docling e os grafos visuais do OCR5.
  - Novo notebook: [`Docling_DocumentIntelligence_v3.ipynb`](notebooks/OCR%20Document/Docling_DocumentIntelligence_v3.ipynb).
  - Novo script CLI: [`scripts/docling_pipeline_v3.py`](scripts/docling_pipeline_v3.py).
- **Sistema de Governança, Histórico e Arquivo Mestre**:
  - Criação do [`PAINEL_MESTRE.md`](PAINEL_MESTRE.md), centralizando métricas, arquitetura e registro vivo de alterações.
  - Criação do diretório de preservação histórica [`historico/`](historico/README.md) com política estrita de não-exclusão (SSD Archive).
  - Atualização do [`ROADMAP.md`](ROADMAP.md) e [`HISTORICO.md`](HISTORICO.md).

---

## [2.1.0] - 2026-08-24

### Adicionado
- Implementação de `from_node` e `to_node` nos conectores do manifesto OCR5.
- Suporte a Ground Truth manual para imagens (`ground_truth.json` + WER/CER real).
- Filtro de plausibilidade para redução de falsos positivos no `NodeDetector`.
- Paralelismo por página via `ThreadPoolExecutor` no `BacktestEngine`.
- Atualização do motor de áudio para `faster-whisper` em `Extrator_Audio_Profissional_v2.ipynb` e `scripts/extrator_audio_v2.py`.

---

## [2.0.0] - 2026-08-01

### Adicionado
- Pipeline OCR5 com `NodeDetector` CV independente do docflow.
- Detecção de linhas via Transformada de Hough (`ConnectorDetector`).
- Classificação semântica preliminar BPMN via regex (`SemanticTyper`).
- Manifesto v3.0 com coordenadas normalizadas.

---

## [1.0.0] - Versão Inicial

### Adicionado
- Extrator inicial OCR com Tesseract e Poppler.
- Notebook original `Extrator_Audio_Profissional.ipynb` com `openai-whisper`.
- Pipeline estrutural `docflow.py`.
