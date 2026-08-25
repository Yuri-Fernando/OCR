# SuperOCR v4 — Document Intelligence Pipeline

> **OCR5 já disponível:** veja `OCR5_DocumentIntelligence_Profissional.ipynb` — resolve as 3 limitações centrais do v4.

Pipeline completo de **visão computacional + Document AI** para extração estruturada de documentos (fluxogramas, swimlanes, apresentações, PDFs, imagens) com geração de manifesto de reconstrução para agentes de IA.

---

## O que é este trabalho? — Visão Computacional e Document AI

Este projeto é um sistema de **Inteligência de Documentos (Document AI / Intelligent Document Processing — IDP)**, que combina:

| Campo | O que é | Onde aparece no pipeline |
|---|---|---|
| **Visão Computacional (CV)** | Extração de informação de imagens usando algoritmos | Pré-processamento, detecção de contornos, Hough, binarização |
| **OCR (Optical Character Recognition)** | Conversão de imagem de texto em texto digital | Tesseract, EasyOCR |
| **Document Layout Analysis** | Identificar onde estão os elementos (nós, tabelas, títulos) | docflow, NodeDetector, RegionOCR |
| **Document Understanding** | O que significam esses elementos e como se relacionam | SemanticTyper, ReplicationManifest |
| **Structured Output / AI Grounding** | Transformar o documento em dado estruturado para IA | Manifest v2/v3, reconstruction_prompt |

**OCR sozinho não é suficiente para documentos visuais.** Um fluxograma não é um documento de texto — é um grafo visual. OCR global trata a imagem como uma página de texto contínuo e produz texto sem estrutura. O que este pipeline faz é **Document Layout Analysis + Structural Understanding + OCR por região**, que é uma subárea da Visão Computacional voltada a documentos.

O produto final (o manifesto JSON) não é texto extraído — é uma **especificação de reconstrução**: posições, cores, tamanhos, hierarquia e relações entre elementos, pronta para um agente de IA recriar o documento em qualquer ferramenta.

---

## Como as limitações são resolvidas — Plano de Aplicação

### Limitação 1: O pipeline depende totalmente do docflow para detectar nós

**O problema:** Se o docflow não detectar corretamente as bboxes dos nós (devido a cores não-convencionais, elementos sobrepostos, ou diagramas fora do padrão), o RegionOCR recebe coordenadas erradas. Crops fora do nó = OCR errado. Todo o ganho de precisão do RegionOCR vai por água abaixo.

**Como resolver — S4c NodeDetector (implementado no OCR5):**

```
Imagem → Binarização Otsu → findContours (OpenCV)
       → Filtro por área/proporção → Identificação de diamonds
       → merge_with_docflow() — deduplicação por IoU
       → Lista unificada de nós (docflow + CV fallback)
```

O NodeDetector roda em paralelo com o docflow e **funde os resultados**:
- Se docflow detectou um nó nessa região (IoU > 0.3) → mantém o nó do docflow (mais rico em metadados)
- Se CV detectou um nó que docflow não viu → adiciona como `source: "node_detector_cv"`
- Se docflow retornou 0 nós → usa apenas os nós CV

Resultado: o RegionOCR sempre tem coordenadas para trabalhar, mesmo quando docflow falha.

### Limitação 2: Detecção de conectores é fraca

**O problema:** Setas e linhas de fluxo são os elementos mais difíceis de detectar visualmente. O docflow os detecta por heurística e perde muitos em diagramas complexos. O manifesto frequentemente tem `total_connectors = 0` mesmo em fluxogramas densos.

**Como resolver — S4d ConnectorDetector (implementado no OCR5):**

```
Imagem → Canny (detecção de bordas) → HoughLinesP
       → Filtro por comprimento mínimo → Remove segmentos dentro de nós
       → Deduplicação por distância → merge_with_docflow()
```

A Transformada de Hough Probabilística (`HoughLinesP`) é o algoritmo clássico de CV para detectar segmentos de linha. Para fluxogramas, setas são linhas retas com comprimento > 25px. O ConnectorDetector filtra ruído (bordas internas de nós) e deduplicata segmentos paralelos próximos.

