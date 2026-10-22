# Roadmap — Melhorias do Projeto OCR

Este arquivo consolida **todas** as melhorias propostas nas anotações (`Anotações/*.md`, `*.txt`) num
único lugar, com status. As anotações originais não são apagadas — continuam como fonte primária de
cada decisão; este roadmap só resume e rastreia.

Legenda: ✅ Implementado · 🔜 Backlog (não implementado, vale considerar depois) · ❌ Descartado (não
vale a pena, com justificativa) · 🚫 Fora de escopo desta rodada (existia orçamento de prioridade, mas
o usuário limitou o alvo desta rodada a OCR5 + Áudio)

Cada item ✅ vive num arquivo `_v2` novo, ao lado do original intacto (nunca sobrescrevendo) — ver
"Convenção de versionamento" no [`README.md`](README.md).

---

## OCR5 — Document Intelligence

Fonte: `Anotações/README_OCR5.md`, `Anotações/6.md`.

| # | Melhoria | Prioridade original | Status | Nota |
|---|----------|----------------------|--------|------|
| 1 | `from_node`/`to_node` nos conectores (associar cada linha Hough aos nós que ela liga) | ALTA | ✅ Implementado | `ReplicationManifest._nearest_node` em `scripts/gerar_ocr5_notebook.py` → `OCR5_DocumentIntelligence_Profissional_v2.ipynb` |
| 2 | Ground truth manual para imagens (`ground_truth.json` + WER/CER real) | ALTA | ✅ Implementado | `GROUND_TRUTH` + `load_ground_truth()`, `Comparator.compare_all(ground_truth=...)` — idem, notebook v2 |
| 3 | Filtro de falsos positivos no `NodeDetector` (aspect ratio, densidade de conteúdo, posição de borda) | MÉDIA | ✅ Implementado | 2 de 3 sinais reprovados → descarta o contorno — idem, notebook v2 |
| 4 | Performance — paralelismo por página (`ThreadPoolExecutor`, EasyOCR serializado por lock) | MÉDIA | ✅ Implementado | `BacktestEngine._process_page` + `CONFIG['page_workers']` — idem, notebook v2 |
| 5 | Fine-tuning do `SemanticTyper` (regex mais sofisticado) | BAIXA | ❌ Descartado | Precisa de dataset anotado que não existe; manutenção infinita de regex sem ganho real |
| 6 | ESRGAN (upscale por IA antes do OCR) | BAIXA | ❌ Descartado | Ganho marginal sobre DPI 450 + LANCZOS; dois modelos PyTorch (EasyOCR+ESRGAN) causam segfault no Windows |
| 7 | Detecção de setas curvas (Hough só detecta linhas retas) | BAIXA | ❌ Descartado | Complexidade alta (Hough circular/B-splines/DL), fluxogramas corporativos usam majoritariamente linhas retas |
| 8 | API REST síncrona sobre o pipeline | BAIXA | ❌ Descartado | Pipeline leva minutos por documento — API síncrona lenta não é útil; "ordem errada" (resolver performance antes) |
| 9 | Conectores por GNN (Graph Neural Network treinado em diagramas) | BAIXA (médio prazo) | 🔜 Backlog | Ganho real, mas exige dataset anotado e treinamento — projeto à parte |
| 10 | Benchmark em dataset público (FlowchartQA, DiagramNet) | Médio prazo | 🔜 Backlog | Útil para comparação com a literatura, não urgente |
| 11 | Fix do hang do EasyOCR em `run_ocr4_superocr.py` (`multiprocessing` spawn isolado) | Curto prazo (readmeocr4) | 🚫 Fora de escopo | Notebook OCR5 já usa EasyOCR lazy e funciona no Jupyter; o hang é só no script standalone `run_ocr4_superocr.py`, que não entrou no alvo desta rodada |
| 12 | Manifesto v3.0 — coordenadas normalizadas + semântica | Médio prazo (readmeocr4) | ✅ Já existia | Implementado desde o OCR5 original (`position_norm`, `semantic_type`) |
| 13 | Detecção de mudanças entre versões de manifesto | Longo prazo | 🔜 Backlog | Útil para rastrear evolução de processos entre versões do mesmo documento |
| 14 | Fine-tuning de OCR customizado para documentos corporativos brasileiros | Longo prazo | 🔜 Backlog | Vocabulário previsível, mas exige dados rotulados e treino dedicado |
| 15 | Agente de reconstrução end-to-end (manifest → draw.io/Mermaid/BPMN) | Longo prazo — visão de produto | 🔜 Backlog | Fecha o ciclo visão → estrutura → diagrama editável; depende de #1 e #9 estarem maduros |
| 16 | OCR6 — modelo YOLO/DETR treinado em fluxogramas anotados | Visão de longo prazo | 🔜 Backlog | "Projeto inteiro à parte" nas próprias notas — precisa de dados, GPU e treinamento dedicados |

