"""Pruebas de las transformaciones de la ingesta. Corren en tu computadora, sin Databricks: pytest tests/"""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src", "ingesta"))

from transformaciones import (  # noqa: E402
    a_markdown,
    chunks_por_estructura,
    doc_id_de,
    elegir_parser,
    elementos_a_markdown,
    limpiar_pypdf,
    tabla_a_markdown,
    titulo_de,
)

ELEMENTOS = [
    {"type": "page_header", "content": "Comercial Andes · uso interno"},
    {"type": "title", "content": "Política de devoluciones"},
    {"type": "section_header", "content": "1. Plazo general"},
    {"type": "text", "content": "Puedes devolver un producto\ndentro de los 30 días calendario."},
    {"type": "section_header", "content": "2. Excepciones"},
    {"type": "table", "content": "<table><tr><th>Categoría</th><th>Plazo</th></tr>"
                                 "<tr><td>Electrónica</td><td>15 días</td></tr></table>"},
    {"type": "figure", "content": "", "description": "Diagrama del proceso"},
    {"type": "page_number", "content": "3"},
]


def test_tabla_html_pasa_a_markdown_con_separador():
    markdown = tabla_a_markdown(ELEMENTOS[5]["content"])
    assert markdown.splitlines() == ["| Categoría | Plazo |", "| --- | --- |", "| Electrónica | 15 días |"]


def test_elementos_a_markdown_quita_ruido_y_marca_secciones():
    titulo, markdown = elementos_a_markdown(ELEMENTOS)
    assert titulo == "Política de devoluciones"
    assert "uso interno" not in markdown and "\n\n3" not in markdown
    assert "## 1. Plazo general" in markdown and "## 2. Excepciones" in markdown
    assert "dentro de los 30 días calendario." in markdown          # los saltos de línea internos se unen
    assert "> [Figura] Diagrama del proceso" in markdown


def test_a_markdown_lee_cada_parser():
    ai = json.dumps({"document": {"elements": ELEMENTOS}})
    assert a_markdown("ai_parse_document", ai)[0] == "Política de devoluciones"
    pypdf = json.dumps({"pages": [{"page": 1, "text": "Hola"}, {"page": 2, "text": "mundo"}]})
    assert a_markdown("pypdf", pypdf) == (None, "Hola\nmundo")
    with pytest.raises(ValueError):
        a_markdown("otro", "{}")


def test_elegir_parser_prefiere_ai_parse_document():
    assert elegir_parser({"pypdf", "ai_parse_document"}) == "ai_parse_document"
    assert elegir_parser({"pypdf"}) == "pypdf"
    with pytest.raises(ValueError):
        elegir_parser({"otro"})


def test_chunks_por_estructura_no_mezcla_secciones_y_lleva_prefijo():
    titulo, markdown = elementos_a_markdown(ELEMENTOS)
    chunks = chunks_por_estructura("devoluciones", titulo, markdown)
    assert [c["chunk_id"] for c in chunks] == [f"devoluciones-{n:03d}" for n in range(len(chunks))]
    assert {c["seccion"] for c in chunks} == {"1. Plazo general", "2. Excepciones"}
    assert all(c["chunk_text"].startswith(f"[Política de devoluciones › {c['seccion']}]\n") for c in chunks)
    excepciones = [c for c in chunks if c["seccion"] == "2. Excepciones"]
    assert all("30 días" not in c["chunk_text"] for c in excepciones)


def test_chunks_sin_secciones_se_cortan_por_tamano():
    texto = " ".join(f"Oración número {n}." for n in range(200))
    chunks = chunks_por_estructura("manual", "manual", texto, tamano=300, solape=30)
    assert len(chunks) > 1
    assert {c["seccion"] for c in chunks} == {"General"}
    assert all(len(c["chunk_text"]) <= 300 + len("[manual › General]\n") for c in chunks)


def test_doc_id_es_estable_y_legible():
    assert doc_id_de("Política de Devoluciones 2026.pdf") == "politica-de-devoluciones-2026"
    assert doc_id_de("manual_colaborador.PDF") == "manual-colaborador"


PAGINA_PYPDF = """C O M E R C I A L  A N D E S  S . A . C .  ·  P O L Í T I C A
Material de práctica para uso educativo · Página 1\r
Política de devoluciones
1. Objetivo y alcance
Esta política define cómo los clientes pueden cambiar productos.
1. Presentar el comprobante de pago.
4.1 Electrónica y celulares
Conservar todos los accesorios."""


def test_limpiar_pypdf_quita_ruido_y_marca_titulos_numerados():
    texto = limpiar_pypdf(PAGINA_PYPDF)
    assert "C O M E R" not in texto and "Página 1" not in texto and "\r" not in texto
    assert "## 1. Objetivo y alcance" in texto.splitlines()
    assert "## 4.1 Electrónica y celulares" in texto.splitlines()
    assert "1. Presentar el comprobante de pago." in texto.splitlines()     # termina en punto: es un paso, no un título


def test_pypdf_limpio_produce_secciones():
    chunks = chunks_por_estructura("devoluciones", "Política", limpiar_pypdf(PAGINA_PYPDF))
    assert {c["seccion"] for c in chunks} >= {"1. Objetivo y alcance", "4.1 Electrónica y celulares"}


def test_titulo_de_archivo_es_legible():
    assert titulo_de("Comercial_Andes_Politica_de_Devoluciones.pdf") == "Comercial Andes Politica de Devoluciones"
