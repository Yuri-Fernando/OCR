# 🎛️ PAINEL MESTRE — Arquivo de Controle e Registro Geral do Repositório

> **Documento Central de Governança, Versionamento, Arquitetura e Registro Contínuo de Modificações.**  
> Este arquivo centraliza todas as ações realizadas no repositório, histórico de decisões, benchmarks, estrutura de arquivos e diretrizes de evolução técnica.

---

## 📌 1. Princípios Fundamentais do Projeto

1. **Preservação Absoluta (SSD Archive / Nunca Deletar)**:
   - Nenhum arquivo funcional com código histórico é excluído ou sobrescrito in-place.
   - Todo arquivo aperfeiçoado dá origem a uma nova versão nomeada com sufixo (`_v2`, `_v3`, `_v4`).
   - Versões obsoletas ou dados intermediários são preservados em seus locais de origem e espelhados em [`historico/`](historico/README.md).
2. **Processamento 100% Local & Seguro**:
   - Nenhuma informação, áudio ou documento do usuário sai da máquina para APIs externas em nuvem pagas.
   - Máximo aproveitamento do hardware local (GPU NVIDIA GeForce RTX 3060 Ti com núcleos Tensor e CUDA).
3. **Document AI & Speech-to-Text de Nível Profissional**:
   - Documentos: Saída não é apenas texto solto, mas representação semântica estruturada (Markdown, JSON, diagramas, tabelas).
   - Áudio e Vídeo: Transcrição acelerada com alinhamento temporal, identificação de fala, exportação em múltiplos formatos e suporte a mídias locais e da web (YouTube/URLs).

---

## ⚙️ 2. Perfil de Hardware e Ambiente de Execução

| Componente | Especificação Detectada | Otimização Aplicada |
|---|---|---|
| **Sistema Operacional** | Windows 11 / Windows Server | Caminhos com barras seguras, binários locais em `*_bin/` |
| **GPU Primária** | **NVIDIA GeForce RTX 3060 Ti (8 GB VRAM)** | CUDA 12.1/12.6, inferência `float16`, batch size até 16-24 |
| **Ambiente Python** | Python 3.10 (64-bit) | CTranslate2, PyTorch com aceleração GPU, HuggingFace |
| **Aceleração Multimídia** | FFmpeg 6.x / 7.x local (`ffmpeg_bin`) | Extração direta de stream de áudio (`-vn -acodec pcm_s16le`) |
| **Motores de Transcrição** | `faster-whisper` + `yt-dlp` + Silero VAD | Batch parallel chunks, VAD silence-skipping, streaming web |
| **Motores Documentais** | IBM Docling v2 + DocLayNet + TableFormer + OCR5 | Deep learning layout analysis + detecção de grafos/BPMN |

---

## 📊 3. Matriz Geral de Módulos e Versionamento

### A. Trilha de Áudio, Vídeo e Mídia da Internet (`notebooks/OCR Audio/` e `scripts/`)

