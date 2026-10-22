# Auditoria verificada — trilha documental (2026-10-20)

Escopo: `scripts/docling_pipeline_v3.py` e `scripts/central_cognitiva_v3.py` (preservados sem edição,
regra de Preservação Absoluta do `PAINEL_MESTRE.md`). Cada achado foi conferido lendo as linhas
citadas; A-01 e A-02 também foram reproduzidos executando o código v3 em arquivos sintéticos.

Legenda: **CONFIRMADO** · **PARCIAL** (procede em parte ou com nuance) · **DESCARTADO**.
"Corrigido em" aponta o sucessor versionado e o teste de regressão.

| ID | Achado | Veredito | Evidência (arquivo:linha) | Corrigido em / teste |
|---|---|---|---|---|
| A-01 | Fallback fabrica texto | **CONFIRMADO** | `docling_pipeline_v3.py:152-154` grava `"Extracao do documento <nome>"` sem PyMuPDF; `:166-167` grava `"Processamento de <nome>"` para formato não tratado. Reproduzido: `relatorio.docx` → markdown `"…Processamento de relatorio.docx"` e `gerar_chunks_semanticos` devolveu 1 chunk indexável com esse texto. | `ocr_core.extract` (`UNSUPPORTED_FORMAT`/`MISSING_DEPENDENCY`, status FAILED); `test_unsupported_format_fails_without_fabricated_text`, `test_unsupported_never_fabricates` |
| A-02 | `except Exception` vira texto vazio | **CONFIRMADO** | `docling_pipeline_v3.py:163-165`. Reproduzido com binário Tesseract inexistente: saída `{'paginas': [{'pagina': 1, 'texto': ''}]}`, nenhum campo de erro. | `TesseractEngine` → `MISSING_DEPENDENCY` / `OCR_ENGINE_ERROR` por página; `test_ocr_engine_missing_binary_is_typed_failure`, `test_blank_image_is_failed_no_text` |
| A-03 | Chunking sem ancoragem | **CONFIRMADO** | `docling_pipeline_v3.py:218-254`: divide markdown por `\n\n` e tamanho; chunk só tem `id/secao/conteudo` (sem página, bbox, documento, versão). | `ocr_core.chunking.chunks_for_index` (document_id, sha256, pages, anchors; não cruza páginas; FAILED não indexa); `TestChunking` |
| A-04 | Sucesso = exit code | **CONFIRMADO** | `central_cognitiva_v3.py:269-273,287`: `returncode == 0` → `True`; o v3 do pipeline sai 0 mesmo com texto fictício (A-01). `:275-277` espera `replication_manifest.json`, que o `docling_pipeline_v3.py` nunca grava (ramo morto). | `central_cognitiva_v4._run_document` lê `document_result.json`; `TestVerification` (exit 0 + FAILED → FAILED; sem manifesto → `NO_RESULT_MANIFEST`) |
| A-05 | Idempotência só por hash do arquivo | **CONFIRMADO** | `central_cognitiva_v3.py:72-76,188-191`: consulta só `file_hash`; mudar modelo/engine não reprocessa (sem `--force`). | chave = sha256 + versão do pipeline + hash da config (+ tenant); `test_key_changes_with_pipeline_version_and_config`, `test_config_change_reprocesses` |
| A-06 | Colisão de saída por `stem` | **CONFIRMADO** | `central_cognitiva_v3.py:202`: `out/<categoria>/<stem>`; dois `relatorio.pdf` diferentes escrevem na mesma pasta. | pasta `<job_id>_<sha12>_<nome-seguro>`, escrita em `.tmp_<job>` + `os.replace`; `test_same_stem_different_files_do_not_collide` |
| A-07 | Watcher dispara jobs duplicados | **CONFIRMADO** | `central_cognitiva_v3.py:317-329`: `on_created` e `on_modified` chamam `process_file` direto, sem debounce nem trava; estabilidade só por tamanho (`:163-176`). | `Debouncer`, índice único parcial `ux_inflight` (um job em andamento por chave), estabilidade por tamanho+mtime+abertura; `test_burst_of_events_yields_single_due`, `test_inflight_claim_is_exclusive` |
| A-08 | Subprocesso sem timeout e com stdout em memória | **CONFIRMADO** | `central_cognitiva_v3.py:240,255,269`: `subprocess.run(capture_output=True)` sem `timeout`. Ponto positivo mantido: lista de argumentos, sem `shell=True`. | `run_subprocess` (timeout + kill, log em arquivo, só a cauda em memória); `test_timeout_kills_process`, `test_large_output_goes_to_log_not_memory`, `test_document_timeout_marks_failed` |
| A-09 | `max_pages` ignorado | **CONFIRMADO** | `docling_pipeline_v3.py:39-41` guarda o valor; nenhuma outra linha o usa (grep). O CLI `main()` nem expõe a opção. | PyMuPDF: laço limitado; Docling: `page_range`; `test_max_pages_is_applied`, `test_max_pages_flag` |
| A-10 | Falha de tabela engolida | **CONFIRMADO** | `docling_pipeline_v3.py:112-113` (`except Exception: pass`). | `docling_adapter` registra `TABLE_EXTRACTION_FAILED` e o documento vira PARTIAL. Teste com Docling real é opt-in (`OCR_RUN_DOCLING=1`). |
| A-11 | Rótulo de versão confuso | **PARCIAL** | `docling_pipeline_v3.py:6,72,118` dizem "IBM Docling v2"; o pacote instalado é `docling 2.107.0`, então "v2" é a versão *major* da biblioteca e o "v3" do nome é a geração do script — não está errado, mas nenhuma versão medida vai para a saída. | proveniência com `parser_version`/`ocr_engine_version` medidos; `test_provenance_records_measured_versions` |
| A-12 | Sem trilha de aprovação/RBAC/DLQ/métricas | **PARCIAL** | Procede para a v3. Aprovação de alterações de engenharia e RBAC estão fora do escopo deste repositório (motor documental). DLQ e status por job foram incorporados. | `DEAD_LETTER` após `max_attempts`, `LEASE_EXPIRED` para jobs órfãos; `test_dead_letter_after_max_attempts`, `test_stale_processing_lease_recovered` |
| A-13 | Local-first vs LLM remoto | **PARCIAL** | Nenhum script auditado chama API de LLM (grep por `anthropic`/`openai`/`claude`/`requests.post` vazio). O risco é futuro: qualquer consumidor que envie o conteúdo extraído a um LLM remoto. | Política em `docs/adr/0002-local-versus-cloud.md`; `provenance.processing_location = "local"` no contrato |

## Achados adicionais

- **A-14 (novo) — ponte Docling→diagramas morta.** Ver A-04: a Central v3 só exporta diagramas se
  existir `replication_manifest.json`, que nenhum caminho do pipeline documental v3 produz. A v4 mantém o
  comportamento (exporta se o manifesto existir) e o ROADMAP registra a ponte como pendente.
- **Suíte pré-existente:** `tests/test_laboratorio_audio_v5.py` não termina neste ambiente (trava após 10
  testes, provavelmente na etapa MATLAB/Octave); registrado como NOT_RUN conhecido, fora do escopo desta rodada.

## Como reproduzir

```bash
python -m pytest tests/test_ocr_core.py tests/test_central_cognitiva_v4.py tests/test_docling_pipeline_v4.py -q
OCR_RUN_DOCLING=1 python -m pytest tests/test_docling_pipeline_v4.py -k docling_engine_real   # Docling real
```
