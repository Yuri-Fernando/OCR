# 🔍 Extrator OCR Profissional para PDFs Digitalizados

### OCR · Computer Vision · OpenCV · Tesseract · Document Intelligence · Research Automation

## Status

🟡 **Em desenvolvimento — Projeto de Pesquisa / P&D**

Projeto em desenvolvimento voltado à **automação da extração de texto de documentos PDF digitalizados**, com foco em documentos acadêmicos, formulários, questionários e materiais de pesquisa.

A solução combina **Tesseract OCR, OpenCV, processamento de imagens e conversão de PDF para imagem** para criar um pipeline de OCR mais automatizado e adaptável a documentos digitalizados com diferentes níveis de ruído e qualidade.

O projeto faz parte de uma linha contínua de experimentação em **automação de workflows de pesquisa, processamento documental e inteligência aplicada a dados**.

> 🚧 **Em desenvolvimento:** novas funcionalidades, melhorias de precisão, automações e casos de uso estão sendo estudados. **Novas atualizações e evoluções serão publicadas em breve.**

---

# Sobre o Projeto

O objetivo do sistema é transformar documentos digitalizados em conteúdo textual estruturado, reduzindo o trabalho manual necessário para processar documentos que não possuem uma camada de texto diretamente pesquisável.

Fluxo principal:

```text
PDF Digitalizado
      ↓
Conversão para Imagem
      ↓
Pré-processamento
      ↓
OCR / Tesseract
      ↓
Pós-processamento
      ↓
Texto Extraído
      ↓
TXT / LaTeX
```

O pipeline foi pensado para automatizar o máximo possível da configuração e preparação do ambiente.

---

# Objetivo

Desenvolver uma ferramenta capaz de:

- Extrair texto de PDFs digitalizados;
- Automatizar a preparação do ambiente OCR;
- Aplicar pré-processamento de imagens;
- Melhorar a qualidade das imagens antes da leitura;
- Reconhecer documentos em português;
- Gerar saída em texto;
- Preparar conteúdo para utilização em documentos acadêmicos;
- Facilitar workflows de pesquisa e processamento documental.

---

# Funcionalidades

## Configuração Automatizada

O projeto verifica a presença dos componentes necessários para o processamento.

Entre eles:

- Tesseract;
- Poppler;
- Dados de idioma.

Quando necessário, o fluxo pode realizar a preparação das dependências automaticamente, com foco no ambiente Windows.

---

## Pré-processamento de Imagens

O pipeline utiliza **OpenCV** para tratar as páginas antes da aplicação do OCR.

São exploradas técnicas como:

- Binarização;
- Filtragem;
- Limpeza da imagem;
- Redução de ruído;
- Preparação do documento para reconhecimento.

```text
PDF
 ↓
Imagem original
 ↓
OpenCV
 ↓
Imagem processada
 ↓
Tesseract
```

---

# OCR com Tesseract

O reconhecimento de caracteres é realizado utilizando o **Tesseract OCR** através do `PyTesseract`.

O pipeline foi preparado para trabalhar com documentos em português utilizando:

```text
por.traineddata
```

O reconhecimento pode ser aplicado página a página após o processamento das imagens.

---

# Conversão de PDF

O projeto utiliza `pdf2image` para converter as páginas do PDF em imagens.

Fluxo:

```text
PDF
 ↓
Poppler
 ↓
PNG / Imagens
 ↓
OpenCV
 ↓
OCR
```

---

# Saídas

O projeto pode gerar diferentes formatos de saída.

### Texto

Arquivo:

```text
saida_ocr.txt
```

### LaTeX

O conteúdo extraído também pode ser estruturado em formato LaTeX, possibilitando utilização em:

- Teses;
- Dissertações;
- Apêndices;
- Questionários;
- Documentação acadêmica.

Exemplo:

```text
PDF
 ↓
OCR
 ↓
Texto
 ↓
Formatação
 ↓
LaTeX
```

---

# Tecnologias

| Categoria | Tecnologia |
|---|---|
| Linguagem | **Python 3** |
| OCR | **Tesseract OCR** |
| Interface OCR | **PyTesseract** |
| Computer Vision | **OpenCV** |
| PDF → Imagem | **pdf2image** |
| Renderização | **Poppler** |
| Computação Numérica | **NumPy** |
| Experimentação | **Jupyter Notebook** |
| Saída acadêmica | **LaTeX** |

---

# Arquitetura

```text
                    ┌──────────────────────┐
                    │   PDF Digitalizado   │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │  pdf2image / Poppler │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │       OpenCV         │
                    │ Image Preprocessing   │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │      Tesseract       │
                    │         OCR          │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │  Post-processing     │
                    └──────────┬───────────┘
                               │
                    ┌──────────┴───────────┐
                    ▼                      ▼
              ┌──────────┐          ┌────────────┐
              │   TXT    │          │   LaTeX    │
              └──────────┘          └────────────┘
```

---

# Estrutura do Repositório

```text
OCR/
│
├── Extrator_OCR_Profissional.ipynb
├── Form_Google.pdf
├── saida_ocr.txt
├── apendice_questionario_completo.tex
├── tesseract_installer.exe
├── poppler_bin/
├── tessdata/
└── README.md
```

### Principais arquivos

