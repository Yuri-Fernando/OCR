# Benchmark Whisper v1 — resultados medidos

Executado em 2026-10-22T14:27:19 · faster-whisper 1.2.1 · ctranslate2 4.7.1 · NVIDIA GeForce RTX 3060 Ti (8192 MiB, driver 617.42) · CPU 6 núcleos.

## Como ler (limites honestos)

- **Áudio sintético** (voz SAPI local `Microsoft Maria Desktop`) com roteiro de 187 palavras. WER/CER aqui comparam os modelos entre si numa fala limpa e regular; **não** representam fala espontânea de reunião.
- **RTF** = latência média / duração do áudio (RTF < 1 é mais rápido que tempo real). GPU: 2 repetição(ões) medida(s) após aquecimento; CPU: 1.
- **VRAM pico Δ** é o pico do dispositivo menos a linha de base antes de carregar o modelo (NVML no Windows não separa por processo); inclui o crescimento de cache durante a inferência.
- Parâmetros iguais para todos os modelos: {"beam_size": 5, "temperature": 0.0, "condition_on_previous_text": false, "vad_filter": false, "word_timestamps": false}.
- `int8_float16` só foi medido em `large-v3`; CPU usa `int8`.
- **Carga externa:** antes de cada configuração mede-se CPU %, utilização de GPU % e VRAM usada. Acima de 25% de CPU, 15% de GPU ou 3000 MiB de VRAM em uso a linha recebe **⚠ alta** — outro trabalho competia pela máquina e o RTF/latência dessa linha **não deve ser usado para comparar modelos**. A medição é um instantâneo: carga que começa durante a execução não é detectada.

> ⚠ 11 de 11 linhas foram medidas com carga externa alta; refaça com `--esperar-ocioso` numa máquina ociosa antes de citar RTF/latência.

## Tabela

| Modelo | Disp. | Compute | Condição | WER | CER | RTF | Latência média (s) | Carga (s) | VRAM pico Δ (MiB) | RAM pico (MiB) | Carga externa antes (CPU%/GPU%) | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| small | cuda | float16 | limpo | 0.032 | 0.019 | 0.045 | 4.20 | 77.71 | 898.00 | 1122.00 | 55/100 ⚠ alta | OK |
| small | cuda | float16 | ruido_10db | 0.048 | 0.021 | 0.049 | 4.58 | 4.57 | 759.00 | 1526.00 | 84/12 ⚠ alta | OK |
| medium | cuda | float16 | limpo | 0.021 | 0.013 | 0.066 | 6.20 | 14.35 | 2152.00 | 2523.00 | 57/44 ⚠ alta | OK |
| medium | cuda | float16 | ruido_10db | 0.043 | 0.029 | 0.060 | 5.62 | 11.85 | 2156.00 | 2521.00 | 44/13 ⚠ alta | OK |
| large-v3 | cuda | float16 | limpo | 0.021 | 0.016 | 0.115 | 10.85 | 31.44 | 4101.00 | 4011.00 | 72/36 ⚠ alta | OK |
| large-v3 | cuda | float16 | ruido_10db | 0.032 | 0.026 | 0.102 | 9.64 | 28.60 | 4036.00 | 3354.00 | 50/9 ⚠ alta | OK |
| large-v3 | cuda | int8_float16 | limpo | 0.021 | 0.016 | 0.096 | 9.05 | 26.47 | 2248.00 | 3655.00 | 40/12 ⚠ alta | OK |
| large-v3 | cuda | int8_float16 | ruido_10db | 0.027 | 0.022 | 0.185 | 17.44 | 38.33 | 2288.00 | 3626.00 | 77/50 ⚠ alta | OK |
| small | cpu | int8 | limpo | 0.032 | 0.019 | 0.544 | 51.21 | 6.94 | — | 966.00 | 77/26 ⚠ alta | OK |
| medium | cpu | int8 | limpo | 0.032 | 0.021 | 2.202 | 207.13 | 36.65 | — | 1985.00 | 100/34 ⚠ alta | OK |
| large-v3 | cpu | int8 | limpo | 0.021 | 0.016 | 3.849 | 362.08 | 84.52 | — | 3630.00 | 100/41 ⚠ alta | OK |

## Leitura rápida (derivada dos números acima)

- Menor RTF: small cuda/float16 (0.045, condição limpo).

![gráfico](benchmark_whisper_v1.png)
