#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
manifest_to_diagram.py — Exportador de Manifestos para Diagramas Editáveis (v3.0)

Converte manifestos estruturados (replication_manifest.json gerados por OCR5 / Docling)
para formatos de diagramas editáveis e profissionais:
1. Mermaid.js (.mmd / Markdown)
2. draw.io / diagrams.net (.drawio XML nativo com mxGraphModel)
3. BPMN 2.0 XML (.bpmn com BPMNDI bounds)
"""

import json
import os
import re
import sys
import uuid
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any, List, Optional


class ManifestToDiagramExporter:
    """
    Converte replication_manifest.json em diagramas editáveis:
    - Mermaid (.mmd)
    - draw.io (.drawio)
    - BPMN 2.0 (.bpmn)
    """

    def __init__(self, manifest_data: Dict[str, Any]):
        self.manifest = manifest_data
        self.canvas = self.manifest.get("canvas", {"width": 1280, "height": 720})
        self.nodes = self.manifest.get("nodes", [])
        self.connectors = self.manifest.get("connectors", [])
        self.phases = self.manifest.get("phases", [])
        self.lanes = self.manifest.get("lanes", [])
        self.title = self.manifest.get("title") or self.manifest.get("file_name") or "Fluxograma"

        # Indexar nós por ID
        self.node_map = {n.get("id"): n for n in self.nodes if n.get("id")}

    @classmethod
    def from_file(cls, manifest_path: str | Path) -> "ManifestToDiagramExporter":
        with open(manifest_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls(data)

    # -------------------------------------------------------------------------
    # 1. MERMAID.JS EXPORTER
    # -------------------------------------------------------------------------
    def to_mermaid(self, orientation: str = "TD") -> str:
        """
        Gera especificação Mermaid.js estruturada.
        Mapeia nós para formas Mermaid e arestas conectadas por from_node / to_node.
        """
        lines = [
            f"%% Diagrama exportado via OCR/Docling Document Intelligence",
            f"%% Arquivo: {self.title}",
            f"flowchart {orientation}",
        ]

        # Sanitizar IDs para Mermaid
        def clean_id(raw_id: str) -> str:
            return re.sub(r"[^a-zA-Z0-9_]", "_", str(raw_id))

        def clean_text(raw_text: str, default: str = "") -> str:
            if not raw_text:
                return default
            cleaned = raw_text.replace('"', "'").replace("\n", " ")
            return cleaned.strip()

        # Renderizar Nós
        lines.append("    %% Nós do Processo")
        node_shape_templates = {
            "gateway": ('{{"', '"}}'),            # Losango / Decisão
            "diamond": ('{{"', '"}}'),
            "start_event": ('(("', '"))'),        # Círculo / Início
            "end_event": ('((("', '")))'),        # Círculo duplo / Fim
            "circle": ('(("', '"))'),
            "subprocess": ('[["', '"]]'),         # Subprocesso
            "pill": ('(["', '"])'),               # Pílula / Round
            "task": ('["', '"]'),                 # Retângulo / Atividade
            "rect": ('["', '"]'),
        }

        connected_node_ids = set()
        for conn in self.connectors:
            fn, tn = conn.get("from_node"), conn.get("to_node")
            if fn:
                connected_node_ids.add(fn)
            if tn:
                connected_node_ids.add(tn)

        for n in self.nodes:
            nid = clean_id(n.get("id", f"node_{uuid.uuid4().hex[:6]}"))
            text = clean_text(n.get("text", ""), default="Sem texto")
            sem_type = n.get("semantic_type", "task")
            shape = n.get("shape", "rect")

            key = sem_type if sem_type in node_shape_templates else shape
            left_delim, right_delim = node_shape_templates.get(key, ('["', '"]'))

            lines.append(f"    {nid}{left_delim}{text}{right_delim}")

        # Renderizar Conectores / Arestas
        lines.append("\n    %% Conexões e Relações")
        has_edges = False
        for c in self.connectors:
            fn = c.get("from_node")
            tn = c.get("to_node")
            label = clean_text(c.get("label", ""), default="")
            dashed = c.get("dashed", False)

            if fn and tn and fn in self.node_map and tn in self.node_map:
                has_edges = True
                fn_id = clean_id(fn)
                tn_id = clean_id(tn)

                arrow = "-.->" if dashed else "-->"
                if label:
                    lines.append(f"    {fn_id} {arrow}|{label}| {tn_id}")
                else:
                    lines.append(f"    {fn_id} {arrow} {tn_id}")

        if not has_edges:
            lines.append("    %% Nota: Nenhuma aresta com nós associados detectada na imagem.")

        return "\n".join(lines)

    # -------------------------------------------------------------------------
    # 2. DRAW.IO (DIAGRAMS.NET) XML EXPORTER
    # -------------------------------------------------------------------------
    def to_drawio(self) -> str:
        """
        Gera arquivo XML nativo do draw.io / diagrams.net (.drawio).
        Preserva coordenadas, tamanhos, cores e conectores conectados aos nós.
        """
        root = ET.Element("mxfile", host="local", modified="2026-09-29T16:00:00Z", agent="OCR-Docling-v3", version="21.0.0", type="device")
        diagram = ET.SubElement(root, "diagram", id=f"diag_{uuid.uuid4().hex[:8]}", name=self.title[:30])
        model = ET.SubElement(diagram, "mxGraphModel", dx="1422", dy="794", grid="1", gridSize="10", guides="1", tooltips="1", connect="1", arrows="1", fold="1", page="1", pageScale="1", pageWidth="1920", pageHeight="1080", math="0", shadow="0")
        root_cell = ET.SubElement(model, "root")

        # Células raiz obrigatórias
        ET.SubElement(root_cell, "mxCell", id="0")
        ET.SubElement(root_cell, "mxCell", id="1", parent="0")

        # Mapeamento de estilos por tipo
        def get_style(node: Dict[str, Any]) -> str:
            sem = node.get("semantic_type", "")
            shape = node.get("shape", "rect")
            fill = node.get("color", {}).get("fill") or "#e1d5e7"
            stroke = node.get("color", {}).get("stroke") or "#9673a6"

            base = f"whiteSpace=wrap;html=1;fontSize=12;fillColor={fill};strokeColor={stroke};"
            if sem == "gateway" or shape == "diamond":
                return f"rhombus;{base}"
            elif sem in ("start_event", "end_event") or shape == "circle":
                return f"ellipse;{base}"
            elif sem == "subprocess":
                return f"shape=process;backgroundOutline=1;{base}"
            else:
                return f"rounded=1;{base}"

        # Inserir Nós
        for n in self.nodes:
            nid = str(n.get("id"))
            label = (n.get("text") or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "&#xa;")
            pos = n.get("position", {"x": 100, "y": 100})
            size = n.get("size", {"w": 140, "h": 60})
            style = get_style(n)

            cell = ET.SubElement(root_cell, "mxCell", id=nid, value=label, style=style, parent="1", vertex="1")
            ET.SubElement(cell, "mxGeometry", x=str(int(pos.get("x", 0))), y=str(int(pos.get("y", 0))), width=str(int(size.get("w", 140))), height=str(int(size.get("h", 60))), **{"as": "geometry"})

        # Inserir Conectores
        for idx, c in enumerate(self.connectors):
            cid = str(c.get("id", f"edge_{idx}"))
            fn = c.get("from_node")
            tn = c.get("to_node")
            label = c.get("label", "")
            dashed = "1" if c.get("dashed") else "0"

            edge_style = f"edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;dashed={dashed};strokeColor={c.get('color', '#333333')};"

            attribs = {"id": cid, "style": edge_style, "parent": "1", "edge": "1"}
            if label:
                attribs["value"] = label
            if fn and fn in self.node_map:
                attribs["source"] = str(fn)
            if tn and tn in self.node_map:
                attribs["target"] = str(tn)

            edge = ET.SubElement(root_cell, "mxCell", **attribs)
            geom = ET.SubElement(edge, "mxGeometry", relative="1", **{"as": "geometry"})

            # Adicionar waypoints se existirem
            waypoints = c.get("waypoints", [])
            if len(waypoints) > 2:
                points_elem = ET.SubElement(geom, "Array", **{"as": "points"})
                for pt in waypoints[1:-1]:
                    ET.SubElement(points_elem, "mxPoint", x=str(int(pt[0])), y=str(int(pt[1])))

        return ET.tostring(root, encoding="utf-8", xml_declaration=True).decode("utf-8")

    # -------------------------------------------------------------------------
    # 3. BPMN 2.0 XML EXPORTER
    # -------------------------------------------------------------------------
    def to_bpmn(self) -> str:
        """
        Gera arquivo BPMN 2.0 padrão da OMG (.bpmn).
        Permite importação direta em ferramentas corporativas de processo (Camunda, Signavio, etc).
        """
        bpmn_ns = "http://www.omg.org/spec/BPMN/20100524/MODEL"
        bpmndi_ns = "http://www.omg.org/spec/BPMN/20100524/DI"
        dc_ns = "http://www.omg.org/spec/DD/20100524/DC"
        di_ns = "http://www.omg.org/spec/DD/20100524/DI"

        ET.register_namespace("bpmn", bpmn_ns)
        ET.register_namespace("bpmndi", bpmndi_ns)
        ET.register_namespace("dc", dc_ns)
        ET.register_namespace("di", di_ns)

        definitions = ET.Element(f"{{{bpmn_ns}}}definitions", {
            "id": f"Definitions_{uuid.uuid4().hex[:7]}",
            "targetNamespace": "http://bpmn.io/schema/bpmn",
        })

        process_id = f"Process_{uuid.uuid4().hex[:7]}"
        process = ET.SubElement(definitions, f"{{{bpmn_ns}}}process", {"id": process_id, "isExecutable": "false"})

        # Elementos de Processo
        for n in self.nodes:
            nid = str(n.get("id"))
            name = (n.get("text") or "").replace("\n", " ").strip()
            sem = n.get("semantic_type", "task")

            if sem == "start_event":
                tag = f"{{{bpmn_ns}}}startEvent"
            elif sem == "end_event":
                tag = f"{{{bpmn_ns}}}endEvent"
            elif sem in ("gateway", "exclusive_gateway"):
                tag = f"{{{bpmn_ns}}}exclusiveGateway"
            else:
                tag = f"{{{bpmn_ns}}}task"

            elem = ET.SubElement(process, tag, {"id": nid, "name": name})

        # Fluxos de Sequência (Sequence Flows)
        flow_idx = 1
        valid_flows = []
        for c in self.connectors:
            fn = c.get("from_node")
            tn = c.get("to_node")
            if fn and tn and fn in self.node_map and tn in self.node_map:
                fid = f"Flow_{flow_idx}"
                flow_idx += 1
                c["bpmn_flow_id"] = fid
                sf = ET.SubElement(process, f"{{{bpmn_ns}}}sequenceFlow", {
                    "id": fid,
                    "sourceRef": str(fn),
                    "targetRef": str(tn),
                    "name": c.get("label", ""),
                })
                valid_flows.append(c)

        # BPMNDiagram & Plane (Geometria Visual)
        diagram = ET.SubElement(definitions, f"{{{bpmndi_ns}}}BPMNDiagram", {"id": f"BPMNDiagram_1"})
        plane = ET.SubElement(diagram, f"{{{bpmndi_ns}}}BPMNPlane", {"id": f"BPMNPlane_1", "bpmnElement": process_id})

        for n in self.nodes:
            nid = str(n.get("id"))
            pos = n.get("position", {"x": 100, "y": 100})
            size = n.get("size", {"w": 120, "h": 80})

            shape = ET.SubElement(plane, f"{{{bpmndi_ns}}}BPMNShape", {"id": f"{nid}_di", "bpmnElement": nid})
            ET.SubElement(shape, f"{{{dc_ns}}}Bounds", {
                "x": str(int(pos.get("x", 0))),
                "y": str(int(pos.get("y", 0))),
                "width": str(int(size.get("w", 120))),
                "height": str(int(size.get("h", 80))),
            })

        for c in valid_flows:
            fid = c.get("bpmn_flow_id")
            edge = ET.SubElement(plane, f"{{{bpmndi_ns}}}BPMNEdge", {"id": f"{fid}_di", "bpmnElement": fid})
            waypoints = c.get("waypoints", [])
            if len(waypoints) >= 2:
                for pt in waypoints:
                    ET.SubElement(edge, f"{{{di_ns}}}waypoint", {"x": str(int(pt[0])), "y": str(int(pt[1]))})
            else:
                fn_node = self.node_map.get(c.get("from_node"))
                tn_node = self.node_map.get(c.get("to_node"))
                if fn_node and tn_node:
                    p1 = fn_node.get("position", {"x": 100, "y": 100})
                    p2 = tn_node.get("position", {"x": 300, "y": 100})
                    ET.SubElement(edge, f"{{{di_ns}}}waypoint", {"x": str(int(p1["x"])), "y": str(int(p1["y"]))})
                    ET.SubElement(edge, f"{{{di_ns}}}waypoint", {"x": str(int(p2["x"])), "y": str(int(p2["y"]))})

        return ET.tostring(definitions, encoding="utf-8", xml_declaration=True).decode("utf-8")

    # -------------------------------------------------------------------------
    # EXPORTAÇÃO COMPLETA
    # -------------------------------------------------------------------------
    def export_all(self, output_dir: str | Path, base_name: str = "diagrama") -> Dict[str, str]:
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)

        results = {}

        # 1. Mermaid (.mmd)
        mmd_content = self.to_mermaid()
        mmd_file = out_path / f"{base_name}.mmd"
        with open(mmd_file, "w", encoding="utf-8") as f:
            f.write(mmd_content)
        results["mermaid"] = str(mmd_file)

        # 2. Markdown com bloco Mermaid (.md)
        md_file = out_path / f"{base_name}_mermaid.md"
        with open(md_file, "w", encoding="utf-8") as f:
            f.write(f"# Diagrama: {self.title}\n\n```mermaid\n{mmd_content}\n```\n")
        results["markdown"] = str(md_file)

        # 3. Draw.io (.drawio)
        drawio_content = self.to_drawio()
        drawio_file = out_path / f"{base_name}.drawio"
        with open(drawio_file, "w", encoding="utf-8") as f:
            f.write(drawio_content)
        results["drawio"] = str(drawio_file)

        # 4. BPMN 2.0 (.bpmn)
        bpmn_content = self.to_bpmn()
        bpmn_file = out_path / f"{base_name}.bpmn"
        with open(bpmn_file, "w", encoding="utf-8") as f:
            f.write(bpmn_content)
        results["bpmn"] = str(bpmn_file)

        return results


def main():
    parser = argparse.ArgumentParser(description="Exportador de Manifestos para Diagramas Editáveis (Mermaid, draw.io, BPMN)")
    parser.add_argument("manifesto", help="Caminho do replication_manifest.json")
    parser.add_argument("--saida", default="./saida_diagramas", help="Diretório de saída")
    parser.add_argument("--nome", default="diagrama_reconstruido", help="Nome base dos arquivos de saída")

    args = parser.parse_args()

    manifest_path = Path(args.manifesto)
    if not manifest_path.exists():
        print(f"❌ Erro: Manifesto não encontrado em: {manifest_path}", file=sys.stderr)
        sys.exit(1)

    print(f"🔄 Carregando manifesto: {manifest_path}...")
    exporter = ManifestToDiagramExporter.from_file(manifest_path)
    res = exporter.export_all(args.saida, base_name=args.nome)

    print("✅ Exportação concluída com sucesso:")
    for k, v in res.items():
        print(f"  - {k.upper()}: {v}")


if __name__ == "__main__":
    main()
