# OCR5 — Document Intelligence Pipeline

> Pipeline de extração estruturada de documentos visuais com saída em manifesto JSON para agentes de IA.
> Evolução do SuperOCR v4 com detecção de nós por visão computacional, conectores via Hough e classificação semântica BPMN.

---

## O que é este projeto

Este projeto resolve um problema específico: **extrair a estrutura completa de um fluxograma, swimlane ou apresentação em um formato que um agente de IA consiga usar para recriar o documento**.

OCR simples extrai texto. Este pipeline extrai texto **mais** posição, tamanho, cor, forma, hierarquia e relações entre elementos — tudo em um JSON estruturado (`replication_manifest.json`). O destino final desse JSON é um agente que reconstrói o documento em draw.io, Miro, PowerPoint ou código.

**Campo técnico:** Document AI / Intelligent Document Processing (IDP) — subárea da Visão Computacional voltada a documentos. Combina Document Layout Analysis, OCR multi-engine, análise estrutural e geração de representação semântica.

---

## Diferença entre OCR, Document AI e o que este projeto faz

| Abordagem | O que produz | Exemplo |
|---|---|---|
| **OCR puro** | Texto bruto sem estrutura | `"Início Cadastrar cliente Verificar dados Fim"` |
| **OCR + layout** | Texto com posição aproximada | Blocos de texto com bbox |
| **Document AI (este projeto)** | Grafo estruturado de elementos | Nós com tipo, posição, cor, texto, conectores entre eles |

A diferença é a diferença entre extrair pixels e entender o documento.

---

## O que foi construído — versão por versão

| Versão | Principal adição | Limitação que resolveu |
|---|---|---|
| OCR3 | Pipeline base Tesseract + docflow | — |
| OCR4 | DPI 450, RegionOCR, EasyOCR, manifest v2.0 | OCR global cego para estrutura |
| **OCR5** | NodeDetector CV, ConnectorDetector Hough, SemanticTyper, manifest v3.0 | Dependência total do docflow para detectar nós |

---

## Arquitetura OCR5

```
Arquivo (img / pptx / pdf / docx)
         │
         ▼
S1  DocumentIngester ──── renderer PIL DPI 450 para PPTX
         │                native_text para PPTX/PDF com texto
         ▼
S2  Preprocessor ───────── 5 variantes: otsu | adaptive | clahe | clahe_otsu | sauvola float32
         │                 testa qual produz mais texto, retorna a melhor
         ▼
S3  MultiEngineOCR ──────── Tesseract PSM 3/6/11 + EasyOCR (lazy)
         │                  fusão por IoU: mantém span de maior confiança
         ▼
S3b RegionOCR ──────────── por cada nó detectado:
         │                  crop → upscale LANCZOS → sharpen → Otsu → PSM dedicado
         │                  fallback EasyOCR no crop colorido se Tesseract vazio
         ▼
S4  StructureAnalyzer ───── docflow: nós, conectores, fases, raias
         │
         ├──▶ S4c NodeDetector ─── findContours + filtro área/proporção
         │         └── merge_with_docflow() — IoU dedup, sem duplicatas
         │
         ├──▶ S4d ConnectorDetector ── Canny → HoughLinesP
         │         └── filtra interior de nós + dedup por distância
         │
         └──▶ S4e SemanticTyper ────── texto + shape → tipo BPMN
                   (start_event, end_event, gateway, task, subprocess, notification_task)
         ▼
S4b ReplicationManifest v3.0
         │  canvas, nodes (+ position_norm, semantic_type, ocr_confidence)
         │  connectors (docflow + hough), phases, lanes, tables
         ▼
S5  PostProcessor ────────── global span fill → RegionOCR (imagens + PDFs sem texto)
         │                   SemanticTyper → ocr_confidence por nó
         ▼
S6  Exporter ─────────────── JSON + MD + DOCX + PDF + SVG + PNG + HTML diff + CSV
         ▼
S7  BacktestEngine ──────── orquestra S1→S6 por pasta inteira
         ▼
S8  Comparator ──────────── 30 colunas: WER/CER/fuzzy/token_set + CV stats + BPMN types
```

---

## Novidades OCR5 em detalhe

### S4c — NodeDetector

Detecta nós por visão computacional pura, sem dependência do docflow.

