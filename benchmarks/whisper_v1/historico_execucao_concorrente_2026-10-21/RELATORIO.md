# Benchmark Whisper v1 — resultados medidos

Executado em 2026-10-21T14:06:28 · faster-whisper 1.2.1 · ctranslate2 4.7.1 · NVIDIA GeForce RTX 3060 Ti (8192 MiB, driver 617.42) · CPU 6 núcleos.

## Como ler (limites honestos)

- **Áudio sintético** (voz SAPI local `Microsoft Maria Desktop`) com roteiro de 187 palavras. WER/CER aqui comparam os modelos entre si numa fala limpa e regular; **não** representam fala espontânea de reunião.
- **RTF** = latência média / duração do áudio (RTF < 1 é mais rápido que tempo real). GPU: 2 repetição(ões) medida(s) após aquecimento; CPU: 1.
- **VRAM pico Δ** é o pico do dispositivo menos a linha de base antes de carregar o modelo (NVML no Windows não separa por processo); inclui o crescimento de cache durante a inferência.
- Parâmetros iguais para todos os modelos: {"beam_size": 5, "temperature": 0.0, "condition_on_previous_text": false, "vad_filter": false, "word_timestamps": false}.
- `int8_float16` só foi medido em `large-v3`; CPU usa `int8`.

## Tabela

| Modelo | Disp. | Compute | Condição | WER | CER | RTF | Latência média (s) | Carga (s) | VRAM pico Δ (MiB) | RAM pico (MiB) | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| small | cuda | float16 | limpo | 0.032 | 0.019 | 0.129 | 12.11 | 52.64 | 929.00 | 1153.00 | OK |
| small | cuda | float16 | ruido_10db | 0.048 | 0.021 | 0.149 | 14.00 | 13.38 | 793.00 | 1528.00 | OK |
| medium | cuda | float16 | limpo | 0.021 | 0.013 | 0.304 | 28.58 | 45.68 | 2419.00 | 2523.00 | OK |
| medium | cuda | float16 | ruido_10db | 0.043 | 0.029 | 0.224 | 21.05 | 39.84 | 1971.00 | 2525.00 | OK |
| large-v3 | cuda | float16 | limpo | 0.021 | 0.016 | 0.336 | 31.57 | 85.68 | 4414.00 | 4011.00 | OK |
| large-v3 | cuda | float16 | ruido_10db | 0.032 | 0.026 | 0.252 | 23.68 | 55.64 | 4128.00 | 4014.00 | OK |
| large-v3 | cuda | int8_float16 | limpo | 0.021 | 0.016 | 0.264 | 24.84 | 69.43 | 2543.00 | 4307.00 | OK |
| large-v3 | cuda | int8_float16 | ruido_10db | 0.027 | 0.022 | 0.269 | 25.27 | 92.06 | 2471.00 | 4341.00 | OK |
| small | cpu | int8 | limpo | 0.032 | 0.019 | 0.726 | 68.31 | 13.67 | — | 1738.00 | OK |
| medium | cpu | int8 | limpo | 0.032 | 0.021 | 1.224 | 115.10 | 28.32 | — | 2804.00 | OK |
| large-v3 | cpu | int8 | limpo | 0.021 | 0.016 | 2.320 | 218.23 | 44.50 | — | 4361.00 | OK |

## Leitura rápida (derivada dos números acima)

- Menor RTF: small cuda/float16 (0.129, condição limpo).

![gráfico](benchmark_whisper_v1.png)