---

## Áudio — Transcrição

Fonte: `Anotações/upgrade.md`, `Anotações/Boa pergunta de arquitetura. Deixa.txt`.

| # | Melhoria | Prioridade original | Status | Nota |
|---|----------|----------------------|--------|------|
| 1 | Trocar `openai-whisper` por `faster-whisper` (CTranslate2, ~3–10x mais rápido) | ALTA | ✅ Implementado | `scripts/extrator_audio_v2.py` + `Extrator_Audio_Profissional_v2.ipynb`, `compute_type` auto (`float16` GPU / `int8` CPU), `beam_size=5`, `vad_filter=True` |
| 2 | WhisperX / Batched Inference + VAD + timestamps por palavra | MÉDIA/Nível 3 | ✅ Implementado (v3) | `scripts/extrator_multimodal_v3.py` + `Extrator_Audio_Video_Internet_v3.ipynb` via `BatchedInferencePipeline` no faster-whisper + Silero VAD (ganho de ~15–35x na RTX 3060 Ti) |
| 3 | Ingestão e streaming direto de vídeos da Web (`yt-dlp` YouTube, etc.) | ALTA (v3) | ✅ Implementado (v3) | Transcrição direta da stream de áudio web sem baixar vídeo full; cache persistente SQLite |
| 4 | Distil-Whisper (modelo destilado, ~6x mais rápido, ~2% menos preciso) | MÉDIA/Nível 3 | 🔜 Backlog | Alternativa para CPUs fracas; na RTX 3060 Ti o batched faster-whisper já atinge 25x |
| 5 | Arquitetura "central cognitiva" — fila de jobs (Redis/RQ), múltiplos workers, watcher de pasta, API FastAPI | Visão de arquitetura de produção | 🔜 Backlog | Faz sentido para volume contínuo de centenas de vídeos/dia |
| 6 | NVIDIA Parakeet / TensorRT-LLM | Nível 4 | ❌ Descartado | Parakeet não suporta português; TensorRT exige compilação manual frágil no Windows |
| 7 | APIs de nuvem (Deepgram, AssemblyAI, Google STT) | Alternativa | ❌ Descartado | Dados saem da máquina do usuário — fora do princípio de pipeline 100% local que o projeto segue |
| 8 | Benchmark Whisper por tamanho (small/medium/large-v3, WER/CER/RTF/VRAM, CPU×GPU) | Melhoria de portfólio | 🟡 Parcial (2026-10-22) | `scripts/benchmark_whisper_v1.py`; WER/CER medidos em áudio sintético, **RTF/latência/VRAM provisórios** (máquina com carga externa) — repetir em máquina ociosa; fala real exige referência revisada por humano |

---

## Document Intelligence v3 — IBM Docling

Fonte: Análise e pesquisa de engenharia de Document AI (2026).