**Como funciona:**
1. Binarização `THRESH_BINARY_INV + THRESH_OTSU`
2. Fechamento morfológico (MORPH_CLOSE 3×3) para fechar bordas fragmentadas
3. `findContours(RETR_EXTERNAL)` — só contornos externos
4. Filtro: área mínima 400px², área máxima 12% da imagem total, proporção 0.1–10
5. Deduplicação: se IoU com contorno já aceito > 40%, descarta
6. Detecção de diamante: `approxPolyDP` + teste de distribuição angular uniforme
7. `merge_with_docflow(iou_thr=0.3)`: se CV encontrou nó onde docflow não viu → adiciona

**O que resolve:** quando docflow retorna 0 nós ou bboxes erradas, o RegionOCR agora tem coordenadas válidas. O pipeline não para.

**Limitação honesta:** o NodeDetector detecta contornos fechados. Nós com borda tracejada, sem borda, ou com gradiente de cor sem contraste com o fundo não são detectados. Também detecta falsos positivos (logos, imagens decorativas, caixas de legenda). O filtro de área reduz isso mas não elimina.

---

### S4d — ConnectorDetector

Detecta setas e linhas de fluxo via Transformada de Hough Probabilística.

**Como funciona:**
1. Canny (threshold 50/150) para extrair bordas
2. `HoughLinesP(threshold=40, minLineLength=25, maxLineGap=8)` — segmentos de linha
3. Filtro: remove segmentos onde ambos os pontos estão dentro de um nó (ruído de borda)
4. Deduplicação: descarta segmentos com distância < 12px dos endpoints de um já aceito
5. `merge_with_docflow`: se docflow detectou conectores, adiciona só Hough > 50px; se docflow retornou vazio, usa Hough > 30px

**O que resolve:** o manifesto passa a ter conectores mesmo em diagramas onde docflow retornou zero.

**Limitação honesta:** HoughLinesP detecta segmentos de linha reta. Setas curvas, conectores com cotovelos (L-shape) ou conectores diagonais com ângulo incomum são detectados como múltiplos segmentos fragmentados, não como um conector único com rota. A cabeça da seta não é detectada — não sabemos a direção. O `from_node` e `to_node` ficam `null` no manifesto.

---

### S4e — SemanticTyper

Classifica cada nó em um tipo semântico BPMN usando texto + shape + role.

**Tipos suportados:**

| Tipo | Critério |
|---|---|
| `start_event` | texto contém: inicio, start, começo, begin |
| `end_event` | texto contém: fim, end, encerramento, termino, finalizar |
| `gateway_exclusive` | shape=diamond OR role=decision OR texto com decisão/verificar/? |
| `task` | padrão (maioria dos nós) |
| `subprocess` | texto contém: subprocesso, subprocess, processo |
| `notification_task` | texto contém: notificar, enviar, email, mensagem |
| `pool_lane` | role=phase ou title_band |
| `swimlane` | role=lane |

**O que resolve:** o manifesto passa a ter `semantic_type` e `semantic_color` por nó, permitindo ao agente de reconstrução aplicar o estilo visual correto por tipo (gateway = losango amarelo, end_event = círculo vermelho, etc.).

**Limitação honesta:** a classificação é regex sobre texto em português/inglês. Funciona bem para terminologia comum de processos corporativos brasileiros. Falha para vocabulário específico de domínio (termos técnicos de saúde, jurídico, engenharia) que não casam com os padrões. Também não distingue `gateway_inclusive` de `gateway_exclusive` — tudo que parece uma decisão vira `gateway_exclusive`.

---

### Manifest v3.0 — o que mudou

| Campo | Versão | Descrição |
|---|---|---|
| `position_norm` | v3.0 (novo) | Posição normalizada 0–1 (independente de resolução) |
| `size_norm` | v3.0 (novo) | Tamanho normalizado 0–1 |
| `semantic_type` | v3.0 (novo) | Tipo BPMN inferido |
| `semantic_color` | v3.0 (novo) | Cor sugerida para o tipo |
| `ocr_confidence` | v3.0 (novo) | Confiança Tesseract individual do nó (0–100) |
| `ocr_source` | v2.0+ | `region_ocr` ou `global_ocr` |
| `position_pct` | v2.0+ | Posição em percentual |
| `summary.cv_nodes` | v3.0 (novo) | Quantos nós vieram do NodeDetector |
| `summary.hough_connectors` | v3.0 (novo) | Quantos conectores vieram do Hough |
| `summary.semantic_types` | v3.0 (novo) | Distribuição de tipos BPMN |

