#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Testes do compressor de video v1: planejamento (sem FFmpeg) e compressao real de um video sintetico curto.
Usam so encoders de CPU (h264) para rodar em qualquer maquina com FFmpeg."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import compressor_video_v1 as cv

INFO_1080 = dict(caminho="x.mp4", nome="x.mp4", tamanho_bytes=100_000_000, duracao_s=100.0, largura=1920,
                 altura=1080, fps=30.0, codec_video="h264", codec_audio="aac", audio_kbps=192, bitrate_total_kbps=8000)


class TestPlanejamento(unittest.TestCase):
    def test_alvo_calcula_bitrate_descontando_audio(self):
        p = cv.planejar(INFO_1080, modo="alvo", alvo_mb=50)
        # 50 MB * 8 / 100 s = 4000 kbps total, 97% = 3880, menos 128 de audio
        self.assertEqual(p["video_kbps"], 3752)
        self.assertEqual(p["controle"], "bitrate")
        self.assertIsNone(p["altura_saida"])  # 3,75 Mbps sustenta 1080p em H.264

    def test_alvo_pequeno_desce_resolucao_automaticamente(self):
        p = cv.planejar(INFO_1080, modo="alvo", alvo_mb=12)
        self.assertIn(p["altura_saida"], (720, 540, 480))

    def test_alvo_impossivel_explica(self):
        with self.assertRaises(ValueError):
            cv.planejar(INFO_1080, modo="alvo", alvo_mb=1)

    def test_alvo_maior_que_original_nao_infla_bitrate(self):
        p = cv.planejar(INFO_1080, modo="alvo", alvo_mb=500)
        self.assertEqual(p["video_kbps"], p["teto_kbps"])  # 8000 kbps total - 192 de audio do original
        self.assertEqual(p["teto_kbps"], 7808)
        self.assertTrue(p["avisos"])

    def test_percentual(self):
        p = cv.planejar(INFO_1080, modo="percentual", percentual=25)
        self.assertEqual(p["alvo_bytes"], 25_000_000)
        with self.assertRaises(ValueError):
            cv.planejar(INFO_1080, modo="percentual", percentual=120)

    def test_presets_usam_crf_resolucao_e_audio_proprios(self):
        pequeno = cv.planejar(INFO_1080, modo="preset", preset="pequeno")
        grande = cv.planejar(INFO_1080, modo="preset", preset="grande")
        self.assertEqual((pequeno["crf"], pequeno["altura_saida"], pequeno["audio_kbps"]), (30, 720, 96))
        self.assertEqual((grande["crf"], grande["altura_saida"], grande["audio_kbps"]), (21, None, 192))

    def test_nunca_aumenta_resolucao_nem_fps(self):
        p = cv.planejar(INFO_1080, modo="crf", crf=23, altura=2160, fps=60)
        self.assertIsNone(p["altura_saida"])
        self.assertIsNone(p["fps_saida"])

    def test_crf_convertido_por_codec(self):
        self.assertEqual(cv._qualidade("h264", 23), 23)
        self.assertEqual(cv._qualidade("h265", 23), 27)
        self.assertGreater(cv._qualidade("av1", 23), 23)

    def test_sem_audio_libera_bitrate_para_video(self):
        com = cv.planejar(INFO_1080, modo="alvo", alvo_mb=50)
        sem = cv.planejar(INFO_1080, modo="alvo", alvo_mb=50, audio="sem_audio")
        self.assertEqual(sem["video_kbps"] - com["video_kbps"], 128)

    def test_opcoes_invalidas(self):
        for kw in (dict(codec="xvid"), dict(velocidade="turbo"), dict(container="avi"), dict(audio="mp3")):
            with self.assertRaises(ValueError):
                cv.planejar(INFO_1080, modo="alvo", alvo_mb=50, **kw)

    def test_comando_dois_passos_h264(self):
        info = dict(INFO_1080, caminho="C:/v.mp4")
        p = cv.planejar(info, modo="alvo", alvo_mb=50)
        c1 = cv._comando(info, p, "saida.mp4", passo=1)
        c2 = cv._comando(info, p, "saida.mp4", passo=2)
        self.assertIn("-an", c1)
        self.assertEqual(c1[-3:], ["-f", "null", "-"])
        self.assertIn("-pass", c2)
        self.assertEqual(c2[-1], "saida.mp4")


@unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg ausente")
class TestCompressaoReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="test_compressor_"))
        cls.video = cls.tmp / "sintetico.mp4"
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=6",
                        "-f", "lavfi", "-i", "sine=frequency=440:duration=6",
                        "-c:v", "libx264", "-crf", "8", "-preset", "ultrafast", "-c:a", "aac", "-b:a", "192k",
                        "-shortest", str(cls.video)], check=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_analisar(self):
        i = cv.analisar(self.video)
        self.assertEqual((i["largura"], i["altura"]), (1280, 720))
        self.assertAlmostEqual(i["duracao_s"], 6, delta=0.2)
        self.assertEqual(i["codec_audio"], "aac")

    def test_alvo_fica_abaixo_do_limite(self):
        alvo = round(self.video.stat().st_size / cv.MB * 0.3, 2)
        r = cv.comprimir(self.video, modo="alvo", alvo_mb=alvo, velocidade="rapida", pasta_saida=self.tmp / "out")
        self.assertTrue(r["dentro_do_alvo"], r)
        self.assertLessEqual(Path(r["saida"]).stat().st_size, alvo * cv.MB)

    def test_preset_pequeno_reduz_e_nao_sobrescreve(self):
        a = cv.comprimir(self.video, modo="preset", preset="pequeno", velocidade="rapida",
                         pasta_saida=self.tmp / "out", medir_qualidade=True)
        b = cv.comprimir(self.video, modo="preset", preset="pequeno", velocidade="rapida", pasta_saida=self.tmp / "out")
        self.assertLess(a["tamanho_mb"], a["tamanho_original_mb"])
        self.assertNotEqual(a["saida"], b["saida"])
        self.assertTrue(b["saida"].endswith("_v2.mp4"))
        self.assertIsNotNone(a["ssim"])

    def test_executar_comparar_gera_todos(self):
        res = cv.executar(self.video, modo="comparar", velocidade="rapida", pasta_saida=self.tmp / "cmp")
        self.assertEqual([r["rotulo"] for r in res], ["pequeno", "medio", "grande"])
        self.assertLess(res[0]["tamanho_mb"], res[2]["tamanho_mb"])

    def test_alvo_acima_do_original_nao_cresce(self):
        r = cv.comprimir(self.video, modo="alvo", alvo_mb=500, velocidade="rapida", pasta_saida=self.tmp / "out")
        self.assertLessEqual(r["tamanho_mb"], r["tamanho_original_mb"] * 1.1)
        self.assertEqual(len(r["tentativas"]), 1)


if __name__ == "__main__":
    unittest.main()