| # | Melhoria | Status | Nota |
|---|----------|--------|------|
| 1 | Layout Deep Learning com DocLayNet (seções, cabeçalhos, rodapés, fórmulas) | ✅ Implementado (v3) | `scripts/docling_pipeline_v3.py` + `Docling_DocumentIntelligence_v3.ipynb` |
| 2 | Extração de tabelas multinível e spans com TableFormer | ✅ Implementado (v3) | Converte tabelas complexas para Markdown, JSON e DataFrames Pandas fiéis |
| 3 | Preservação de ordem de leitura em múltiplas colunas | ✅ Implementado (v3) | Elimina a leitura horizontal cega de PDFs de 2 e 3 colunas |
| 4 | Chunking semântico para RAG / Agentes de IA | ✅ Implementado (v3) | Gera fragmentos prontos para Vector DB respeitando limites de seções |
| 5 | Ponte híbrida Docling + grafos visuais OCR5 | ⚠️ Parcial (reclassificado em 2026-10-20) | A Central só exporta diagramas se existir `replication_manifest.json`, que o pipeline Docling não gera (A-14 em `docs/AUDIT_VERIFIED.md`) |

---

## Document Intelligence v4 — `ocr_core` (auditoria 2026-10-20)

Fonte: `docs/AUDIT_VERIFIED.md`. Os arquivos v3 ficam preservados; as correções vivem nos sucessores.

| # | Melhoria | Status | Nota |
|---|----------|--------|------|
| 1 | Erros tipados no lugar de texto substituto (A-01/A-02) | ✅ Implementado (v4) | `ocr_core.errors`; testes `test_unsupported_*`, `test_ocr_engine_missing_*` |
| 2 | Contrato JSON versionado com proveniência e âncoras | ✅ Implementado (v4) | `schemas/document_result.schema.json` |
| 3 | Chunks ancorados e bloqueio de indexação de FAILED (A-03) | ✅ Implementado (v4) | `ocr_core.chunking` |
| 4 | Central: status por manifesto, idempotência por pipeline/config, sem colisão, debounce, timeout, DLQ (A-04..A-08) | ✅ Implementado (v4) | `scripts/central_cognitiva_v4.py` |
| 5 | `max_pages` real e falha de tabela registrada (A-09/A-10) | ✅ Implementado (v4) | Docling real validado em teste opt-in |
| 6 | Pacote instalável (`pyproject.toml`) para consumo por outros repositórios | ✅ Implementado (v4) | extras `ocr`, `docling`, `central`, `test` |
| 7 | Benchmark em documentos escaneados públicos (CER/WER, tempo por página) | 🔜 Backlog | sem baseline ainda; não publicar metas antes de medir |
| 8 | Ponte `ocr_core` → OCR5 (diagramas) | 🔜 Backlog | depende de mapear blocos para o manifesto v3.x |
| 9 | API HTTP de jobs (202 + consulta de status) | 🔜 Backlog | só quando houver consumidor remoto; hoje o consumo é por import |
| 10 | Isolar o travamento de `tests/test_laboratorio_audio_v5.py` | 🔜 Backlog | pré-existente; provável etapa MATLAB/Octave |

---

## docflow.py

Fonte: `Anotações/contexto codex.txt`.

| # | Melhoria | Status | Nota |
|---|----------|--------|------|
| 1 | Detector mais agressivo para swimlane/fase/caixa colorida | ✅ Já implementado | Feito na própria sessão original (segmentação por cor/miolo, classificação de phase/lane sem OCR) |
| 2 | Backend OCR alternativo local (via API do Windows) | 🔜 Backlog | Mencionado como próximo passo, não perseguido |
| 3 | Edição 100% nativa de shapes na exportação PPTX/DOCX | 🔜 Backlog ("fase 2" nas próprias notas) | Exportação atual reproduz conteúdo/layout principal, não shapes nativos editáveis |

---

## Como este roadmap é mantido

- Cada item ✅ tem o commit correspondente rastreável em `git log` e uma entrada em [`HISTORICO.md`](HISTORICO.md).
- Itens 🔜/❌ não são re-litigados a cada sessão — se uma prioridade mudar, edite a linha aqui com a
  justificativa nova, não abra uma anotação solta de novo.
- Ao propor uma melhoria nova, adicione a linha na tabela certa antes de implementar.