Resultado: o manifesto passa a ter conectores mesmo quando docflow os perde, com campo `source: "hough"` para rastreabilidade.

### Limitação 3: Sem ground truth para imagens (acurácia não medida)

**O problema:** O comparador (S8) mede WER/CER usando `native_text` como ground truth. Para imagens PNG/JPG, não há texto nativo — a `acuracia%` fica sempre vazia. Não sabemos se o OCR está bom ou ruim.

**Como resolver — duas abordagens:**

**Abordagem 1 (automática):** Usar o `ocr_confidence` por nó (implementado no OCR5). Em vez de medir acurácia por comparação, medie a confiança do Tesseract em cada crop individual. Confiança > 70% por nó é um proxy razoável de qualidade.

**Abordagem 2 (ground truth manual):** O notebook OCR5 inclui uma célula de anotação onde você pode fornecer o texto correto de cada imagem como string Python. O comparador usa esse texto como referência para calcular WER/CER real.

**Abordagem 3 (VLM automático — OCR6 roadmap):** Usar GPT-4o Vision ou Claude para ler a imagem e gerar o texto correto automaticamente. Esse texto vira o ground truth para o pipeline medir sua própria acurácia.

---

---

## O que foi construído

O SuperOCR v4 é uma evolução do OCR3 que combina cinco tecnologias de extração em um único pipeline orquestrado, com saída estruturada (`replication_manifest.json`) pronta para consumo por agentes de IA.

### Tecnologias integradas

| Tecnologia | Papel no pipeline |
|---|---|
| **Tesseract PSM 3/6/11** | OCR global com múltiplos modos de layout |
| **EasyOCR** (deep learning) | Melhor desempenho em texto sobre fundo colorido |
| **RegionOCR** | Crop por elemento + PSM dedicado + upscale LANCZOS |
| **docflow** | Detecção de nós, conectores, fases e raias |
| **PIL Renderer DPI 450** | Renderização fiel de PPTX com cores e texto reais |

### Arquitetura do pipeline

```
Arquivo (img/pptx/pdf/docx)
        │
        ▼
   S1 DocumentIngester
   (renderer PIL DPI 450 para PPTX)
        │
        ▼
   S2 Preprocessor
   (sharpen → 5 variantes → melhor por chars)
        │
        ▼
   S3 MultiEngineOCR
   (Tesseract PSM 3/6/11 + EasyOCR → fusão por IoU)
        │
        ▼
   S4 StructureAnalyzer
   (docflow → nós, conectores, fases, raias)
        │
        ▼
   S4b ReplicationManifest v2.0
   (canvas, nodes, connectors, phases, lanes, tables)
        │
        ▼
   S5 PostProcessor
   ├── enrich_nodes (spans globais)
   └── RegionOCR S3b (crop+upscale+PSM por nó, só em imagens)
        │
        ▼
   S6 Exporter
   (JSON, MD, DOCX, PDF, SVG, PNG, HTML diff, CSV)
        │
        ▼
   S8 Comparator
   (24 colunas: WER/CER/fuzzy/token_set/cobertura/regionOCR)
```

### Saída por documento

Cada arquivo processado gera em `ocr4_output/<pasta>/<arquivo>/page_XXX/`:

```
replication_manifest.json   ← manifesto v2.0 para agente IA
reconstruction_prompt.md    ← instrução de reconstrução
extracted_text.txt
structured.md
original.png / preprocessed.png
page_001.svg
reconstructed.docx
extracted.pdf
ocr_stats.csv               ← stats por engine OCR
diff_gt_vs_ocr.html         ← diff visual GT vs extração
```

### Resultados do backtest (mari2/)

| Arquivo | Tipo | Nós | RegionOCR | Conf OCR% |
|---|---|---|---|---|
| Sem título.png | swimlane_flowchart | 24 | 16 enriquecidos (67%) | 62.7% |
| Sem título2.png | swimlane_flowchart | 33 | 17 enriquecidos (52%) | 68.2% |
| mob2conV2.pptx | presentation | 23 slides | — (native) | 80–91% |
| mob2conV3.pptx | presentation | 27 slides | — (native) | 79–90% |

