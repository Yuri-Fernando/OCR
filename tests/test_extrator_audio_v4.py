#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Testes do extrator de audio v4: DSP (sinal sintetico), heuristicas de confianca e exportacao.
Nao usam GPU nem baixam modelos."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import extrator_audio_v4 as ex


def _seg(ini, fim, texto, conf=0.9, suspeito=False):
    return dict(inicio=ini, fim=fim, texto=texto, confianca=conf, avg_logprob=-0.3, no_speech_prob=0.01,
                compression_ratio=1.2, suspeito=suspeito, palavras=[])


class TestHeuristicas(unittest.TestCase):
    def test_repetitivo_detecta_laco(self):
        self.assertTrue(ex._repetitivo("oi oi oi oi oi oi"))
        self.assertTrue(ex._repetitivo("vou lá e vou lá e vou lá e vou lá"))

    def test_repetitivo_detecta_caixa_alta(self):
        self.assertTrue(ex._repetitivo("A CIDADE NO BRASIL"))

    def test_repetitivo_aceita_fala_normal(self):
        self.assertFalse(ex._repetitivo("nós temos uma oportunidade de 24 bilhões"))
        self.assertFalse(ex._repetitivo("Sim."))
        self.assertFalse(ex._repetitivo("DRP e CD"))

    def test_confianca_regiao_zera_alucinacao(self):
        boa = [_seg(0, 2, "fala normal aqui", 0.8)]
        ruim = [_seg(0, 2, "oi oi oi oi oi", 0.99)]
        self.assertGreater(ex._confianca_regiao(boa), ex._confianca_regiao(ruim))
        self.assertEqual(ex._confianca_regiao(ruim), 0.0)

    def test_avaliar_pondera_pela_duracao(self):
        segs = [_seg(0, 9, "a", 1.0), _seg(9, 10, "b", 0.0, suspeito=True)]
        m = ex.avaliar(segs, duracao=20)
        self.assertAlmostEqual(m["confianca_media"], 0.9)
        self.assertAlmostEqual(m["suspeito_pct"], 10.0)
        self.assertAlmostEqual(m["cobertura_pct"], 50.0)
        self.assertIsInstance(m["fala_s"], float)

    def test_avaliar_vazio(self):
        self.assertEqual(ex.avaliar([])["segmentos"], 0)

    def test_formatos_tempo(self):
        self.assertEqual(ex._hms(3725.5), "01:02:05,500")
        self.assertEqual(ex._hms(3725.5, "."), "01:02:05.500")
        self.assertEqual(ex._hms_curto(3725.5), "01:02:05")


class TestDSP(unittest.TestCase):
    """Sinal sintetico: ruido de 60 Hz + 'fala' (tom 500 Hz modulado) com pausas."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        sr = 16000
        t = np.arange(sr * 20) / sr
        rng = np.random.default_rng(0)
        ruido = 0.01 * rng.standard_normal(len(t)) + 0.02 * np.sin(2 * np.pi * 60 * t)
        fala = 0.3 * np.sin(2 * np.pi * 500 * t) * (np.sin(2 * np.pi * 0.25 * t) > 0)
        cls.wav = os.path.join(cls.tmp.name, "sintetico.wav")
        sf.write(cls.wav, (ruido + fala).astype("float32"), sr)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_metricas_sinal(self):
        m = ex.metricas_sinal(self.wav)
        self.assertAlmostEqual(m["duracao_s"], 20.0, places=1)
        self.assertGreater(m["snr_estimado_db"], 15)
        self.assertEqual(m["saturacao_pct"], 0.0)
        self.assertLess(m["pico_dbfs"], 0)

    def test_espectro_identifica_tom_de_rede_no_piso(self):
        _, _, _, bandas, tons = ex.espectro_piso_vs_fala(self.wav)
        self.assertTrue(any(abs(t - 60) <= 4 for t in tons), tons)
        banda_fala = next(b for b in bandas if b["banda"] == "300-1000 Hz")
        self.assertGreater(banda_fala["margem_db"], 20)

    def test_preparar_audio_aplica_passa_alta(self):
        wav = ex.preparar_audio(self.wav, "voz", pasta=self.tmp.name)
        self.assertTrue(os.path.exists(wav))
        self.assertEqual(ex.preparar_audio(self.wav, "voz", pasta=self.tmp.name), wav)  # reaproveita
        f, p_bruto, _, _, _ = ex.espectro_piso_vs_fala(self.wav)
        _, p_trat, _, _, _ = ex.espectro_piso_vs_fala(wav)
        i60 = np.argmin(np.abs(f - 60))
        i500 = np.argmin(np.abs(f - 500))
        # 60 Hz deve cair mais que 500 Hz em relacao ao original
        self.assertGreater((p_bruto[i60] - p_trat[i60]) - (p_bruto[i500] - p_trat[i500]), 6)

    def test_tratamento_invalido(self):
        with self.assertRaises(ValueError):
            ex.preparar_audio(self.wav, "inexistente", pasta=self.tmp.name)

    def test_diagnostico_recomenda_passa_alta(self):
        d = ex.diagnosticar_sinal(self.wav, pasta=self.tmp.name)
        self.assertIn("metricas", d)
        self.assertEqual(d["tratamento_recomendado"], "voz")


class TestExportacao(unittest.TestCase):
    def test_exporta_sem_sobrescrever(self):
        res = dict(arquivo="x.wav", modelo="large-v3", modo="preciso", idioma="pt", duracao_audio_s=10.0,
                   tempo_proc_s=1.0, velocidade_x=10.0,
                   segmentos=[_seg(0.5, 2.0, "primeira frase"), _seg(5.0, 6.0, "ruido", 0.3, suspeito=True)])
        res["metricas"] = ex.avaliar(res["segmentos"], 10.0)
        with tempfile.TemporaryDirectory() as d:
            a1 = ex.exportar(dict(res), d, "aud")
            a2 = ex.exportar(dict(res), d, "aud")
            self.assertNotEqual(a1["txt_tempo"], a2["txt_tempo"])
            for k in ("txt_tempo", "txt", "srt", "vtt", "json"):
                self.assertTrue(os.path.exists(a1[k]), k)
            txt = open(a1["txt_tempo"], encoding="utf-8").read()
            self.assertIn("[00:00:00] primeira frase", txt)
            self.assertIn("[?] ruido", txt)
            self.assertIn("[trecho inaudível]", open(a1["txt"], encoding="utf-8").read())
            self.assertIn("00:00:00,500 --> 00:00:02,000", open(a1["srt"], encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()
