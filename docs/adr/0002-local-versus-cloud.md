# ADR 0002 — Processamento local por padrão; nuvem só por decisão explícita

- **Status:** aceito (2026-10-20)
- **Contexto:** o `PAINEL_MESTRE.md` define "Processamento 100% Local & Seguro". A auditoria (A-13) confirmou
  que nenhum script atual envia conteúdo a APIs de LLM, mas o pacote `ocr_core` passa a ser consumido por
  outros projetos, alguns dos quais podem usar LLMs remotos sobre o texto extraído.

## Decisão

1. `ocr_core` **não faz nenhuma chamada de rede**. Todo processamento (PyMuPDF, Tesseract, Docling) roda na
   máquina. O contrato registra isso em `provenance.processing_location = "local"` (valor constante no schema).
2. Modelos que o Docling baixa no primeiro uso são *download de pesos*, não envio de dados; ficam no cache local.
3. Enviar conteúdo extraído a um serviço remoto (ex.: LLM em nuvem) é responsabilidade do consumidor e exige,
   no consumidor:
   - opt-in explícito por conjunto de dados (padrão: desligado);
   - classificação do documento (público / interno / confidencial) antes do envio;
   - minimização/anonimização do trecho enviado e log do que saiu (hash, tamanho, destino, data);
   - nunca afirmar "100% local" quando a opção remota estiver habilitada.
4. Ingestão de mídia web (yt-dlp) continua sendo *entrada* de dados públicos; não altera esta política.

## Consequências

- (+) o repositório permanece fiel ao princípio local-first e auditável.
- (+) a fronteira fica explícita: quem quiser nuvem precisa implementar os controles do item 3.
- (−) recursos que dependem de modelos remotos ficam fora deste pacote.
