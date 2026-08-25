import os
import sys
import shutil
import subprocess
import time

# Configura a saída do console para evitar erros de encoding no Windows
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

def configurar_ffmpeg_local():
    print("[-] Configurando motor de audio FFmpeg...")
    try:
        import imageio_ffmpeg
        
        # Cria a pasta local ffmpeg_bin se não existir
        bin_dir = os.path.join(os.getcwd(), "ffmpeg_bin")
        if not os.path.exists(bin_dir):
            os.makedirs(bin_dir)

        local_ffmpeg = os.path.join(bin_dir, "ffmpeg.exe")
        if not os.path.exists(local_ffmpeg):
            ffmpeg_origem = imageio_ffmpeg.get_ffmpeg_exe()
            print("[-] Copiando executavel FFmpeg do pacote local para ffmpeg_bin...")
            shutil.copy2(ffmpeg_origem, local_ffmpeg)
            
        # Adiciona a pasta binaria ao início do PATH do Windows
        if bin_dir not in os.environ["PATH"]:
            os.environ["PATH"] = bin_dir + os.pathsep + os.environ["PATH"]
            
        # Tenta também injetar no pydub se ele estiver importado
        try:
            import pydub
            pydub.AudioSegment.converter = local_ffmpeg
        except Exception:
            pass
            
        print(f"[OK] FFmpeg configurado localmente em: '{local_ffmpeg}'")
    except Exception as e:
        print(f"[!] Erro ao configurar FFmpeg local: {e}")

def instalar_dependencias():
    print("[-] Verificando dependencias do Python...")
    requisitos = ["faster_whisper", "imageio_ffmpeg", "pydub", "pandas", "openpyxl", "torch", "tqdm"]
    pacotes_para_instalar = []

    for req in requisitos:
        nome_pip = req
        if req == "faster_whisper":
            nome_pip = "faster-whisper"
        elif req == "imageio_ffmpeg":
            nome_pip = "imageio-ffmpeg"
            
        try:
            __import__(req)
        except ImportError:
            pacotes_para_instalar.append(nome_pip)
            
    if pacotes_para_instalar:
        print(f"[-] Instalando pacotes ausentes: {pacotes_para_instalar}...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q"] + pacotes_para_instalar)
            print("[OK] Todas as dependencias foram instaladas com sucesso!")
            # Configura o FFmpeg agora que foi instalado
            configurar_ffmpeg_local()
        except Exception as e:
            print(f"[ERRO] Falha ao instalar dependencias: {e}")
            sys.exit(1)
    else:
        print("[OK] Todas as dependencias ja estao instaladas!")
        # Configura o FFmpeg com as dependências já existentes
        configurar_ffmpeg_local()

# Executa a instalação de dependências e configuração de FFmpeg
instalar_dependencias()

import torch
from faster_whisper import WhisperModel
import pandas as pd

