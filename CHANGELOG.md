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