---

## Análise crítica

### O que funciona bem

**Ponto forte central: o pipeline é generalista e robusto.** Processa 4 tipos de documento com um único fluxo, adapta o pré-processamento por tentativa, e usa fallbacks em cada etapa — se EasyOCR falhar, cai para Tesseract; se Tesseract no crop falhar, cai para EasyOCR no crop colorido; se OCR falhar, usa `native_text`.

**RegionOCR é o diferencial real.** O OCR global trata a imagem inteira como texto contínuo — péssimo para fluxogramas onde cada nó é uma ilha visual isolada. Dar um PSM dedicado a cada elemento, com upscale e binarização própria, é a abordagem correta para esse tipo de documento.

**Manifesto v2.0 é o produto certo.** A saída não é um arquivo de texto — é uma especificação estruturada com posições, cores, tamanhos e hierarquia, que um agente pode usar para reconstruir o documento em qualquer ferramenta (draw.io, Miro, PowerPoint, código). Isso é mais útil que OCR puro.

**DPI 450 no renderer PPTX** eliminou o problema crítico do OCR3 onde slides viram imagens brancas. Agora o PIL desenha shapes com cor e texto reais antes de extrair.

---

### Pontos fracos e limitações honestas

#### 1. Dependência total do docflow para estrutura
Se `docflow` não detectar os nós corretamente (bboxes erradas, nós faltando), o RegionOCR recebe coordenadas ruins e os crops ficam fora do elemento. O pipeline não tem fallback de detecção de nós independente do docflow.

#### 2. Confiança OCR baixa em imagens (~62–68%)
A `conf_ocr%` global reflete o Tesseract na imagem inteira pré-processada, que inclui fundo, setas, bordas — não só o texto. O número subestima a qualidade real da extração por nó. Mas também indica que para imagens complexas (swimlanes com gradientes, texto pequeno em shapes coloridos), o Tesseract ainda luta mesmo com DPI 450.

#### 3. EasyOCR desabilitado no script
`run_ocr4_superocr.py` não usa EasyOCR por travar no Windows (DataLoader `pin_memory` em processo não-interativo). Quem rodar o script perde o melhor engine para imagens coloridas. Só funciona no notebook Jupyter.

#### 4. ESRGAN desabilitado
Dois modelos PyTorch simultâneos (EasyOCR + ESRGAN) causam segfault no Windows. O upscale cai para LANCZOS 3×, que é bom mas não chega perto da qualidade do ESRGAN para texto degradado.

#### 5. RegionOCR só em imagens
Para PPTX o pipeline usa `native_text` direto (100% preciso), o que é correto. Mas para PDFs escaneados (sem camada de texto) o RegionOCR não é ativado — eles caem no fluxo de OCR global sem enriquecimento por nó.

#### 6. Sem ground truth para imagens
O comparador mede WER/CER quando existe `native_text` (PPTX/PDF com texto nativo). Para imagens, não há ground truth — a `acuracia%` fica vazia. A qualidade real das imagens só pode ser avaliada manualmente ou com anotação humana.

#### 7. Detecção de conectores é fraca
Conectores (setas, linhas de fluxo) são os elementos mais difíceis de detectar. O docflow os detecta por heurística visual, mas perde muitos em diagramas complexos. O manifesto frequentemente tem `total_connectors = 0` mesmo em fluxogramas densos.

#### 8. Sem rastreabilidade texto → nó em PDFs escaneados
Para imagens o RegionOCR mapeia texto → nó. Para PDFs escaneados, o pipeline faz OCR global e tenta associar spans a nós por sobreposição de bbox, mas a precisão dessa associação não é medida.

---

## Melhorias planejadas

### Curto prazo (próximas iterações)