def format_seconds_to_srt(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    milliseconds = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"

def format_seconds_to_vtt(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    milliseconds = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{milliseconds:03d}"

def format_time_readable(seconds):
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"

def main():
    print("\n" + "="*70)
    print(" >>> INICIANDO PROCESSAMENTO DE AUDIO VIA MAQUINA <<<")
    print("="*70 + "\n")
    
    # Configura o hardware
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda":
        nome_gpu = torch.cuda.get_device_name(0)
        print(f"[OK] Executando com aceleracao por GPU (CUDA): {nome_gpu}")
    else:
        print("[AVISO] Executando na CPU (processador principal).")
        
    # Definindo arquivos
    audio_path = os.path.join("tessdata", "26-05-2026 14.59.m4a")
    pasta_saida = "saida_transcricao"
    modelo_whisper = "tiny"
    idioma_alvo = "pt"
    
    if not os.path.exists(audio_path):
        print(f"\n[ERRO] Nao encontrei o arquivo de audio no caminho: '{audio_path}'")
        print("Por favor, certifique-se de que o arquivo de audio esta na pasta 'tessdata' com o nome exato.")
        return
        
    if not os.path.exists(pasta_saida):
        os.makedirs(pasta_saida)
        
    t_inicio = time.time()

    # Carregando modelo (faster-whisper / CTranslate2 — ~3-10x mais rapido que openai-whisper)
    # float16 na GPU, int8 na CPU: ambos mais rapidos que float32 com perda de qualidade minima
    compute_type = "float16" if device == "cuda" else "int8"
    print(f"\n[-] Carregando o motor faster-whisper '{modelo_whisper}' ({compute_type})...")
    print("    (Se for a primeira execucao, o download automatico pode demorar alguns minutos)")
    model = WhisperModel(modelo_whisper, device=device, compute_type=compute_type)
    print(f"[OK] Motor faster-whisper '{modelo_whisper}' pronto para uso!")

    # Processamento
    print(f"\n[!] Transcrevendo audio: '{audio_path}'")
    print("    Isso pode demorar dependendo da duracao do audio e capacidade do hardware...")

    try:
        segments_gen, info = model.transcribe(
            audio_path, language=idioma_alvo,
            beam_size=5,       # 1 = mais rapido/menos preciso | 5 = balanceado
            vad_filter=True,   # pula silencio automaticamente
        )
        segments = list(segments_gen)  # materializa o generator
    except Exception as e:
        print(f"\n[ERRO FATAL] Ocorreu uma falha durante o processamento do audio: {e}")
        return

    t_fim = time.time()
    tempo_total = t_fim - t_inicio

    texto_completo = " ".join(s.text.strip() for s in segments)
    nome_base = os.path.splitext(os.path.basename(audio_path))[0]
    
    # Geração dos arquivos de saída
    txt_path = os.path.join(pasta_saida, f"{nome_base}_transcricao.txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(texto_completo.strip())
        
    srt_path = os.path.join(pasta_saida, f"{nome_base}_legendas.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for idx, seg in enumerate(segments, 1):
            start = format_seconds_to_srt(seg.start)
            end = format_seconds_to_srt(seg.end)
            f.write(f"{idx}\n{start} --> {end}\n{seg.text.strip()}\n\n")

    vtt_path = os.path.join(pasta_saida, f"{nome_base}_legendas.vtt")
    with open(vtt_path, "w", encoding="utf-8") as f:
        f.write("WEBVTT\n\n")
        for idx, seg in enumerate(segments, 1):
            start = format_seconds_to_vtt(seg.start)
            end = format_seconds_to_vtt(seg.end)
            f.write(f"{idx}\n{start} --> {end}\n{seg.text.strip()}\n\n")

    excel_data = []
    for idx, seg in enumerate(segments, 1):
        duracao = seg.end - seg.start
        excel_data.append({
            "Segmento": idx,
            "Tempo Inicio": format_time_readable(seg.start),
            "Tempo Fim": format_time_readable(seg.end),
            "Duracao (s)": round(duracao, 2),
            "Texto Transcrito": seg.text.strip()
        })
        
    df = pd.DataFrame(excel_data)
    xlsx_path = os.path.join(pasta_saida, f"{nome_base}_analise.xlsx")
    df.to_excel(xlsx_path, index=False)
    
    # Relatório final
    print("\n" + "="*70)
    print(" >>> PROCESSO CONCLUIDO COM EXCELENCIA VIA MAQUINA <<<")
    print("="*70)
    print(f"[+] Audio Original:      {audio_path}")
    print(f"[+] Idioma Transcrito:   {info.language.upper() if info.language else idioma_alvo}")
    print(f"[+] Duracao do Processo: {tempo_total:.2f} segundos")
    print(f"\n📁 Arquivos de saida gerados com sucesso na pasta '{pasta_saida}':")
    print(f"  1. 📄 Texto Simples:   '{os.path.basename(txt_path)}'")
    print(f"  2. 🎬 Legendas SRT:    '{os.path.basename(srt_path)}'")
    print(f"  3. 🌐 Legendas WebVTT: '{os.path.basename(vtt_path)}'")
    print(f"  4. 📊 Planilha Excel:   '{os.path.basename(xlsx_path)}'")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
