# Diretório de Histórico e Preservação de Versões (SSD Archive)

## Política de Preservação e Versionamento Estrito

> **REGRA FUNDAMENTAL DO PROJETO:**
> **NUNCA DELETAR NADA.** Todos os arquivos funcionais, notebooks criados e scripts consolidados são imutáveis.
> Qualquer nova evolução, refatoração ou experimentação é criada como **novo arquivo/versão** (`_v2`, `_v3`, `_v4`...).
> Sempre que um arquivo for aposentado, alterado ou arquivado, um snapshot deve ser mantido neste diretório `historico/`.

---

## Estrutura deste Arquivo de Histórico

```text
historico/
├── README.md                           ← Esta política de governança
├── snapshots/                          ← Backups históricos de versões de notebooks/scripts
│   ├── v1_audio_original/              ← Notebook v1 original (openai-whisper)
│   ├── v2_audio_faster_whisper/        ← Notebook v2 (faster-whisper)
│   ├── v3_ocr_pipeline_original/       ← OCR3 original
│   ├── v4_superocr_original/           ← OCR4 original
│   └── v5_document_intelligence/       ← OCR5 original
└── changelogs_antigos/                 ← Registros e anotações históricas arquivadas
```

---

## Mapeamento de Gerações do Repositório

| Geração | Domínio | Arquivo Principal | Motor Tecnológico | Status |
|---|---|---|---|---|
| **v1** | Transcrição | `Extrator_Audio_Profissional.ipynb` | `openai-whisper` (Python puro) | Preservado (Referência) |
| **v2** | Transcrição | `Extrator_Audio_Profissional_v2.ipynb` | `faster-whisper` (CTranslate2) | Ativo |
| **v3** | Transcrição + Vídeo Web | `Extrator_Audio_Video_Internet_v3.ipynb` | `faster-whisper` Batched + `yt-dlp` + Silero VAD + Cache | **Atual (Recomendado)** |
| **v3** | Documentos | `OCR3_Pipeline_Profissional.ipynb` | Tesseract + `docflow.py` | Preservado |
| **v4** | Documentos | `OCR4_SuperOCR_Profissional.ipynb` | RegionOCR + EasyOCR + DPI 450 | Preservado |
| **v5** | Documentos | `OCR5_DocumentIntelligence_Profissional.ipynb` | NodeDetector CV + ConnectorDetector Hough | Preservado |
| **v5.2** | Documentos | `OCR5_DocumentIntelligence_Profissional_v2.ipynb` | `from_node`/`to_node` + Ground Truth + ThreadPool | Ativo |
| **v6 / v3 Modern** | Document Intelligence | `Docling_DocumentIntelligence_v3.ipynb` | IBM Docling v2 + DocLayNet + TableFormer + CV Graph | **Atual (Recomendado)** |

---

*Mantido automaticamente pelo sistema de governança do projeto.*