**[1] Ground truth automático para imagens**
Gerar anotações via LLM (GPT-4o Vision ou Claude) nas imagens de teste para ter referência de WER/CER real, não só para PPTX.

**[2] RegionOCR para PDFs escaneados**
Ativar o pipeline de enriquecimento por nó também para PDFs sem camada de texto, usando as coordenadas detectadas pelo docflow.

**[3] Confiança por nó no manifesto**
Adicionar `ocr_confidence` por nó (não só média global) para que o agente de reconstrução saiba quais elementos precisam de revisão humana.

**[4] Fallback de detecção de nós sem docflow**
Implementar detector de contornos simples (OpenCV `findContours` + filtro por área/proporção) como fallback quando docflow não detectar nós suficientes.

**[5] Fix EasyOCR no script**
Resolver o hang usando `multiprocessing` com `start_method='spawn'` isolado para carregar o modelo EasyOCR fora do processo principal.

### Médio prazo

**[6] ESRGAN em processo isolado**
Rodar ESRGAN em subprocess separado para evitar conflito de memória com EasyOCR. Cada modelo em seu próprio processo Python, comunicação via pipe.

**[7] Detecção de conectores por GNN**
Substituir a heurística de detecção de conectores por um modelo leve de grafos (Graph Neural Network) treinado em diagramas de fluxo, para recuperar setas e linhas com muito mais precisão.

**[8] Manifesto v3.0 — coordenadas normalizadas + semântica**
Adicionar coordenadas normalizadas (0–1) além de pixels, tipo semântico inferido (`start_event`, `end_event`, `subprocess`, `gateway_exclusive`) e direção do fluxo (topo→baixo, esquerda→direita).

**[9] API REST**
Expor o pipeline como endpoint HTTP para integração com outros sistemas. Input: arquivo binário. Output: `replication_manifest.json` + métricas.

**[10] Benchmark em dataset público**
Validar o pipeline em datasets de fluxogramas públicos (FlowchartQA, DiagramNet) para ter números comparáveis com a literatura e identificar onde o pipeline quebra fora dos casos de teste internos.

### Longo prazo — visão de produto

**[11] Agente de reconstrução end-to-end**
Usar o `replication_manifest.json` como contexto para um agente que reconstrói o documento diretamente em draw.io XML, Mermaid, ou BPMN 2.0 — fechando o ciclo visão → estrutura → diagrama editável.

**[12] Fine-tuning de OCR para documentos corporativos**
Treinar um modelo Tesseract custom (`.traineddata`) ou fine-tunar EasyOCR em amostras de diagramas corporativos brasileiros — o vocabulário é limitado e previsível (nomes de processos, departamentos, verbos de ação).

**[13] Detecção de mudanças entre versões**
Dado dois manifestos do mesmo documento em versões diferentes, detectar automaticamente o que mudou: nós adicionados/removidos, textos alterados, conectores novos. Útil para rastrear evolução de processos.

---

## Stack

```
Python 3.10
Tesseract OCR 5.x          (PSM 3/6/7/8/11)
EasyOCR 1.7+               (lazy init — notebook only)
OpenCV 4.x                 (threshold, denoise, contours)
scikit-image               (Sauvola float32)
Pillow                     (renderer PIL DPI 450)
python-pptx                (extração native XML)
pdfplumber + PyMuPDF       (extração PDF)
docflow                    (detecção estrutural)
jiwer                      (WER/CER)
rapidfuzz                  (fuzzy + token_set_ratio)
plotly                     (dashboard interativo)
reportlab                  (exportação PDF)
```

---

## Uso rápido

```python
# Notebook — processar pasta
resultados = backtest.run('minha_pasta/')

# Ver métricas
df = comparator.compare_all(resultados)
comparator.print_summary(df)
comparator.dashboard(df)

# Arquivo individual
r = backtest._process_one(Path('doc.pptx'), Path('ocr4_output/'))
```

```bash
# Script (sem EasyOCR)
python run_ocr4_superocr.py
```

---

*SuperOCR v4 — pipeline desenvolvido como parte do projeto de extração OCR para agentes de IA.*
