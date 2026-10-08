#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Testes do laboratorio v5 com sinais sinteticos (sinal limpo conhecido -> SNR real mensuravel).
Nao usam GPU; os metodos MATLAB/Octave/neurais sao cobertos pelo teste de fumaca do laboratorio."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import laboratorio_audio_v5 as lab

SR = lab.SR


def _snr(limpo, teste):
    n = min(len(limpo), len(teste))
    return 10 * np.log10(np.sum(limpo[:n] ** 2) / (np.sum((limpo[:n] - teste[:n]) ** 2) + 1e-12))


def _sintetico(seg=4.0, ruido=0.05, seed=0):
    t = np.arange(int(seg * SR)) / SR
    envelope = (np.sin(2 * np.pi * 1.5 * t) > 0).astype("float32")
    voz = 0.3 * (np.sin(2 * np.pi * 220 * t) + 0.5 * np.sin(2 * np.pi * 660 * t) + 0.25 * np.sin(2 * np.pi * 1320 * t))
    limpo = (voz * envelope).astype("float32")
    rng = np.random.default_rng(seed)
    return limpo, (limpo + ruido * rng.standard_normal(len(t))).astype("float32")


class TestDSPClassico(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.limpo, cls.ruidoso = _sintetico()
        cls.entrada = os.path.join(cls.tmp.name, "ruidoso.wav")
        sf.write(cls.entrada, cls.ruidoso, SR)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _aplicar(self, nome):
        saida = os.path.join(self.tmp.name, f"{nome}.wav")
        lab.METODOS[nome][2](self.entrada, saida)
        y = lab.ler(saida)
        self.assertEqual(len(y), len(self.ruidoso))
        return y

    def test_wiener_melhora_snr(self):
        antes = _snr(self.limpo, self.ruidoso)
        depois = _snr(self.limpo, self._aplicar("py_wiener_dd"))
        self.assertGreater(depois, antes + 3, (antes, depois))

    def test_wavelet_nao_piora(self):
        antes = _snr(self.limpo, self.ruidoso)
        depois = _snr(self.limpo, self._aplicar("py_wavelet_bayes"))
        self.assertGreater(depois, antes - 0.5, (antes, depois))

    def test_ola_identidade_reconstroi(self):
        x = self.ruidoso
        y = lab._ola(x, SR, 0.5, lambda s: s)
        self.assertLess(np.max(np.abs(x - y)), 1e-4)

    def test_freq_central(self):
        t = np.arange(SR) / SR
        self.assertAlmostEqual(lab._freq_central(np.sin(2 * np.pi * 500 * t), SR), 500, delta=5)

    def test_emd_reconstroi_faixa_da_voz(self):
        antes = _snr(self.limpo, self.ruidoso)
        depois = _snr(self.limpo, self._aplicar("py_emd"))
        self.assertGreater(depois, antes - 3, (antes, depois))

    def test_metodo_combinado(self):
        lab.METODOS["py_wiener_dd+voz"] = lab.metodo_combinado("py_wiener_dd")
        try:
            y = self._aplicar("py_wiener_dd+voz")
            self.assertGreater(np.sqrt(np.mean(y ** 2)), 0)
        finally:
            del lab.METODOS["py_wiener_dd+voz"]


class TestAvaliacao(unittest.TestCase):
    def test_normalizar_texto(self):
        self.assertEqual(lab._normalizar_texto("[?] Olá, mundo!  [trecho inaudível] Fim."), "olá mundo fim")

    def test_ranking_ganho_vs_bruto(self):
        res = {}
        for trecho, base in (("a", 0.6), ("b", 0.8)):
            for metodo, cat, delta in (("nenhum", "base", 0.0), ("x", "neural", 0.05), ("y", "python_dsp", -0.1)):
                res[f"{trecho}|{metodo}"] = dict(trecho=trecho, metodo=metodo, categoria=cat,
                                                confianca_media=base + delta, suspeito_pct=1.0, palavras=100,
                                                tempo_tratamento_s=1.0)
        rk = lab.ranking(res)
        self.assertEqual(rk.iloc[0]["metodo"], "x")
        self.assertAlmostEqual(float(rk.set_index("metodo").loc["y", "ganho_vs_controle"]), -0.1, places=3)

    def test_registro_tem_todas_as_familias(self):
        cats = {c for c, _, _ in lab.METODOS.values()}
        self.assertTrue({"base", "python_dsp", "matlab", "octave", "neural"} <= cats)
        self.assertTrue(all(callable(f) for _, _, f in lab.METODOS.values()))

    def test_caminhos_api_registrados(self):
        self.assertTrue(any("HF_TOKEN" in c["variavel"] for c in lab.CAMINHOS_API))
        self.assertGreaterEqual(len(lab.CAMINHOS_API), 6)


@unittest.skipUnless(os.path.exists(lab.OCTAVE_CLI), "Octave nao instalado")
class TestOctave(unittest.TestCase):
    def test_octave_wiener_melhora_snr(self):
        limpo, ruidoso = _sintetico(seg=2.0)
        with tempfile.TemporaryDirectory() as d:
            e, s = os.path.join(d, "in.wav"), os.path.join(d, "out.wav")
            sf.write(e, ruidoso, SR)
            lab.METODOS["octave_wiener"][2](e, s)
            y = lab.ler(s)
            self.assertGreater(_snr(limpo, y), _snr(limpo, ruidoso) + 3)


if __name__ == "__main__":
    unittest.main()
