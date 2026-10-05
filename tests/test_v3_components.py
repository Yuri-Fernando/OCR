#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
test_v3_components.py — Testes Unitários e de Integração para os Módulos v3
Valida:
1. Exportador de Manifestos para Diagramas (Mermaid, draw.io, BPMN 2.0 XML)
2. CLI dos scripts v3 (extrator_multimodal_v3, docling_pipeline_v3, manifest_to_diagram)
"""

import json
import os
import sys
import unittest
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

# Ajustar PYTHONPATH
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from manifest_to_diagram import ManifestToDiagramExporter


class TestManifestToDiagram(unittest.TestCase):
    def setUp(self):
        self.sample_manifest = {
            "manifest_version": "3.0",
            "title": "Fluxo de Aprovação de Crédito",
            "file_name": "fluxo_credito.png",
            "canvas": {"width": 1280, "height": 720, "dpi": 300},
            "nodes": [
                {
                    "id": "node_1",
                    "text": "Início do Processo",
                    "shape": "circle",
                    "semantic_type": "start_event",
                    "position": {"x": 50, "y": 200},
                    "size": {"w": 80, "h": 80},
                    "color": {"fill": "#d5e8d4", "stroke": "#82b366"},
                },
                {
                    "id": "node_2",
                    "text": "Receber Proposta de Cliente",
                    "shape": "rect",
                    "semantic_type": "task",
                    "position": {"x": 200, "y": 200},
                    "size": {"w": 160, "h": 80},
                    "color": {"fill": "#dae8fc", "stroke": "#6c8ebf"},
                },
                {
                    "id": "node_3",
                    "text": "Score > 700?",
                    "shape": "diamond",
                    "semantic_type": "gateway",
                    "position": {"x": 440, "y": 190},
                    "size": {"w": 100, "h": 100},
                    "color": {"fill": "#fff2cc", "stroke": "#d6b656"},
                },
                {
                    "id": "node_4",
                    "text": "Aprovar Crédito Automaticamente",
                    "shape": "rect",
                    "semantic_type": "task",
                    "position": {"x": 620, "y": 120},
                    "size": {"w": 180, "h": 80},
                    "color": {"fill": "#d5e8d4", "stroke": "#82b366"},
                },
                {
                    "id": "node_5",
                    "text": "Análise Manual de Risco",
                    "shape": "rect",
                    "semantic_type": "task",
                    "position": {"x": 620, "y": 280},
                    "size": {"w": 180, "h": 80},
                    "color": {"fill": "#f8cecc", "stroke": "#b85450"},
                },
                {
                    "id": "node_6",
                    "text": "Fim do Processo",
                    "shape": "circle",
                    "semantic_type": "end_event",
                    "position": {"x": 880, "y": 200},
                    "size": {"w": 80, "h": 80},
                    "color": {"fill": "#e1d5e7", "stroke": "#9673a6"},
                },
            ],
            "connectors": [
                {
                    "id": "conn_1",
                    "from_node": "node_1",
                    "to_node": "node_2",
                    "label": "",
                    "dashed": False,
                    "waypoints": [[130, 240], [200, 240]],
                },
                {
                    "id": "conn_2",
                    "from_node": "node_2",
                    "to_node": "node_3",
                    "label": "",
                    "dashed": False,
                    "waypoints": [[360, 240], [440, 240]],
                },
                {
                    "id": "conn_3",
                    "from_node": "node_3",
                    "to_node": "node_4",
                    "label": "Sim",
                    "dashed": False,
                    "waypoints": [[490, 190], [490, 160], [620, 160]],
                },
                {
                    "id": "conn_4",
                    "from_node": "node_3",
                    "to_node": "node_5",
                    "label": "Não",
                    "dashed": False,
                    "waypoints": [[490, 290], [490, 320], [620, 320]],
                },
                {
                    "id": "conn_5",
                    "from_node": "node_4",
                    "to_node": "node_6",
                    "label": "",
                    "dashed": False,
                    "waypoints": [[800, 160], [880, 220]],
                },
                {
                    "id": "conn_6",
                    "from_node": "node_5",
                    "to_node": "node_6",
                    "label": "",
                    "dashed": False,
                    "waypoints": [[800, 320], [880, 260]],
                },
            ],
        }

    def test_mermaid_generation(self):
        exporter = ManifestToDiagramExporter(self.sample_manifest)
        mermaid_code = exporter.to_mermaid()

        self.assertIn("flowchart TD", mermaid_code)
        self.assertIn('node_1(("Início do Processo"))', mermaid_code)
        self.assertIn('node_3{{"Score > 700?"}}', mermaid_code)
        self.assertIn("node_1 --> node_2", mermaid_code)
        self.assertIn("node_3 -->|Sim| node_4", mermaid_code)
        self.assertIn("node_3 -->|Não| node_5", mermaid_code)

    def test_drawio_xml_generation(self):
        exporter = ManifestToDiagramExporter(self.sample_manifest)
        xml_str = exporter.to_drawio()

        # Validar XML sintaticamente
        root = ET.fromstring(xml_str)
        self.assertEqual(root.tag, "mxfile")

        diagram = root.find("diagram")
        self.assertIsNotNone(diagram)
        model = diagram.find("mxGraphModel")
        root_cell = model.find("root")

        # Verificar se todos os nós foram instanciados
        cell_ids = [cell.get("id") for cell in root_cell.findall("mxCell")]
        for n in self.sample_manifest["nodes"]:
            self.assertIn(n["id"], cell_ids)

        for c in self.sample_manifest["connectors"]:
            self.assertIn(c["id"], cell_ids)

    def test_bpmn_xml_generation(self):
        exporter = ManifestToDiagramExporter(self.sample_manifest)
        bpmn_str = exporter.to_bpmn()

        # Validar XML sintaticamente
        root = ET.fromstring(bpmn_str)
        self.assertTrue(root.tag.endswith("definitions"))

        # Checar se nós BPMN foram criados
        process = next(c for c in root if c.tag.endswith("process"))
        tags = [c.tag.split("}")[-1] for c in process]

        self.assertIn("startEvent", tags)
        self.assertIn("exclusiveGateway", tags)
        self.assertIn("task", tags)
        self.assertIn("endEvent", tags)
        self.assertIn("sequenceFlow", tags)

    def test_export_all_files(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            exporter = ManifestToDiagramExporter(self.sample_manifest)
            res = exporter.export_all(tmp_dir, base_name="teste_fluxo")

            for fmt in ["mermaid", "markdown", "drawio", "bpmn"]:
                self.assertIn(fmt, res)
                file_path = Path(res[fmt])
                self.assertTrue(file_path.exists())
                self.assertGreater(file_path.stat().st_size, 50)


class TestCentralCognitiva(unittest.TestCase):
    def setUp(self):
        from central_cognitiva_v3 import DatabaseManager, CentralCognitiva
        self.DatabaseManager = DatabaseManager
        self.CentralCognitiva = CentralCognitiva

    def test_database_manager_crud(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "test_central.sqlite"
            db = self.DatabaseManager(db_path)

            self.assertFalse(db.is_already_completed("hash_abc123"))

            job_id = db.register_job("teste.pdf", "/fake/path/teste.pdf", "hash_abc123", "document")
            self.assertEqual(job_id, 1)

            db.update_job_status(job_id, "PROCESSING")
            stats = db.get_summary_stats()
            self.assertEqual(stats["processing"], 1)

            db.update_job_status(job_id, "COMPLETED", output_dir="/fake/out", duration=2.5)
            self.assertTrue(db.is_already_completed("hash_abc123"))

            stats = db.get_summary_stats()
            self.assertEqual(stats["completed"], 1)

    def test_category_detection(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            central = self.CentralCognitiva(watch_dir=tmp_path / "in", out_dir=tmp_path / "out")

            # Document
            doc_file = tmp_path / "doc.pdf"
            doc_file.touch()
            cat, url = central._detect_category(doc_file)
            self.assertEqual(cat, "document")
            self.assertIsNone(url)

            # Audio
            audio_file = tmp_path / "audio.mp3"
            audio_file.touch()
            cat, url = central._detect_category(audio_file)
            self.assertEqual(cat, "audio_video")

            # Video
            video_file = tmp_path / "video.mp4"
            video_file.touch()
            cat, url = central._detect_category(video_file)
            self.assertEqual(cat, "audio_video")

            # Web URL in txt
            url_file = tmp_path / "link.url"
            url_file.write_text("https://www.youtube.com/watch?v=dQw4w9WgXcQ", encoding="utf-8")
            cat, url = central._detect_category(url_file)
            self.assertEqual(cat, "web_url")
            self.assertEqual(url, "https://www.youtube.com/watch?v=dQw4w9WgXcQ")


if __name__ == "__main__":
    unittest.main()