| Versão | Arquivos | Motor Principal | Capacidades Chave | Tempo Médio (1h de áudio) | Status |
|---|---|---|---|---|---|
| **v1** | `Extrator_Audio_Profissional.ipynb`<br>`scripts/extrator_audio.py` | `openai-whisper` (PyTorch) | Transcrição sequencial simples, extração FFmpeg básica | ~18 a 25 min | Preservado |
| **v2** | `Extrator_Audio_Profissional_v2.ipynb`<br>`scripts/extrator_audio_v2.py` | `faster-whisper` (CTranslate2) | Modelo quantizado (`float16`/`int8`), VAD filter nativo, multi-processos | ~3 a 5 min | Ativo |
| **v3** | `Extrator_Audio_Video_Internet_v3.ipynb`<br>`scripts/extrator_multimodal_v3.py` | `faster-whisper` Batched + `yt-dlp` + Silero VAD | **Ingestão direta de URLs Web (YouTube, etc.) sem download de vídeo**, inferência em lote (`BatchedInferencePipeline`), cache SHA-256, relatório HTML | **~1 a 2 min** | Recomendado para mídia web (ver pendências) |
| **v5 Lab** | `Laboratorio_Audio_v5*.ipynb` (Python, MATLAB, Octave)<br>`scripts/laboratorio_audio_v5.py`, `scripts/matlab/`, `scripts/octave/` | DSP Python + MATLAB Engine + Octave + realce neural | Comparação de 19 tratamentos com controles de instabilidade, DNSMOS, diarização, WhisperX, gabarito/WER | — (experimental) | Laboratório — orienta escolhas do v4 |
| **v4** | `Extrator_Audio_Profissional_v4.ipynb`<br>`scripts/extrator_audio_v4.py` | `faster-whisper` large-v3 + DSP FFmpeg | Diagnóstico de sinal, tratamento de voz, anti-alucinação, confiança por palavra, refinamento em 2 passadas, modelo carregado uma vez | ~6 a 8 min (large-v3, medido 9,6×) | **Novo — recomendado para áudio local ruidoso** |

### B. Trilha de Documentos e Inteligência Visual (`notebooks/OCR Document/` e `scripts/`)

| Versão | Arquivos | Motor Principal | Capacidades Chave | Saída Principal | Status |
|---|---|---|---|---|---|
| **OCR3** | `OCR3_Pipeline_Profissional.ipynb`<br>`scripts/run_ocr3_backtest.py` | Tesseract + `docflow.py` | Binarização Otsu/Sauvola, detecção estrutural docflow | TXT, DOCX, PPTX | Preservado |
| **OCR4** | `OCR4_SuperOCR_Profissional.ipynb`<br>`scripts/run_ocr4_superocr.py` | RegionOCR + EasyOCR | Renderização PPTX DPI 450, crop por nó com upscale LANCZOS, manifesto v2.0 | Manifest v2.0, DOCX | Preservado |
| **OCR5** | `OCR5_DocumentIntelligence_Profissional.ipynb` | NodeDetector CV + ConnectorDetector Hough | Detecção de nós independente de docflow, conectores Hough, SemanticTyper BPMN | Manifest v3.0 | Preservado |
| **OCR5 v2** | `OCR5_DocumentIntelligence_Profissional_v2.ipynb`<br>`scripts/gerar_ocr5_notebook.py` | NodeDetector v2 + ThreadPool | `from_node`/`to_node` calculados, ground truth manual, filtro de falsos positivos | Manifest v3.2, WER/CER | Ativo |
| **v3 Docling** | `Docling_DocumentIntelligence_v3.ipynb`<br>`scripts/docling_pipeline_v3.py` | **IBM Docling v2 + DocLayNet + TableFormer** | **Compreensão profunda de layout (artigos, relatórios, PDFs complexos), extração precisa de tabelas multinível**, chunking semântico para RAG/LLM, ponte para grafos visuais | Markdown estruturado, HTML, JSON, Chunks RAG | Preservado (defeitos A-01..A-11 em `docs/AUDIT_VERIFIED.md`) |
| **v4 `ocr_core`** | `src/ocr_core/`<br>`scripts/docling_pipeline_v4.py`<br>`scripts/central_cognitiva_v4.py` | PyMuPDF + Tesseract + Docling (adapters) | Contrato `ocr-core/document-result/1.0.0`, erros tipados (nada inventado), chunks ancorados, idempotência por pipeline/config, Central com debounce/timeout/DLQ | `document_result.json`, Markdown, chunks ancorados | **Novo (Recomendado)** |

---

## 🏛️ 4. Arquitetura Detalhada dos Novos Motores (v3)

