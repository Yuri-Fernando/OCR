# OCR — Document Intelligence e Transcrição Local

Pipeline multimodal em Python para transformar documentos, diagramas, áudio e vídeo em conteúdo estruturado, pesquisável e reutilizável por automações e agentes de IA.

![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![Status](https://img.shields.io/badge/status-P%26D-f59e0b)
![Processing](https://img.shields.io/badge/processing-local-16a34a)
![Tests](https://img.shields.io/badge/tests-6%20passing-16a34a)

> Projeto de pesquisa e desenvolvimento. Os pipelines funcionam localmente e preservam os arquivos de entrada, mas ainda não constituem um serviço de produção com instalação reproduzível e suporte a todos os layouts.

## O problema

Documentos digitalizados, fluxogramas, reuniões e vídeos normalmente chegam como arquivos sem estrutura diretamente aproveitável. Extrair apenas texto não preserva relações visuais, hierarquia, ordem de leitura, timestamps ou conexões entre etapas de um processo.

Este projeto pesquisa uma camada local de Document Intelligence capaz de:

- extrair texto, layout, tabelas, nós e conectores de documentos;
- converter fluxogramas em manifestos JSON e diagramas editáveis;
- transcrever áudio, vídeo e mídias web com timestamps;
- rotear arquivos automaticamente para o pipeline adequado;
- manter fila, histórico e deduplicação por hash sem depender de uma API externa.

## Origem e evolução

O repositório começou como um notebook de OCR com Tesseract e evoluiu em gerações preservadas lado a lado:

1. **OCR3:** pipeline base e reconstrução visual com `docflow`.
2. **OCR4:** OCR por região, DPI elevado e fusão Tesseract + EasyOCR.
3. **OCR5:** detecção de nós e conectores, semântica BPMN e manifesto JSON v3.
4. **Docling v3:** layout profundo, tabelas e chunking semântico para RAG.
5. **Central Cognitiva v3:** entrada única para documentos, mídia local e links web.
6. **Diagram Exporter v3:** saída editável em Mermaid, draw.io e BPMN 2.0.

As decisões e marcos permanecem documentados em [CHANGELOG.md](CHANGELOG.md), [HISTORICO.md](HISTORICO.md), [PAINEL_MESTRE.md](PAINEL_MESTRE.md) e [ROADMAP.md](ROADMAP.md).

## Arquitetura

```text
                     central_entrada/
                            │
                            ▼
              ┌──────────────────────────┐
              │ Central Cognitiva v3     │
              │ tipo + SHA-256 + SQLite  │
              └─────────────┬────────────┘
                            │
          ┌─────────────────┼─────────────────┐
          ▼                 ▼                 ▼
   PDF/DOCX/PPTX       Áudio/Vídeo       URL de mídia
   Imagem/diagrama        local             web
          │                 │                 │
          ▼                 └────────┬────────┘
   Docling + OCR5                   ▼
   layout/tabelas/grafo      faster-whisper
          │                  yt-dlp + FFmpeg
          ▼                         │
   manifesto JSON                   ▼
          │              TXT/SRT/VTT/JSON/XLSX/HTML
          ▼
 Mermaid / draw.io / BPMN
```

A orquestração usa apenas caminhos locais. A central monitora uma pasta, aguarda a cópia terminar, identifica o tipo do arquivo, registra o job em SQLite e evita reprocessar conteúdo já concluído com o mesmo SHA-256.

## Módulos principais

| Módulo | Responsabilidade | Entradas | Saídas |
|---|---|---|---|
| `scripts/central_cognitiva_v3.py` | Folder watcher, roteamento, fila e auditoria | documentos, mídia e arquivos com URL | saídas por categoria + SQLite |
| `scripts/docling_pipeline_v3.py` | Document AI com layout, tabelas e chunks | PDF, DOCX, PPTX e imagens | Markdown, JSON e artefatos Docling |
| `scripts/extrator_multimodal_v3.py` | Transcrição local e ingestão web | áudio, vídeo ou URL | TXT, SRT, VTT, JSON, XLSX e HTML |
| `scripts/manifest_to_diagram.py` | Reconstrução editável de processos | `replication_manifest.json` | Mermaid, Markdown, draw.io e BPMN 2.0 |
| `scripts/docflow.py` | Extração e renderização visual sem LLM | imagem, PPTX e DOCX | JSON, PPTX, DOCX, SVG e PNG |
| `notebooks/` | Pesquisa reproduzível por geração | documentos e mídia | análises e artefatos experimentais |
| `tests/test_v3_components.py` | Testes locais dos componentes v3 | manifestos e arquivos temporários | validação unitária e de integração leve |

## Capacidades

### Document Intelligence

- Tesseract com modos PSM especializados e EasyOCR;
- pré-processamento com OpenCV, Otsu, Sauvola, Canny, Hough e morfologia;
- IBM Docling, DocLayNet e TableFormer para layout e tabelas;
- detecção de nós, conectores, fases e relações `from_node`/`to_node`;
- classificação semântica preliminar de elementos BPMN;
- manifesto JSON com posição, dimensão, cor, texto e confiança;
- métricas WER/CER e suporte a ground truth manual.

### Áudio, vídeo e web

- `faster-whisper` com CTranslate2, processamento em lote e VAD;
- execução em CPU ou aceleração NVIDIA CUDA quando disponível;
- arquivos locais e URLs aceitas pelo `yt-dlp`;
- timestamps por segmento/palavra e legendas SRT/VTT;
- cache SQLite para evitar transcrições repetidas;
- relatório HTML com player sincronizado.

### Diagramas editáveis

- Mermaid (`.mmd` e Markdown);
- draw.io/diagrams.net (`.drawio` nativo);
- BPMN 2.0 (`.bpmn` com informações gráficas);
- preservação de coordenadas, dimensões, cores e conexões presentes no manifesto.

## Estrutura do repositório

```text
OCR/
├── notebooks/
│   ├── OCR Document/       # OCR3, OCR4, OCR5, Docling e DocContext
│   └── OCR Audio/          # Whisper original, faster-whisper e multimodal v3
├── scripts/                # CLIs, orquestração e geradores
├── tests/                  # testes locais dos componentes v3
├── historico/              # snapshots e anotações preservadas
├── ffmpeg_bin/             # FFmpeg local usado pelo fluxo Windows
├── poppler_bin/            # Poppler local usado pelo fluxo Windows
├── CHANGELOG.md
├── HISTORICO.md
├── PAINEL_MESTRE.md
└── ROADMAP.md
```

Dados pessoais, entradas, bancos SQLite, caches e saídas de processamento são excluídos pelo `.gitignore`.

## Início rápido

### 1. Clone

```powershell
git clone https://github.com/Yuri-Fernando/OCR.git
Set-Location OCR
```

O projeto foi desenvolvido com **Python 3.10 no Windows**. As dependências variam por pipeline e ainda não há um lockfile único; os notebooks mantêm suas células de preparação de ambiente.

### 2. Exporte um manifesto para formatos editáveis

Este caminho usa somente a biblioteca padrão do Python:

```powershell
py -3.10 scripts/manifest_to_diagram.py caminho/replication_manifest.json `
  --saida saida_diagramas `
  --nome processo_reconstruido
```

### 3. Execute a central uma vez

Coloque os arquivos em `central_entrada/` e execute:

```powershell
py -3.10 scripts/central_cognitiva_v3.py `
  --watch-dir central_entrada `
  --out-dir central_saida `
  --run-once
```

Para manter o monitoramento ativo, retire `--run-once`. O pacote `watchdog` habilita eventos em tempo real; sem ele, a central usa polling. Use `--force` apenas quando quiser ignorar a deduplicação por hash.

### 4. Use os CLIs especializados

```powershell
# Documento
py -3.10 scripts/docling_pipeline_v3.py documento.pdf --saida saida_docling

# Áudio, vídeo ou URL
py -3.10 scripts/extrator_multimodal_v3.py entrada.mp4 `
  --modelo medium `
  --saida saida_transcricao
```

Docling, OCR, transcrição e ingestão web exigem suas dependências opcionais, modelos e binários. A primeira execução pode baixar modelos; URLs dependem da rede e das regras da plataforma de origem.

### 5. Explore os notebooks

- Documentos gerais: `notebooks/OCR Document/Docling_DocumentIntelligence_v3.ipynb`
- Fluxogramas BPMN: `notebooks/OCR Document/OCR5_DocumentIntelligence_Profissional_v2.ipynb`
- Áudio, vídeo e web: `notebooks/OCR Audio/Extrator_Audio_Video_Internet_v3.ipynb`
- Áudio local: `notebooks/OCR Audio/Extrator_Audio_Profissional_v2.ipynb`

## Validação local

Executado em Windows com Python 3.10:

```powershell
py -3.10 -m py_compile `
  scripts/central_cognitiva_v3.py `
  scripts/manifest_to_diagram.py `
  tests/test_v3_components.py

py -3.10 -m unittest discover -s tests -v
```

Resultado atual: **6 testes aprovados**. A suíte cobre:

- geração Mermaid;
- XML draw.io válido;
- XML BPMN válido;
- escrita dos quatro formatos de exportação;
- CRUD e estatísticas da fila SQLite;
- classificação de documentos, mídia e URLs.

Esta validação não executa modelos Docling/Whisper, não baixa pesos, não acessa mídias web e não mede desempenho de GPU.

## Limitações conhecidas

- não existe ainda `requirements.txt`, `pyproject.toml` ou lockfile consolidado;
- os notebooks preservam gerações históricas e podem exigir ambientes diferentes;
- OCR varia com resolução, ruído, idioma e complexidade do layout;
- conectores curvos, sobrepostos ou com múltiplos cotovelos ainda desafiam a heurística Hough;
- a classificação BPMN usa regras e vocabulário limitado, não um classificador treinado;
- formatos exportados refletem a qualidade do manifesto de entrada;
- aceleração CUDA, desempenho informado nos experimentos e ingestão web dependem de hardware, drivers, modelos e rede;
- a central é uma automação local de P&D, sem autenticação, API, isolamento de jobs ou garantias de serviço.

## Roadmap

Prioridades atuais:

- consolidar dependências e instalação reproduzível;
- ampliar os testes de integração com fixtures públicas;
- adicionar benchmark público para OCR, layout e diagramas;
- melhorar conectores e classificação semântica;
- comparar WhisperX e Distil-Whisper;
- detectar diferenças entre versões de manifestos;
- evoluir a reconstrução ponta a ponta preservando fidelidade visual.

O backlog completo, com justificativas e itens descartados, está em [ROADMAP.md](ROADMAP.md).

## Versionamento por geração

Notebooks e scripts funcionais não são sobrescritos durante mudanças arquiteturais. Novas gerações recebem sufixos como `_v2` e `_v3`; o Git preserva o histórico fino, enquanto os arquivos preservam experimentos reproduzíveis lado a lado.

## Autor

**Yuri Fernando Dubbern**

AI/ML Engineering · Computer Vision · Document Intelligence · Automation · Research Engineering

[GitHub](https://github.com/Yuri-Fernando) · [LinkedIn](https://www.linkedin.com/in/yuri-fernando-dubbern-6a3923184/) · [Lattes](http://lattes.cnpq.br/7151392692642166) · [Linktree](https://linktr.ee/yuri.f.dubbern)
