#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Testes do benchmark Whisper v1: metricas, ruido, monitor de recursos, matriz e harness.

Nao usam GPU nem baixam modelos: o modelo e substituido por um falso injetado.
A sintese SAPI so e exercitada quando ha voz local (teste pulado caso contrario)."""

import json
import platform
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import benchmark_whisper_v1 as bw


class _Seg:
    def __init__(self, texto):
        self.text = texto


class _ModeloFalso:
    """Devolve sempre a mesma transcricao; conta chamadas (aquecimento + repeticoes)."""

    def __init__(self, texto):
        self.texto, self.chamadas = texto, 0

    def transcribe(self, wav, language=None, **params):
        self.chamadas += 1
        return iter([_Seg(self.texto)]), None


class _MonitorFalso:
    def iniciar(self):
        return self

    def parar(self):
        return dict(vram_base_mib=1000.0, vram_pico_abs_mib=3500.0, vram_pico_delta_mib=2500.0, ram_pico_mib=900.0)


def _OCIOSA():
    return dict(cpu_pct=3.0, gpu_pct=1.0, vram_usada_mib=1500.0)


def _wav_tmp(segundos=8.0):
    d = tempfile.mkdtemp()
    p = Path(d) / "x.wav"
    t = np.arange(int(bw.SR * segundos)) / bw.SR
    sf.write(str(p), (0.3 * np.sin(2 * np.pi * 220 * t)).astype("float32"), bw.SR)
    return p


class TestMetricas(unittest.TestCase):
    def test_normalizar_ignora_caixa_e_pontuacao(self):
        self.assertEqual(bw.normalizar("Olá, Mundo! quinta-feira."), "olá mundo quinta feira")

    def test_wer_cer_zero_para_texto_identico_apos_normalizar(self):
        r = bw.calcular_wer_cer("O gato subiu.", "o GATO subiu")
        self.assertEqual((r["wer"], r["cer"], r["n_palavras_ref"]), (0.0, 0.0, 3))

    def test_wer_uma_substituicao_em_quatro_palavras(self):
        r = bw.calcular_wer_cer("um dois tres quatro", "um dois cinco quatro")
        self.assertAlmostEqual(r["wer"], 0.25)
        self.assertGreater(r["cer"], 0.0)

    def test_hipotese_vazia_e_erro_total_nao_zero(self):
        r = bw.calcular_wer_cer("um dois tres", "   ")
        self.assertEqual((r["wer"], r["cer"]), (1.0, 1.0))

    def test_referencia_vazia_levanta_erro(self):
        with self.assertRaises(ValueError):
            bw.calcular_wer_cer(" . ", "algo")


class TestRuido(unittest.TestCase):
    def test_snr_atingido_dentro_de_meio_db(self):
        t = np.arange(bw.SR * 4) / bw.SR
        x = (0.2 * np.sin(2 * np.pi * 300 * t)).astype("float32")
        y = bw.adicionar_ruido(x, 10.0)
        self.assertAlmostEqual(bw.snr_medido_db(x, y), 10.0, delta=0.5)

    def test_ruido_e_deterministico_com_mesma_semente(self):
        x = np.linspace(-0.2, 0.2, 4000, dtype="float32")
        np.testing.assert_array_equal(bw.adicionar_ruido(x, 5.0, semente=1), bw.adicionar_ruido(x, 5.0, semente=1))
        self.assertFalse(np.array_equal(bw.adicionar_ruido(x, 5.0, semente=1), bw.adicionar_ruido(x, 5.0, semente=2)))

    def test_sinal_sem_energia_levanta_erro(self):
        with self.assertRaises(ValueError):
            bw.adicionar_ruido(np.zeros(100), 10.0)


class TestMonitor(unittest.TestCase):
    def test_pico_e_delta_sobre_linha_de_base(self):
        vals = iter([1000.0, 1200.0, 3400.0, 2000.0, 2000.0])
        m = bw.MonitorRecursos(amostra_vram=lambda: next(vals), amostra_ram=lambda: 500.0)
        m.vram_base = 1000.0
        for _ in range(4):
            m._amostrar()
        self.assertEqual(m.vram_pico, 3400.0)
        self.assertEqual(m.ram_pico, 500.0)

    def test_sem_nvml_nao_inventa_vram(self):
        m = bw.MonitorRecursos(intervalo=0.01, amostra_vram=lambda: None, amostra_ram=lambda: 100.0)
        m.iniciar()
        r = m.parar()
        self.assertIsNone(r["vram_pico_delta_mib"])
        self.assertEqual(r["ram_pico_mib"], 100.0)


class TestMatriz(unittest.TestCase):
    def test_int8_float16_so_no_large_v3(self):
        mat = bw.montar_matriz(["small", "medium", "large-v3"], ["cuda", "cpu"])
        self.assertIn(("large-v3", "cuda", "int8_float16"), mat)
        self.assertNotIn(("small", "cuda", "int8_float16"), mat)
        self.assertNotIn(("medium", "cuda", "int8_float16"), mat)
        self.assertIn(("small", "cpu", "int8"), mat)
        self.assertNotIn(("small", "cpu", "float16"), mat)


class TestHarness(unittest.TestCase):
    def test_medir_config_calcula_rtf_wer_e_conta_aquecimento(self):
        wav = _wav_tmp(8.0)
        falso = _ModeloFalso("o gato subiu no telhado")
        linha = bw.medir_config("small", "cuda", "float16", wav, "O gato subiu no telhado.", repeticoes=3,
                                fabrica=lambda m, d, c: falso, monitor_cls=_MonitorFalso, condicao="limpo", carga=_OCIOSA)
        self.assertEqual(linha["status"], "OK")
        self.assertEqual(falso.chamadas, 1 + 3)  # aquecimento + repeticoes
        self.assertEqual(linha["wer"], 0.0)
        self.assertAlmostEqual(linha["duracao_audio_s"], 8.0, places=1)
        self.assertAlmostEqual(linha["rtf"], linha["latencia_media_s"] / linha["duracao_audio_s"], places=2)
        self.assertEqual(linha["vram_pico_delta_mib"], 2500.0)
        self.assertEqual(linha["condicao"], "limpo")

    def test_cpu_nao_reporta_vram(self):
        wav = _wav_tmp(6.0)
        linha = bw.medir_config("small", "cpu", "int8", wav, "um dois", repeticoes=1,
                                fabrica=lambda m, d, c: _ModeloFalso("um dois"), monitor_cls=_MonitorFalso, carga=_OCIOSA)
        self.assertIsNone(linha["vram_pico_delta_mib"])
        self.assertIsNone(linha["vram_pico_abs_mib"])

    def test_falha_do_modelo_vira_erro_sem_numeros_inventados(self):
        wav = _wav_tmp(6.0)

        def fabrica(m, d, c):
            raise RuntimeError("CUDA out of memory")
        linha = bw.medir_config("large-v3", "cuda", "float16", wav, "um dois", fabrica=fabrica,
                                monitor_cls=_MonitorFalso, carga=_OCIOSA)
        self.assertEqual(linha["status"], "ERRO")
        self.assertIn("CUDA out of memory", linha["erro"])
        self.assertNotIn("wer", linha)
        self.assertNotIn("rtf", linha)

    def test_hipotese_errada_aumenta_wer(self):
        wav = _wav_tmp(6.0)
        linha = bw.medir_config("small", "cuda", "float16", wav, "um dois tres quatro", repeticoes=1,
                                fabrica=lambda m, d, c: _ModeloFalso("um dois cinco quatro"),
                                monitor_cls=_MonitorFalso, carga=_OCIOSA)
        self.assertAlmostEqual(linha["wer"], 0.25)


class TestCargaExterna(unittest.TestCase):
    def test_limites_por_dispositivo(self):
        self.assertFalse(bw.carga_alta(_OCIOSA(), "cuda"))
        self.assertTrue(bw.carga_alta(dict(cpu_pct=60.0, gpu_pct=0.0, vram_usada_mib=1000.0), "cpu"))
        self.assertTrue(bw.carga_alta(dict(cpu_pct=5.0, gpu_pct=100.0, vram_usada_mib=1000.0), "cuda"))
        self.assertTrue(bw.carga_alta(dict(cpu_pct=5.0, gpu_pct=0.0, vram_usada_mib=7900.0), "cuda"))

    def test_gpu_ocupada_nao_invalida_medicao_em_cpu(self):
        self.assertFalse(bw.carga_alta(dict(cpu_pct=5.0, gpu_pct=100.0, vram_usada_mib=7900.0), "cpu"))

    def test_sem_medida_nao_presume_carga(self):
        self.assertFalse(bw.carga_alta(dict(cpu_pct=None, gpu_pct=None, vram_usada_mib=None), "cuda"))

    def test_linha_registra_carga_e_marca_quando_alta(self):
        wav = _wav_tmp(6.0)
        ocupada = lambda: dict(cpu_pct=80.0, gpu_pct=99.0, vram_usada_mib=7800.0)  # noqa: E731
        linha = bw.medir_config("small", "cuda", "float16", wav, "um dois", repeticoes=1,
                                fabrica=lambda m, d, c: _ModeloFalso("um dois"), monitor_cls=_MonitorFalso,
                                carga=ocupada)
        self.assertTrue(linha["carga_externa_alta"])
        self.assertEqual((linha["carga_cpu_pct"], linha["carga_gpu_pct"]), (80.0, 99.0))
        ok = bw.medir_config("small", "cuda", "float16", wav, "um dois", repeticoes=1,
                             fabrica=lambda m, d, c: _ModeloFalso("um dois"), monitor_cls=_MonitorFalso, carga=_OCIOSA)
        self.assertFalse(ok["carga_externa_alta"])

    def test_esperar_ociosa_retorna_quando_estabiliza(self):
        leituras = iter([dict(cpu_pct=90.0, gpu_pct=0.0, vram_usada_mib=1000.0), _OCIOSA(), _OCIOSA()])
        dormidas = []
        self.assertTrue(bw.esperar_ociosa("cpu", 60, carga=lambda: next(leituras), dormir=dormidas.append))
        self.assertEqual(len(dormidas), 2)

    def test_esperar_ociosa_desiste_no_timeout(self):
        busy = lambda: dict(cpu_pct=99.0, gpu_pct=99.0, vram_usada_mib=7900.0)  # noqa: E731
        self.assertFalse(bw.esperar_ociosa("cuda", 0, carga=busy, dormir=lambda s: None))

    def test_relatorio_destaca_linhas_com_carga_alta(self):
        linhas = [dict(modelo="small", device="cuda", compute_type="float16", condicao="limpo", status="OK",
                       rtf=0.1, wer=0.0, cer=0.0, latencia_media_s=9.0, carga_modelo_s=2.0,
                       vram_pico_delta_mib=900.0, ram_pico_mib=1000.0, carga_cpu_pct=70.0, carga_gpu_pct=99.0,
                       carga_externa_alta=True)]
        self.assertIn("⚠ alta", bw.tabela_markdown(linhas))


class TestRelatorio(unittest.TestCase):
    def _linhas(self):
        base = dict(device="cuda", compute_type="float16", condicao="limpo", duracao_audio_s=60.0, repeticoes=2,
                    status="OK", erro=None, carga_modelo_s=3.0, latencia_media_s=4.0, latencia_min_s=3.9,
                    rtf=0.0667, wer=0.05, cer=0.02, n_palavras_ref=150, vram_base_mib=1000.0,
                    vram_pico_abs_mib=3000.0, vram_pico_delta_mib=2000.0, ram_pico_mib=800.0, hipotese="x")
        return [dict(base, modelo="small"),
                dict(base, modelo="large-v3", status="ERRO", erro="CUDA OOM", rtf=None, wer=None)]

    def test_grava_json_csv_sem_hipotese_e_relatorio_lista_erro(self):
        meta = dict(data="2026-10-21T00:00:00", faster_whisper="1.2.1", ctranslate2="4.7.1", gpu="GPU", vram_total_mib=8192,
                    driver="1", nucleos=6, voz_tts="Maria", palavras_roteiro=150, repeticoes_gpu=2, repeticoes_cpu=1,
                    params_transcricao=bw.PARAMS_TRANSCRICAO)
        with tempfile.TemporaryDirectory() as d:
            pasta = bw.gravar_resultados(self._linhas(), meta, d)
            dados = json.loads((pasta / "resultados.json").read_text(encoding="utf-8"))
            self.assertNotIn("hipotese", dados["linhas"][0])
            self.assertTrue((pasta / "hipoteses.json").exists())
            self.assertEqual(len((pasta / "resultados.csv").read_text(encoding="utf-8").splitlines()), 3)
            bw.gerar_relatorio_md(self._linhas(), meta, pasta / "RELATORIO.md")
            md = (pasta / "RELATORIO.md").read_text(encoding="utf-8")
            self.assertIn("CUDA OOM", md)
            self.assertIn("Configurações que falharam", md)
            self.assertIsNotNone(bw.gerar_grafico(self._linhas(), pasta / "g.png"))
            self.assertTrue((pasta / "g.png").stat().st_size > 1000)


@unittest.skipUnless(platform.system() == "Windows", "SAPI so existe no Windows")
class TestSintese(unittest.TestCase):
    def test_roteiro_versionado_existe_e_tem_palavras(self):
        txt = bw.ROTEIRO.read_text(encoding="utf-8")
        self.assertGreater(len(bw.normalizar(txt).split()), 100)

    def test_sapi_gera_wav_16k_mono(self):
        with tempfile.TemporaryDirectory() as d:
            try:
                p = bw.sintetizar_sapi("Teste de síntese de voz.", Path(d) / "t.wav")
            except RuntimeError as e:  # voz ausente nesta maquina
                self.skipTest(str(e))
            info = sf.info(str(p))
            self.assertEqual((info.samplerate, info.channels), (16000, 1))
            self.assertGreater(info.duration, 0.5)


if __name__ == "__main__":
    unittest.main()
