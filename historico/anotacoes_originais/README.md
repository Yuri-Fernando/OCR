# 🔍 Extrator OCR Profissional para PDFs Digitalizados

Este projeto oferece uma solução robusta e automatizada para a extração de texto em documentos PDF digitalizados (scans), como formulários de pesquisa, questionários e artigos acadêmicos. Utilizando o motor **Tesseract OCR** e pré-processamento de imagem com **OpenCV**, o sistema garante um alto nível de assertividade mesmo em documentos com ruídos ou fundos complexos.

## 🚀 Destaques do Projeto

*   **Configuração Automágica**: O código detecta se você possui o Tesseract e o Poppler instalados. Caso contrário, ele baixa e configura as dependências automaticamente para você (focado em Windows).
*   **Tratamento de Imagem**: Aplica binarização e filtros com OpenCV para limpar o documento antes da leitura, aumentando a precisão da IA.
*   **Suporte a Português**: Baixa automaticamente os pacotes de idioma (`por.traineddata`) necessários para o reconhecimento de caracteres em português.
*   **Saída Versátil**: Gera um arquivo `.txt` limpo e também oferece suporte para formatação em **LaTeX**, ideal para apêndices de teses e dissertações.

## 🛠️ Tecnologias Utilizadas

*   **Python 3**
*   **PyTesseract** (Interface para o Google Tesseract OCR)
*   **OpenCV** (Processamento de imagem)
*   **pdf2image** (Conversão de PDF para imagens via Poppler)
*   **NumPy** (Manipulação de matrizes de pixels)

## 📋 Como Usar

1.  **Clone o Repositório**:
    ```bash
    git clone https://github.com/Dubbern/OCR.git
    cd OCR
    ```

2.  **Abra o Notebook**:
    Inicie o Jupyter Notebook ou abra o arquivo `Extrator_OCR_Profissional.ipynb` no VS Code ou Google Colab.

3.  **Coloque seu PDF**:
    Adicione o arquivo PDF que deseja extrair na pasta raiz do projeto. No notebook, altere a variável `ARQUIVO_ENTRADA` para o nome do seu arquivo.

4.  **Execute as Células**:
    As células de instalação e configuração farão o trabalho pesado por você. Basta rodar tudo!

## 📂 Estrutura do Repositório

*   `Extrator_OCR_Profissional.ipynb`: O "cérebro" do projeto.
*   `Form_Google.pdf`: Exemplo de documento para teste.
*   `saida_ocr.txt`: Resultado final da extração em texto simples.
*   `apendice_questionario_completo.tex`: Exemplo de saída formatada em LaTeX.
*   `tesseract_installer.exe`: Instalador do motor OCR (baixado automaticamente).
*   `poppler_bin/`: Binários para renderização de PDFs.
*   `tessdata/`: Dados de treinamento de idiomas.

## ⚠️ Observação para Usuários Windows

O script foi desenhado para ser o mais independente possível. Se ele abrir uma janela de instalação do Tesseract, basta seguir o "Next > Next > Finish". O código esperará você concluir para continuar a execução.

---
Desenvolvido para facilitar a vida de pesquisadores e automatizar workflows de dados. 📄✨