| Arquivo | Função |
|---|---|
| `Extrator_OCR_Profissional.ipynb` | Pipeline principal |
| `Form_Google.pdf` | Documento de exemplo |
| `saida_ocr.txt` | Exemplo de saída textual |
| `apendice_questionario_completo.tex` | Exemplo de saída em LaTeX |
| `tesseract_installer.exe` | Instalador utilizado na configuração |
| `poppler_bin/` | Componentes para processamento de PDF |
| `tessdata/` | Dados de idioma do OCR |

---

# Como Executar

## 1. Clonar o repositório

```bash
git clone https://github.com/Dubbern/OCR.git
cd OCR
```

## 2. Abrir o Notebook

Utilize:

- Jupyter Notebook;
- Jupyter Lab;
- VS Code;
- Google Colab, quando compatível com as dependências.

Arquivo principal:

```text
Extrator_OCR_Profissional.ipynb
```

## 3. Adicionar o PDF

Coloque o documento que deseja processar na pasta do projeto.

No notebook, configure:

```python
ARQUIVO_ENTRADA = "seu_documento.pdf"
```

## 4. Executar o Pipeline

Execute as células do notebook na ordem.

A etapa de configuração prepara as dependências necessárias e o pipeline realiza:

```text
Configuração
 ↓
PDF
 ↓
Imagens
 ↓
Pré-processamento
 ↓
OCR
 ↓
Saída
```

---

# Uso no Windows

O projeto possui foco especial em automação do ambiente Windows.

Quando necessário, o fluxo pode auxiliar na configuração do:

- Tesseract;
- Poppler;
- Idioma português.

Caso seja aberta uma janela de instalação do Tesseract, conclua a instalação para que o pipeline possa continuar.

---

# Casos de Uso

### Pesquisa Acadêmica

Extração de texto de artigos, questionários e documentos digitalizados.

### Teses e Dissertações

Conversão de anexos e documentos escaneados para conteúdo textual ou LaTeX.

### Document Intelligence

Transformação de documentos não estruturados em dados processáveis.

### Data Extraction

Automação da extração de conteúdo de formulários e documentos.

### Workflow de Pesquisa

Integração do OCR com pipelines maiores de análise documental.

---

# O que este projeto demonstra

- Desenvolvimento em Python;
- OCR;
- Tesseract;
- Computer Vision;
- OpenCV;
- Processamento de imagens;
- Processamento de PDFs;
- Automação de instalação/configuração;
- Extração de texto;
- Conversão PDF → imagem;
- Geração de arquivos estruturados;
- Automação de workflows de pesquisa;
- Document Intelligence;
- Integração entre múltiplas bibliotecas;
- Preparação de dados para processamento posterior.

---

# Pesquisa e Desenvolvimento

O projeto está sendo utilizado como base para experimentação em **processamento documental e automação de workflows de pesquisa**.

Entre as linhas de investigação estão:

```text
OCR
 ↓
Document Processing
 ↓
Text Extraction
 ↓
Structuring
 ↓
Data Pipeline
 ↓
Research Automation
```

A intenção é evoluir a solução para workflows capazes de processar documentos de forma mais automatizada e integrá-los a outras ferramentas de análise e IA.

---

# Limitações

- A qualidade do OCR depende da resolução e qualidade do documento;
- Ruídos, inclinação e fundos complexos podem afetar o reconhecimento;
- Documentos manuscritos podem exigir modelos ou técnicas específicas;
- Formatações complexas podem não ser preservadas integralmente;
- O projeto atualmente possui foco principal em documentos digitalizados convencionais;
- O comportamento da instalação automática depende do ambiente Windows.

---

# Melhorias Futuras

- Detecção automática de layout;
- OCR especializado por tipo de documento;
- Deskew automático;
- Detecção e remoção de ruído mais avançada;
- OCR de tabelas;
- Reconhecimento de formulários;
- Extração estruturada para JSON;
- Integração com LLMs;
- Classificação automática de documentos;
- RAG sobre documentos processados;
- Pipeline batch para múltiplos PDFs;
- Processamento paralelo;
- Interface web;
- API de OCR;
- Exportação para Markdown;
- Melhor geração de LaTeX;
- Avaliação automática da qualidade do OCR.

---

# Status Atual

🟡 **Em desenvolvimento — Pesquisa / P&D**

O projeto está em evolução contínua como uma ferramenta de **OCR e automação documental para workflows de pesquisa e processamento de dados**.

A implementação atual já contempla:

- ✅ Conversão de PDF para imagem;
- ✅ Pré-processamento com OpenCV;
- ✅ OCR com Tesseract;
- ✅ Suporte a português;
- ✅ Automação de configuração;
- ✅ Geração de TXT;
- ✅ Geração de LaTeX;
- ✅ Notebook executável;
- ✅ Estrutura preparada para novas extensões.

🚧 **Novas atualizações serão publicadas em breve**, incluindo melhorias no processamento, novas formas de saída e integrações com pipelines de IA e automação documental.

---

# Autor

**Yuri Fernando Dubbern**

AI/ML Engineer · Computer Vision · Document Intelligence · Automation · Research Engineering

[LinkedIn](https://www.linkedin.com/in/yuridubbern) · [GitHub](https://github.com/Yuri-Fernando) · [Lattes](http://lattes.cnpq.br/7151392692642166) · [Linktree](https://linktr.ee/yuri.f.dubbern)
