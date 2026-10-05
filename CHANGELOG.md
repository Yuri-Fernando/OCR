# Changelog

Todas as alterações notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
e este projeto adere ao versionamento semântico e por gerações de arquivos (`_v2`, `_v3`...).

---

## [Não lançado]

### Adicionado
- **Central Cognitiva v3** (`scripts/central_cognitiva_v3.py`) para monitoramento de pasta, roteamento por tipo, fila auditável em SQLite e deduplicação por SHA-256.
- **Exportador de diagramas v3** (`scripts/manifest_to_diagram.py`) para Mermaid, Markdown, draw.io e BPMN 2.0 a partir do manifesto estrutural.
- **Suíte de testes v3** (`tests/test_v3_components.py`) cobrindo exportadores, persistência SQLite e classificação de entradas.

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