### 4.1. Pipeline de Transcrição, Vídeo & Mídias da Internet (v3)

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        FONTES DE ENTRADA MULTIMODAL                   │
│   • URL de Internet (YouTube, Vimeo, Podcast, Webinar)                 │
│   • Arquivos de Vídeo Locais (MP4, MKV, AVI, MOV, WEBM)                │
│   • Arquivos de Áudio Locais (M4A, MP3, WAV, AAC, FLAC, OGG)           │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│  Módulo de Ingestão & Extração Acelerada                                │
│   • Web: yt-dlp extrai apenas a stream de áudio (sem baixar vídeo 4k)   │
│   • Local: FFmpeg com bypass de vídeo e decodificação direta para WAV   │
│   • Cache Inteligente: Hash SHA-256 em SQLite evita retrabalho         │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│  Motor de Transcrição Batched (CTranslate2 + CUDA 12.x)                │
│   • Silero VAD: Elimina trechos de silêncio antes do processamento     │
│   • BatchedInferencePipeline: Processa 16 chunks simultâneos na GPU    │
│   • Beam Search com Fallback de Temperatura Dinâmico                   │
│   • Timestamps com precisão a nível de palavra (Word-Level Timestamps) │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│  Matriz de Exportação e Inteligência de Saída                          │
│   ├── .txt  (Transcrição contínua limpa)                               │
│   ├── .srt  (Legendas sincronizadas padrão de vídeo)                   │
│   ├── .vtt  (Legendas web compatíveis com players HTML5)               │
│   ├── .xlsx (Planilha analítica com métricas de tempo e fala)          │
│   ├── .json (Estrutura completa com metadados, capítulos e palavras)   │
│   └── .html (Player interativo com transcrição sincronizada clicável)  │
└────────────────────────────────────────────────────────────────────────┘
```

### 4.2. Pipeline de Document Intelligence com IBM Docling (v3)

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        DOCUMENTOS DE ENTRADA                           │
│   • PDF Digital (Nativo e Digitalizado / Escaneado)                    │
│   • Apresentações PPTX e Documentos DOCX                              │
│   • Imagens Escaneadas (PNG, JPG, TIFF)                                │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│  IBM Docling v2 Core Architecture                                      │
│   • DocLayNet DL Model: Detecção de seções, cabeçalhos, parágrafos     │
│   • TableFormer DL Model: Reconstrução exata de tabelas complexas     │
│   • OCR Híbrido: Tesseract / EasyOCR integrado com detecção de idioma  │
│   • Reading Order Recovery: Restauração da ordem de leitura em colunas │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│  Ponte de Grafos & Diagramas (Integração OCR5 + Docling)               │
│   • Páginas com diagramas/fluxogramas acionam o NodeDetector CV        │
│   • Conexões e arestas mapeadas com coordenadas normalizadas           │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────┐
│  Exportações Estruturadas para Consumo por IA                          │
│   ├── Markdown Limpo (com tabelas GitHub-flavored perfeitamente fiéis) │
│   ├── DoclingDocument JSON (árvore hierárquica completa do documento)  │
│   ├── Chunks Semânticos (otimizados para Embeddings e RAG / Agentes)   │
│   └── Tabelas em Excel (.xlsx) / CSV prontas para análise de dados     │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 📝 5. REGISTRO MESTRE DE ATIVIDADES (Master Execution Log)

> *Todas as intervenções, implementações e modificações realizadas pelo agente AI são documentadas abaixo em ordem cronológica.*

### [2026-09-29] — Análise Geral, Governança, Transcrição v3 & Pipeline Docling v3
- **Auditoria Completa do Repositório**:
  - Inspeção de todas as anotações (`Anotações/*.md`, `Anotações/*.txt`), notebooks e scripts.
  - Verificação de hardware: Confirmada GPU NVIDIA GeForce RTX 3060 Ti com suporte a CUDA e PyTorch.
  - Identificado gargalo crítico na execução do usuário: transcrição de áudio pelo `openai-whisper` levava mais de 18 minutos por arquivo no notebook original.
- **Sistema de Governança e Preservação**:
  - Estabelecida a política de **Não-Exclusão** e arquivamento em [`historico/`](historico/README.md).
  - Criação do [`PAINEL_MESTRE.md`](PAINEL_MESTRE.md) como ponto único de verdade do projeto.
  - Criação do [`CHANGELOG.md`](CHANGELOG.md) formal no formato Keep a Changelog.
  - Atualização dos arquivos [`HISTORICO.md`](HISTORICO.md) e [`ROADMAP.md`](ROADMAP.md).
- **Implementação da Nova Geração de Transcrição e Mídia Web (v3)**:
  - Criação de `scripts/extrator_multimodal_v3.py`: Motor avançado com suporte a URLs web (YouTube/Vimeo) via `yt-dlp` com extração direta de áudio sem baixar vídeo, inferência em lote (`BatchedInferencePipeline` faster-whisper), aceleração FFmpeg, VAD com Silero e cache de arquivos processados.
  - Criação de `notebooks/OCR Audio/Extrator_Audio_Video_Internet_v3.ipynb`: Notebook profissional com interface intuitiva para download/transcrição de vídeos da internet e arquivos locais com velocidade até 25x tempo real.
- **Implementação da Nova Geração de Document Intelligence com IBM Docling (v3)**:
  - Criação de `scripts/docling_pipeline_v3.py`: Pipeline estruturado para processamento inteligente de PDFs, relatórios e documentos escaneados com layout analysis profundo e extração de tabelas com `TableFormer`.
  - Criação de `notebooks/OCR Document/Docling_DocumentIntelligence_v3.ipynb`: Notebook completo para análise documental de ponta, geração de Markdown estruturado e chunks semânticos para RAG.

### [2026-10-08] — Áudio v4: DSP + transcrição robusta para gravações ruidosas
- **Gatilho:** transcrição v2 de reunião de 73 min (celular) incoerente no início; notebook sem progresso e recarregando o modelo na GPU a cada execução.
- **Diagnóstico DSP medido:** SNR ~12 dB, crest factor ~27 dB, ruído < 80 Hz (fala +2 dB sobre o piso), tons de ventilação ~74/117 Hz, sem saturação.
- **Implementado:** `scripts/extrator_audio_v4.py`, `notebooks/OCR Audio/Extrator_Audio_Profissional_v4.ipynb`, `notebooks/OCR Audio/Extrator_Audio_Profissional_v3.ipynb` (progresso), `tests/test_extrator_audio_v4.py`.
- **Resultado medido nessa gravação:** 9,6× tempo real (large-v3, RTX 3060 Ti), confiança média 0,84, 0,8% duvidoso.
- **Benchmark isolado v3 × v4 (5 min, um processo por configuração):** lote do v3 7–19× (large-v3) / 53–57× (turbo), sem timestamps por palavra; v4 preciso 8–9× (large-v3) / 26–27× (turbo); v4 rápido 7–10× (large-v3) / 68× (turbo).
- **Pendências registradas (v3):** cache ignora o modelo; `words` vazio no modo em lote; HTML sem player e sem escape de texto.

### [2026-10-08] — Laboratório de Áudio v5
- **Ambiente:** MATLAB R2023a (Engine 9.14, kernel Jupyter), GNU Octave 11.3 (winget, kernel Jupyter, `OCTAVE_EXECUTABLE` → `octave.exe`), SpeechBrain, Demucs, DeepFilterNet, ClearerVoice, pyannote.audio 4, WhisperX, PyEMD, vmdpy, noisereduce, DNSMOS — no Python 3.10 global, com backup do freeze e travas.
- **Resultado:** 19 métodos × 4 trechos + 3 controles. Acima do piso: EMD (+0,018), MossFormerGAN (+0,017), `voz` v4 (+0,014). Destrutivos: SepFormer, MetricGAN+, `wdenoise`, FRCRN. Whisper instável a ruído de −50 dB → controles obrigatórios em qualquer comparação.
- **Pendente:** gabarito humano para WER; `HF_TOKEN` para pyannote.

### [2026-10-20] — Auditoria da trilha documental + `ocr_core` v4
- **Auditoria:** `docs/AUDIT_VERIFIED.md` — A-01..A-11 conferidos com arquivo:linha (10 confirmados, 1 parcial), A-12/A-13 parciais, A-14 novo. A-01/A-02 reproduzidos executando o v3.
- **Preservação:** `docling_pipeline_v3.py` e `central_cognitiva_v3.py` não foram editados; correções vivem em `scripts/docling_pipeline_v4.py`, `scripts/central_cognitiva_v4.py` e no pacote `src/ocr_core/` (`pyproject.toml`).
- **Contrato:** `schemas/document_result.schema.json` (`ocr-core/document-result/1.0.0`), sincronizado com o código por teste.
- **Decisões:** `docs/adr/0001-motor-documental-reutilizavel.md`, `docs/adr/0002-local-versus-cloud.md` (o pacote não faz chamadas de rede; envio a LLM remoto é responsabilidade e opt-in do consumidor).
- **Testes:** 37 novos aprovados + Docling real opt-in aprovado; suítes antigas v3/compressor/áudio v4 aprovadas; lab v5 NOT_RUN (trava pré-existente).

---

## 🗺️ 6. Índice de Navegação do Repositório

```text
OCR/
├── PAINEL_MESTRE.md                          ← [VOCÊ ESTÁ AQUI] Arquivo de controle mestre
├── README.md                                 ← Apresentação do projeto no GitHub
├── CHANGELOG.md                              ← Histórico de versões e alterações
├── HISTORICO.md                              ← Memória cronológica de marcos e commits
├── ROADMAP.md                                ← Plano de melhorias, prioridades e descarte
├── historico/                                ← Diretório de preservação histórica (SSD Archive)
│   └── README.md                             ← Política de preservação
├── notebooks/
│   ├── OCR Audio/
│   │   ├── Extrator_Audio_Video_Internet_v3.ipynb  ⭐ [NOVO v3] Áudio, Vídeo Local e Internet
│   │   ├── Extrator_Audio_Profissional_v2.ipynb    (v2 - faster-whisper sequencial)
│   │   └── Extrator_Audio_Profissional.ipynb       (v1 - openai-whisper original)
│   └── OCR Document/
│       ├── Docling_DocumentIntelligence_v3.ipynb   ⭐ [NOVO v3] IBM Docling + Document AI
│       ├── OCR5_DocumentIntelligence_Profissional_v2.ipynb (v5.2 - from/to node + GT)
│       ├── OCR5_DocumentIntelligence_Profissional.ipynb    (v5 original)
│       ├── OCR4_SuperOCR_Profissional.ipynb                (v4 original)
│       ├── OCR3_Pipeline_Profissional.ipynb                (v3 original)
│       └── DocContextEngine.ipynb                          (Context Engine)
├── src/ocr_core/                             ⭐ [NOVO v4] motor documental reutilizável (extract → DocumentResult)
├── schemas/document_result.schema.json       ← contrato JSON do ocr_core
├── docs/AUDIT_VERIFIED.md + docs/adr/        ← auditoria verificada e decisões
├── scripts/
│   ├── docling_pipeline_v4.py                ⭐ [NOVO v4] CLI sobre ocr_core
│   ├── central_cognitiva_v4.py               ⭐ [NOVO v4] Central com idempotência/debounce/timeout/DLQ
│   ├── extrator_multimodal_v3.py             ⭐ [NOVO v3] CLI Áudio/Vídeo Local e Web
│   ├── docling_pipeline_v3.py                ⭐ [NOVO v3] CLI Docling Document AI
│   ├── extrator_audio_v2.py                  (v2 CLI faster-whisper)
│   ├── extrator_audio.py                     (v1 CLI openai-whisper)
│   ├── docflow.py                            (v2 pipeline estrutural local)
│   ├── gerar_ocr5_notebook.py                (gerador de OCR5 v2)
│   ├── run_ocr4_superocr.py                  (v4 CLI runner)
│   └── run_ocr3_backtest.py                  (v3 CLI runner)
└── Anotações/                                ← Anotações originais mantidas integralmente
```
