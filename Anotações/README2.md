# DocFlow

Pipeline local em Python para analisar, reconstruir e exportar fluxos visuais a partir de imagens, PPTX e DOCX.

## O que ele faz

- Lê imagens (`.png`, `.jpg`, `.jpeg`, `.bmp`, `.tiff`, `.webp`)
- Lê apresentações PowerPoint (`.pptx`)
- Lê documentos Word (`.docx`)
- Extrai estrutura visual e textual para um modelo intermediário em JSON
- Renderiza a reconstrução em `PNG` e `SVG`
- Exporta a reconstrução em `PPTX` e `DOCX`

## Arquivo principal

- [`docflow.py`](C:\Users\Yuri_\OneDrive\Documentos\New project\docflow.py)

## Testes

- [`tests/test_docflow.py`](C:\Users\Yuri_\OneDrive\Documentos\New project\tests\test_docflow.py)

## Como usar

### Analisar e gerar tudo

```powershell
C:\Users\Yuri_\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe docflow.py process "C:\caminho\arquivo.png"
```

### Analisar somente

```powershell
C:\Users\Yuri_\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe docflow.py analyze "C:\caminho\arquivo.pptx"
```

### Renderizar de um JSON salvo

```powershell
C:\Users\Yuri_\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe docflow.py render "C:\caminho\analysis.json"
```

### Exportar para PPTX

```powershell
C:\Users\Yuri_\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe docflow.py export-pptx "C:\caminho\analysis.json" --out "C:\saida\reconstructed.pptx"
```

### Exportar para DOCX

```powershell
C:\Users\Yuri_\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe docflow.py export-docx "C:\caminho\analysis.json" --out "C:\saida\reconstructed.docx"
```

## Saídas geradas

Quando você roda `process`, o script cria:

- `analysis.json`
- pasta `render/` com `page_001.png` e `page_001.svg`
- `reconstructed.pptx`
- `reconstructed.docx`

## Observações

- O pipeline é 100% local.
- OCR em imagem é plugável.
- Se não houver OCR instalado, a estrutura visual ainda pode ser extraída, mas o texto das imagens pode ficar vazio.
- Para `PPTX` e `DOCX`, o script também lê o conteúdo nativo do arquivo.

## Validação

Foi incluída uma suíte de testes de regressão em `tests/test_docflow.py` para:

- checar um fluxograma sintético;
- validar extração de `DOCX`;
- validar extração de `PPTX`;
- verificar que as exportações não corrompem os arquivos gerados.

