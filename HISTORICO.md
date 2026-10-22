# Histórico do Projeto

Changelog cronológico do projeto OCR. Formato inspirado em [Keep a Changelog](https://keepachangelog.com/),
adaptado para este repositório. Cada entrada nova é um commit atômico — use `git log` para o diff completo.

Ver também: [`ROADMAP.md`](ROADMAP.md) (o que falta / o que foi descartado e por quê).

---

### 2026-10-20 — Auditoria da trilha documental e motor `ocr_core` (v4)

- **Pergunta:** a trilha documental v3 serve de base confiável para outros sistemas consumirem (RAG, agentes, outros repositórios)?
- **Auditoria:** 13 hipóteses conferidas linha a linha em `docling_pipeline_v3.py` e `central_cognitiva_v3.py` — 10 confirmadas, 3 parciais, nenhuma descartada; 1 achado novo (A-14, ponte de diagramas sem alimentação). A-01 (texto substituto virando chunk indexável) e A-02 (falha de OCR virando texto vazio) reproduzidos executando o v3. Detalhes: `docs/AUDIT_VERIFIED.md`.
- **Decisão:** em vez de editar o v3 (Preservação Absoluta), criar o pacote `src/ocr_core` com contrato JSON versionado e os sucessores `docling_pipeline_v4.py` e `central_cognitiva_v4.py`. Política local × nuvem formalizada em ADR (`docs/adr/0002`).
- **Testes:** escritos antes da implementação; 37 novos aprovados (19 `ocr_core`, 15 Central v4, 3 CLI v4) + Docling real opt-in aprovado (309 s). Suítes existentes: v3 6/6, compressor 16/16, áudio v4 13/13; lab v5 não conclui neste ambiente (pré-existente).
- **Ficou de fora:** benchmark em documentos escaneados reais, ponte `ocr_core` → OCR5, API HTTP de jobs.

### 2026-10-08 — Laboratório de Áudio v5: DSP clássico, MATLAB, Octave e realce neural

- **Pergunta:** algum tratamento de sinal (clássico em Python/MATLAB/Octave ou rede neural) melhora a transcrição
  da reunião ruidosa além da cadeia `voz` do v4?
- **Desenho:** 19 tratamentos × 4 trechos de 60 s (pior minuto, minuto 69, típico, melhor minuto como controle), mesmo
  Whisper `large-v3`. MATLAB R2023a pela Engine; Octave 11.3 instalado via winget; bibliotecas no Python 3.10 global
  com freeze de backup e travas de versão (torch 2.13 sem torchaudio correspondente → torchaudio 2.11 sem deps).
- **Achado metodológico:** ruído branco a −50 dB (inaudível) muda a saída do Whisper — no trecho inicial de 1 para até
  150 palavras. Foram criados 3 controles (sementes) como linha de base; o ranking só considera trechos onde os controles
  concordam (desvio ≤ 0,03). O wavelet BayesShrink alterava o sinal só a 46–57 dB abaixo e se comportou como controle.
- **Resultado:** acima do piso ficaram EMD (+0,018), MossFormerGAN (+0,017) e a cadeia `voz` do v4 (+0,014, a mais
  segura). SepFormer, MetricGAN+, `wdenoise` e FRCRN pioram. Redes neurais "soam" melhor (DNSMOS 2,2–2,5) sem transcrever
  melhor. Decisão: manter `voz` como padrão; EMD e MossFormerGAN são candidatos a cadeias alternativas no refinamento
  das regiões duvidosas, pendentes de WER com gabarito humano.
- **Bugs encontrados e corrigidos no caminho:** picos de borda no `istft` do MATLAB; ganho arbitrário por bloco no
  SepFormer/MetricGAN+; MATLAB Engine antes do torch → `WinError 1114` em `c10.dll`; Octave sem suporte a caminho com
  acento; WAV truncado por processo MATLAB morto aceito pelo cache.
- **Pendente:** corrigir os rascunhos `referencias/<trecho>_RASCUNHO.txt` ouvindo os trechos para medir WER; `HF_TOKEN`
  para a diarização pyannote; APIs pagas apenas registradas.

### 2026-10-08 — Áudio v4: processamento de sinais para gravações ruidosas

- **Problema:** a transcrição v2 (`medium`, sem tratamento) de uma reunião de 73 min gravada no celular descartou o
  primeiro minuto e alucinou no início ("ofrecido", "didacte"); o notebook v2 também não mostrava progresso e
  recriava o modelo na GPU a cada execução da célula.
- **Diagnóstico de sinal:** SNR estimado ~12 dB, crest factor ~27 dB, fala só 2–3 dB acima do piso abaixo de 80 Hz,
  picos tonais de ventilação em ~74/117 Hz, sem saturação. Os primeiros ~35 s são conversa paralela longe do microfone.
- **Experimentos (trechos de 3 min, início e meio):** `large-v3` > `medium`; passa-alta + compressor melhorou a
  confiança; `afftdn` e `dynaudnorm` pioraram; prompt inicial reduziu cobertura no início; `large-v3-turbo`
  2,5× mais rápido, mas entrou em laço de repetição.
- **feat(áudio v4):** `scripts/extrator_audio_v4.py` + `notebooks/OCR Audio/Extrator_Audio_Profissional_v4.ipynb`
  (diagnóstico DSP, tratamento, confiança por palavra, refinamento em 2 passadas, modelo carregado uma vez).
- **feat(notebook v3 de áudio local):** cópia do v2 com barra de progresso `tqdm` baseada no tempo de áudio.
- **test:** `tests/test_extrator_audio_v4.py` (13 testes). O teste de espectro revelou que a energia por banda era
  calculada como média de dB; corrigido para média da potência linear.
- **Resultado:** 73 min em 9,6× tempo real; confiança média 0,84; 0,8% do tempo duvidoso. Conversa paralela do
  início continua ininteligível no próprio sinal e fica marcada com `[?]` em vez de apresentada como certa.
- **Análise v3:** benchmark do pipeline em lote e cache; encontrados cache que ignora o modelo, `words` vazio no
  modo em lote e HTML sem player (registrados em CHANGELOG › Conhecido).
- **Lição de medição:** o primeiro benchmark carregou dois `large-v3` no mesmo processo (8 GB de VRAM) e indicou,
  incorretamente, que o modo em lote era sempre mais lento. Refeito com um processo por configuração.

## [3.0.0] — 2026-09-29 — Transcrição Acelerada v3, Ingestão Web (yt-dlp), IBM Docling e Governança

- **feat(Governança & Histórico):** Criação do [`PAINEL_MESTRE.md`](PAINEL_MESTRE.md) como registro mestre contínuo de todas as ações no projeto; criação do [`CHANGELOG.md`](CHANGELOG.md) formal e instituição do diretório de preservação SSD [`historico/`](historico/README.md) com política estrita de nunca deletar nada.
- **feat(Áudio & Mídia Web v3):** Implementação de `scripts/extrator_multimodal_v3.py` e `notebooks/OCR Audio/Extrator_Audio_Video_Internet_v3.ipynb`:
  - Ingestão direta de vídeos e podcasts da web (YouTube, Vimeo, etc.) via `yt-dlp` com extração direta de áudio sem baixar vídeo completo.
  - Ingestão otimizada de vídeos locais com demuxing acelerado via FFmpeg local.
  - Inferência em lote (`BatchedInferencePipeline` no `faster-whisper`), atingindo até 25x tempo real na GPU NVIDIA GeForce RTX 3060 Ti.
  - Silero VAD para eliminação antecipada de silêncio e pausas.
  - Cache inteligente persistente em SQLite (chave SHA-256) para carregamento instantâneo de re-execuções.
  - Exportação de relatório interativo HTML com player sincronizado, além de TXT, SRT, VTT, JSON e XLSX.
- **feat(Document Intelligence v3 - Docling):** Implementação de `scripts/docling_pipeline_v3.py` e `notebooks/OCR Document/Docling_DocumentIntelligence_v3.ipynb`:
  - Integração com IBM Docling v2, modelos de layout `DocLayNet` e reconhecimento de tabelas complexas `TableFormer`.
  - Preservação da ordem semântica de leitura em documentos com múltiplas colunas.
  - Exportação em Markdown estruturado e chunking hierárquico pronto para RAG e agentes de IA.
  - Arquitetura de ponte híbrida integrando documentos tabulares e relatórios ao grafo visual do OCR5.

### 2026-08-24 — Consolidação, histórico/versionamento e melhorias OCR5 + Áudio

- **chore:** reorganização da estrutura de pastas — notebooks movidos para `notebooks/OCR Document/`
  e `notebooks/OCR Audio/`, scripts `.py` soltos movidos para `scripts/`, anotações renomeadas para
  `Anotações/`. `.gitignore` passa a excluir `Pessoas/` (dados de terceiros), `tessdata (processados)/`
  e `saida_transcricao/` (áudio pessoal e outputs de transcrição) e `.claude/` (config local).
- **docs:** criação deste `HISTORICO.md` e do `ROADMAP.md` — primeira consolidação central de todas
  as melhorias propostas nas anotações (`Anotações/*.md`, `*.txt`), com status por item.
- **feat(OCR5):** `from_node`/`to_node` nos conectores do manifesto (antes sempre `null`) — calculados
  por proximidade entre endpoint do conector Hough e centro do nó mais próximo.
- **feat(OCR5):** ground truth manual para imagens (`GROUND_TRUTH` inline + `ground_truth.json` opcional
  por pasta) — o `Comparator` passa a calcular `acuracia%`/`WER`/`CER` reais para PNG/JPG, que antes
  ficavam sempre vazios por falta de referência.
- **feat(OCR5):** filtro de falsos positivos no `NodeDetector` — descarta contornos que falham em 2 de 3
  sinais de plausibilidade (razão de aspecto, posição de borda, densidade de conteúdo).
- **perf(OCR5):** paralelismo por página no `BacktestEngine` via `ThreadPoolExecutor` (Tesseract em
  threads; EasyOCR serializado por lock — não é thread-safe).
- **perf(Áudio):** troca do motor de transcrição de `openai-whisper` para `faster-whisper`
  (CTranslate2) em `scripts/extrator_audio.py` e no notebook `Extrator_Audio_Profissional.ipynb`
  (células de transcrição sequencial e paralela) — mesma interface de saída (.txt/.srt/.vtt/.xlsx),
  ganho de ~3–10x reportado nas anotações.
- **fix:** corrigido de passagem um bug de sintaxe pré-existente em
  `scripts/extrator_audio.py` (`configurar_ffmpeg_local()` tinha barras invertidas literais antes
  de aspas — `\"ffmpeg_bin\"` em vez de `"ffmpeg_bin"` — que já quebravam o script com
  `SyntaxError` antes desta sessão).
- **refactor:** as melhorias acima foram reorganizadas para a convenção de versionamento por arquivo
  do projeto — nunca sobrescrever um `.ipynb`/`.py` com conteúdo funcional. `OCR5_DocumentIntelligence_
  Profissional.ipynb` e `Extrator_Audio_Profissional.ipynb` voltaram ao estado anterior às melhorias;
  o trabalho novo vive em `OCR5_DocumentIntelligence_Profissional_v2.ipynb`,
  `Extrator_Audio_Profissional_v2.ipynb`, `scripts/extrator_audio_v2.py` e no `scripts/gerar_ocr5_
  notebook.py` (que agora gera só a v2). O fix de sintaxe do FFmpeg foi replicado em ambas as versões
  do `extrator_audio.py`/`_v2.py` por ser correção de bug, não mudança de comportamento.
- Push para `https://github.com/Dubbern/OCR` após esta reorganização.

---

## Antes do controle de histórico

As datas exatas desta fase não foram registradas em commits — a ordem abaixo é relativa, reconstruída
a partir do conteúdo das anotações e dos notebooks. Detalhes completos de cada decisão estão nos
arquivos originais em `Anotações/`.

- **Extrator OCR (raiz original):** primeiro protótipo — Tesseract + OpenCV + pdf2image para PDFs
  escaneados simples (formulários, questionários), com saída `.txt` e `.tex`.
  (`Anotações/README.md`, commit inicial `d54296d`).
- **docflow.py:** pipeline local (sem LLM) para analisar imagem/PPTX/DOCX, extrair estrutura visual em
  JSON e reconstruir com matplotlib, exportando de volta para PPTX/DOCX. Origem em
  `Anotações/contexto codex.txt` — desenvolvido fora deste repositório e depois trazido para `scripts/`.
- **OCR3 — Pipeline Profissional:** primeira versão do pipeline orquestrado (ingestão → pré-processamento
  → OCR → docflow → export), base para as versões seguintes.
- **OCR4 — SuperOCR:** adiciona DPI 450 no renderer PPTX, RegionOCR (crop por nó + upscale + PSM
  dedicado), EasyOCR, manifesto de reconstrução v2.0. Documentado em `Anotações/readmeocr4.md`, que já
  trazia a lista de limitações e melhorias planejadas que originou boa parte do roadmap atual.
- **OCR5 — Document Intelligence:** adiciona `NodeDetector` (CV puro via OpenCV, fallback ao docflow),
  `ConnectorDetector` (Hough), `SemanticTyper` (classificação BPMN por regex) e manifesto v3.0
  (coordenadas normalizadas, `semantic_type`, `ocr_confidence` por nó). Documentado em
  `Anotações/README_OCR5.md`, com auto-avaliação crítica priorizada (ALTA/MÉDIA/BAIXA) que define o
  escopo da rodada de melhorias de 2026-08-24.
- **Extrator de Áudio:** notebook de transcrição via `openai-whisper`, com extração de áudio de vídeo
  (ffmpeg), seleção interativa de arquivos, exportação multi-formato e execução paralela via
  `ProcessPoolExecutor`. Sugestões de troca para `faster-whisper`/`WhisperX` discutidas em
  `Anotações/upgrade.md` e `Anotações/Boa pergunta de arquitetura. Deixa.txt`.
- **DocContextEngine:** notebook complementar de engenharia de contexto sobre documentos processados.

## 2026-10-22 — Benchmark Whisper v1

- `scripts/benchmark_whisper_v1.py` + `tests/test_benchmark_whisper_v1.py` + `benchmarks/whisper_v1/`.
- Matriz: small/medium/large-v3 em GPU (float16; int8_float16 no large-v3) e CPU (int8), áudio sintético de 94 s.
- Primeira execução, feita com suítes pytest rodando ao mesmo tempo, mostrou RTF instável; a execução passou a medir a carga externa antes de cada configuração. A segunda execução também ocorreu com a máquina ocupada por outros trabalhos (11/11 linhas ⚠). Mantidos como válidos só WER/CER; RTF, latência e VRAM ficam provisórios. A primeira foi arquivada, não apagada.
