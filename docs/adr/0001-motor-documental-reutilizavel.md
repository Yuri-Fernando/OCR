# ADR 0001 — Motor documental reutilizável (`ocr_core`)

- **Status:** aceito (2026-10-20)
- **Contexto:** a trilha documental vivia em scripts CLI e notebooks (`docling_pipeline_v3.py`, OCR3–OCR5).
  Outros projetos precisam consumir a extração por import Python, com contrato estável. A auditoria
  (`docs/AUDIT_VERIFIED.md`) mostrou que o v3 podia fabricar texto, engolir erros e ignorar `max_pages`.

## Decisão

1. Criar o pacote `src/ocr_core` (instalável com `pip install -e .`), com uma única função pública
   `extract(path, ExtractionConfig) -> DocumentResult`.
2. O pacote **encapsula** os motores existentes por adapters (PyMuPDF, Tesseract via pytesseract, Docling);
   não copia notebooks nem scripts históricos, que permanecem intactos.
3. Contrato de saída versionado `ocr-core/document-result/1.0.0`, exportado em
   `schemas/document_result.schema.json` e validado em teste. Regras:
   - todo bloco tem página, bbox, unidade e `evidence.anchor`;
   - campo desconhecido é `null`; confiança só quando o motor a fornece;
   - status agregado `COMPLETED` / `PARTIAL` / `FAILED` + `errors[]` com `reason_code` estável;
   - documento `FAILED` nunca é indexável (`chunks_for_index` levanta `NotIndexableError`).
4. Roteamento pelo conteúdo (magic bytes), não pela extensão.
5. Idempotência: `idempotency_key = sha256(tenant | sha256(arquivo) | pipeline_version | config_hash)`;
   `document_id = "doc_" + key[:24]`. Mudou o pipeline ou a configuração → outro resultado, histórico preservado.
6. Os sucessores dos scripts seguem a regra de versionamento: `docling_pipeline_v4.py` (CLI sobre `ocr_core`)
   e `central_cognitiva_v4.py` (fila corrigida). Os v3 continuam executáveis.

## Fora do escopo

Representação de desenho técnico (geometria CAD, cotas, tolerâncias), planejamento de alterações e
integração com CAD pertencem a um consumidor separado; este repositório entrega apenas o motor documental.

## Consequências

- (+) consumidores externos dependem de um schema, não de detalhes internos dos notebooks.
- (+) falhas ficam explícitas; nada vazio ou inventado entra em um índice.
- (−) duas gerações convivem (v3 e v4); a documentação aponta a v4 como recomendada.
- (−) o caminho Docling real depende de modelos baixados no primeiro uso; o teste correspondente é opt-in.
