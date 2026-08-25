# OCR — Document Intelligence & Transcrição

Conjunto de pipelines locais em Python para extração estruturada de documentos (PDFs escaneados,
fluxogramas, apresentações PPTX, DOCX) e transcrição de áudio, evoluindo de OCR simples para
**Document AI / Intelligent Document Processing** — a saída não é só texto, é um manifesto JSON
estruturado (posição, forma, cor, hierarquia, relações) pronto para um agente de IA reconstruir o
documento em qualquer ferramenta.

> Histórico completo de mudanças: [`HISTORICO.md`](HISTORICO.md).
> O que já foi melhorado, o que está no backlog e o que foi deliberadamente descartado (e por quê):
> [`ROADMAP.md`](ROADMAP.md).

## Estrutura do repositório

```
notebooks/
  OCR Document/
    OCR3_Pipeline_Profissional.ipynb        — pipeline base (Tesseract + docflow)
    OCR4_SuperOCR_Profissional.ipynb         — DPI 450, RegionOCR, EasyOCR, manifesto v2.0
    OCR5_DocumentIntelligence_Profissional.ipynb  — NodeDetector CV, ConnectorDetector (Hough),
                                                     SemanticTyper BPMN, manifesto v3.0 [versão atual]
    DocContextEngine.ipynb                   — engenharia de contexto sobre documentos processados
  OCR Audio/
    Extrator_Audio_Profissional.ipynb        — transcrição (faster-whisper), extração de áudio de
                                                vídeo, exportação multi-formato (.txt/.srt/.vtt/.xlsx)
scripts/
  gerar_ocr5_notebook.py     — GERADOR do notebook OCR5 (edite aqui, não o .ipynb — veja abaixo)
  extrator_audio.py          — versão CLI do extrator de áudio
  docflow.py                 — pipeline local (sem LLM) de imagem/PPTX/DOCX → JSON → render/export
  run_ocr3_backtest.py / run_ocr4_superocr.py — versões CLI dos pipelines de documento
  gerar_*.py                 — geradores de apresentações/fluxogramas/organogramas para o projeto RG2
Anotações/
  *.md, *.txt                — anotações originais de decisão técnica; fonte primária do ROADMAP.md
ffmpeg_bin/, poppler_bin/, tessdata/  — binários e dados de idioma usados pelos pipelines
```

**`Pessoas/`, `tessdata (processados)/` e `saida_transcricao/` não fazem parte do repositório git**
(`.gitignore`) — são dados pessoais/de terceiros e saídas geradas localmente, não código-fonte.

## Por que um script gera o notebook OCR5

`OCR5_DocumentIntelligence_Profissional.ipynb` é escrito programaticamente por
`scripts/gerar_ocr5_notebook.py` — isso permite revisar e versionar as células como código Python
normal (diff legível, sem o ruído de JSON de notebook) em vez de editar o `.ipynb` à mão. Para alterar
o notebook OCR5: edite o gerador e rode

```bash
python "scripts/gerar_ocr5_notebook.py"
```

a partir de `notebooks/OCR Document/` — ele reescreve o `.ipynb` no diretório atual.

## O que este projeto faz

| Abordagem | O que produz |
|---|---|
| OCR puro | Texto bruto sem estrutura |
| OCR + layout | Texto com posição aproximada |
| **Este pipeline (OCR5)** | Grafo estruturado: nós com tipo/posição/cor/texto + conectores com origem e destino |

Tecnologias: Tesseract OCR (PSM 3/6/7/8/11), EasyOCR, OpenCV (contornos, Hough, Canny), scikit-image
(Sauvola), Pillow (renderer PIL DPI 450), python-pptx/pdfplumber/PyMuPDF, `docflow` (análise
estrutural), `faster-whisper` (transcrição), jiwer/rapidfuzz (métricas WER/CER), plotly (dashboard).

## Como usar

```python
# Notebook OCR5 — processar uma pasta
resultados = backtest.run('minha_pasta/')
df = comparator.compare_all(resultados, ground_truth=GROUND_TRUTH)
comparator.print_summary(df)
comparator.dashboard(df)
```

```python
# Notebook de Áudio — transcrever com faster-whisper
# (defina MODELO_WHISPER, IDIOMA_ALVO, PASTA_SAIDA nas células de configuração)
```

## Estado atual e limitações honestas

Este é um pipeline de **pesquisa e prototipagem**, não um sistema de produção: tempo de processamento
de minutos por documento grande, sem API/interface além do notebook, dependência de casos bem
comportados. Os detalhes completos — o que funciona bem, o que não funciona, e a análise crítica
versão a versão — estão em `Anotações/README_OCR5.md` e `Anotações/readmeocr4.md`. O plano de evolução
está em [`ROADMAP.md`](ROADMAP.md).

---
*Desenvolvido como pipeline local de Document AI e transcrição para agentes de IA.*