---

## Resultados — backtest mari2/ (referência OCR4)

> OCR5 herda os resultados do OCR4 nos arquivos originais. Estes números são base de comparação.

| Arquivo | Tipo | Nós docflow | Nós +CV | RegionOCR | Conf global% | Conectores |
|---|---|---|---|---|---|---|
| Sem título.png | swimlane_flowchart | 24 | +? (varia) | 16/24 (67%) | 62.7% | 0→? (Hough) |
| Sem título2.png | swimlane_flowchart | 33 | +? | 17/33 (52%) | 68.2% | 0→? |
| mob2conV2.pptx | presentation | 23 slides | — (native) | — | 80–91% | 0 |
| mob2conV3.pptx | presentation | 27 slides | — (native) | — | 79–90% | 0 |

> Para PPTX o NodeDetector e ConnectorDetector não são ativados — o renderer PIL DPI 450 e o native_text já garantem extração precisa. Faz sentido: PPTX tem XML com coordenadas exatas, não precisa de CV para isso.

---

## Análise crítica honesta

### O que funciona bem

**O fluxo geral é correto.** A decisão de tratar cada nó como uma imagem independente para OCR (RegionOCR) é a abordagem certa para fluxogramas. Nenhum OCR global vai bem nesse tipo de documento. Isso é o diferencial real do pipeline desde o v4.

**O manifesto JSON é o produto certo.** A saída não é texto — é uma especificação de reconstrução. Isso tem valor real para agentes de IA. Um agente que recebe `position_norm`, `semantic_type` e `ocr_confidence` consegue tomar decisões (onde posicionar, qual estilo aplicar, quais nós precisam revisão humana).

**NodeDetector resolve o gargalo crítico do v4.** Antes, se docflow falhasse, o pipeline parava sem nós. Agora há sempre uma detecção de fallback. Para imagens bem contrastadas (bordas pretas em fundo branco), o NodeDetector funciona bem e complementa o docflow.

**`position_norm` é a adição mais prática.** Coordenadas normalizadas são independentes de resolução e DPI. O agente de reconstrução pode posicionar elementos em qualquer canvas sem fazer conversão. Deveria ter existido desde o v2.

---

### O que não funciona bem

**ConnectorDetector é ruidoso.** HoughLinesP em fluxogramas reais detecta dezenas de segmentos, a maioria sendo bordas de shapes, linhas de grade, ou ruído de compressão JPEG. O filtro de interior de nós ajuda, mas o resultado ainda tem falsos positivos. Para um agente de reconstrução, um manifesto com 40 "conectores" dos quais 35 são bordas de shapes é pior do que ter 0 conectores — o agente vai desenhar linhas em lugares errados.

**`from_node` e `to_node` são sempre null.** Um conector sem origem e destino não é um conector — é uma linha. O manifesto v3.0 ainda não resolve o problema fundamental de saber *quais nós* um conector liga. Isso exige cálculo de interseção entre linha e bbox de nó, ou um modelo de grafo.

**SemanticTyper é regex frágil.** Funciona para os exemplos de teste (fluxogramas de processo corporativo em português). Quebra em:
- Nomes próprios: "Rafael verificar cadastro" → classifica como `gateway_exclusive`
- Vocabulário técnico não mapeado
- Texto truncado pelo OCR: "Iníci" não casa com `\b(inicio)\b`
- Texto em inglês misturado com português

**ocr_confidence por nó é caro.** Para cada nó, o sistema faz um segundo `image_to_data` no crop. Para um slide de 50 nós, isso dobra o tempo de OCR. O retorno é questionável — a confiança do Tesseract no crop não é uma métrica confiável de qualidade do texto extraído. Tesseract frequentemente retorna confiança alta em texto errado e confiança baixa em texto correto quando a fonte é incomum.

**EasyOCR ainda não funciona no script.** O problema do DataLoader `pin_memory` no Windows não foi resolvido. Quem usa `run_ocr4_superocr.py` (ou o equivalente OCR5) não tem o melhor engine para imagens coloridas.

**Sauvola em float32 ainda é lento.** A mudança de float64 para float32 reduziu o consumo de memória de 91MB para 45MB, mas o tempo de processamento do Sauvola a DPI 450 ainda é significativo (~2-5s por imagem). Para PPTX com 30 slides, isso acumula.

---

### Onde estamos honestamente

O OCR5 é um bom pipeline de **pesquisa e prototipagem** para extração de documentos visuais. Ele:
- Extrai a estrutura de fluxogramas com razoável precisão para casos bem comportados
- Produz um manifesto rico o suficiente para agentes de IA
- Tem fallbacks em cada etapa crítica
- Cobre 4 tipos de documento com um único fluxo

Ele **não é** um sistema de produção. Problemas que o impediriam em produção:
1. Tempo de processamento: um PPTX de 30 slides pode levar 5-15 minutos
2. Falso-positivos no ConnectorDetector em documentos com muito ruído visual
3. Sem tolerância a erros de layout incomum
4. Sem API ou interface — só notebook e script

---

## Precisa melhorar? Análise por prioridade

### Melhorias que valem a pena agora

**[ALTA] Conectores — associar from_node/to_node**

O maior gap do manifesto. Implementação: para cada segmento Hough, calcular qual nó está mais próximo de cada endpoint. Nó com menor distância endpoint→bbox vira `from_node`/`to_node`.

```
para cada conector Hough:
    endpoint_1 → nó com menor dist(endpoint, centro_nó) = from_node
    endpoint_2 → nó com menor dist(endpoint, centro_nó) = to_node
    se dist > threshold: from_node = null (linha solta, não conecta nó)
```

Isso transformaria os conectores de "linhas soltas" em "arestas de grafo" — o que eles deveriam ser.

Esforço: ~30 linhas de código. Impacto: alto.

---

**[ALTA] Ground truth para imagens**

Hoje `acuracia%` é `None` para todas as imagens PNG/JPG. Sem isso, não sabemos se o pipeline está melhorando ou piorando entre versões.

Solução mínima: criar um arquivo `ground_truth.json` por pasta de teste com o texto correto de cada nó:

```json
{
  "Sem título.png": {
    "full_text": "Início\nCadastrar cliente...",
    "nodes": [
      {"id": "n_001", "text": "Início"},
      {"id": "n_002", "text": "Cadastrar cliente no sistema"}
    ]
  }
}
```

O Comparator lê esse arquivo e usa como referência. Uma tarde de trabalho manual vira métricas quantitativas permanentes.

Esforço: médio (trabalho manual de anotação). Impacto: crítico para desenvolvimento futuro.

---

**[MÉDIA] Filtro de falsos positivos no NodeDetector**

Problema: o NodeDetector detecta logos, decorações, caixas de legenda. Solução: adicionar heurísticas de contexto:

1. **Razão de aspecto**: shapes de processo geralmente têm proporção 0.3–3.0. Muito largo ou muito alto provavelmente não é nó.
2. **Densidade de texto**: fazer OCR rápido no crop. Se não há texto, provavelmente não é nó.
3. **Posição**: elementos na borda extrema da imagem (< 2% da largura) tendem a ser decoração.
4. **Consistência de tamanho**: se a maioria dos nós tem ±30% de área similar, outliers extremos provavelmente são ruído.

Esforço: ~50 linhas. Impacto: médio (reduz ruído, melhora qualidade do manifesto).

---

**[MÉDIA] Performance — paralelismo por página**

Para PPTX com muitos slides, as páginas são independentes. Processar em paralelo com `concurrent.futures.ThreadPoolExecutor` reduziria o tempo de processamento proporcionalmente ao número de cores.

Cuidado: EasyOCR não é thread-safe. Tesseract sim. Separar: Tesseract em threads, EasyOCR em série.

Esforço: ~20 linhas. Impacto: alto em documentos grandes.

---

### Melhorias que não valem a pena agora

**[BAIXA] Fine-tuning do SemanticTyper**

O SemanticTyper regex funciona bem para o caso de uso atual (processos corporativos brasileiros). Adicionar mais padrões vai virar manutenção infinita e ainda vai quebrar para vocabulário fora do esperado. A solução correta seria um classificador ML treinado em exemplos — mas isso requer dataset anotado que não existe. **Não vale investir agora.**

**[BAIXA] ESRGAN upscale**

ESRGAN produz texto mais nítido que LANCZOS para imagens muito baixas resolução. Mas a DPI 450 já garante imagens grandes o suficiente para o RegionOCR. O ganho marginal de ESRGAN não justifica a complexidade de manter dois modelos PyTorch sem conflito no Windows. **Manter LANCZOS.**

**[BAIXA] Detecção de setas curvas**

HoughLinesP só detecta segmentos retos. Setas curvas exigem detecção de curvas (Hough circular, B-splines, ou modelo de deep learning). Complexidade alta, retorno baixo para os tipos de documentos atuais (fluxogramas corporativos tipicamente usam linhas retas). **Não vale agora.**

**[BAIXA] API REST**

Expor o pipeline como endpoint HTTP seria útil para integração — mas o pipeline demora minutos por documento. Uma API REST síncrona que demora 5 minutos por request não é útil. Antes de fazer API, precisa resolver performance. **Ordem errada.**

---

### O que realmente mudaria o resultado — OCR6

Se houver uma próxima versão, a mudança de maior impacto seria substituir o docflow + NodeDetector + ConnectorDetector por um modelo de detecção de objetos (YOLO, DETR, ou similar) treinado especificamente em fluxogramas. Um modelo que aprende "isso é um nó", "isso é uma seta" diretamente de imagens anotadas seria substancialmente mais preciso do que qualquer combinação de heurísticas.

Datasets públicos que existem: FlowchartQA, DiagramNet, DUDE. Esforço: alto. Impacto: transformador.

---

## Stack completa

```
Python 3.10
Tesseract OCR 5.x          PSM 3/6/7/8/11 — OCR global e por região
EasyOCR 1.7+               lazy init — notebook only (Windows hang fix)
OpenCV 4.x                 contornos, Hough, Canny, threshold, morfologia
scikit-image               Sauvola float32 — binarização local
Pillow                     renderer PIL DPI 450, upscale LANCZOS
python-pptx                extração native XML PPTX
pdfplumber + PyMuPDF       extração PDF (texto + imagem)
docflow                    análise estrutural (nós, conectores, fases)
jiwer                      WER/CER
rapidfuzz                  fuzzy ratio + token_set_ratio
plotly                     dashboard interativo
reportlab                  exportação PDF
pandas                     métricas e CSVs
```

---

## Uso

```python
# Notebook — processar pasta
resultados = backtest.run('minha_pasta/')

# Comparador completo
df = comparator.compare_all(resultados)
comparator.print_summary(df)
comparator.dashboard(df)

# Arquivo individual com visualização CV
cv_nodes  = node_detector.detect(img)
cv_conns  = connector_detector.detect(img, nodes=cv_nodes)
node_detector.visualize(img, cv_nodes)
connector_detector.visualize(img, cv_conns)
```

```bash
# Gerar o notebook (se necessário)
python gerar_ocr5_notebook.py
```

---

## Estrutura de saída

```
ocr5_output/
└── <pasta>/
    └── <arquivo>/
        ├── manifest_completo.json      ← manifesto consolidado todas as páginas
        └── page_001/
            ├── replication_manifest.json   ← v3.0: semantic_type, position_norm, ocr_confidence
            ├── reconstruction_prompt.md
            ├── extracted_text.txt
            ├── structured.md               ← tipos BPMN + confiança por nó
            ├── original.png
            ├── preprocessed.png
            ├── page_001.svg
            ├── reconstructed.docx          ← semantic_type + ocr_confidence no corpo
            ├── extracted.pdf
            ├── ocr_stats.csv               ← stats por engine (Tesseract PSM3/6/11, EasyOCR)
            └── diff_gt_vs_ocr.html         ← diff visual (só quando há GT)
```

---

## Conclusão

O OCR5 é um pipeline funcional e bem estruturado para um problema genuinamente difícil. O salto mais importante foi no v4 (RegionOCR + DPI 450) — o v5 consolida e complementa com fallbacks de CV. O próximo salto real requer anotação de dados e treinamento de modelo dedicado, o que é um projeto de outra escala.

Para o uso atual (extrair fluxogramas corporativos para alimentar agentes de IA), o pipeline está em um estado bom o suficiente. As duas melhorias que justificam esforço imediato são: **associar from_node/to_node nos conectores** e **criar ground truth manual para as imagens de teste**. Todo o resto é refinamento marginal.
