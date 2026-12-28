"""Pruebas de las métricas de recuperación. Corren en tu computadora, sin Databricks: pytest tests/"""
import math
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src", "evaluacion"))

from recuperacion import (  # noqa: E402
    etiqueta,
    evaluar,
    hit_a_k,
    mrr,
    ndcg_k,
    posicion,
    precision_k,
    precision_maxima,
    quitar_repetidas,
    recall_k,
)

A, B, C, X, Y = "Doc › A", "Doc › B", "Doc › C", "Doc › X", "Doc › Y"


def test_etiqueta_igual_al_prefijo_de_los_chunks():
    assert etiqueta("Tarifario", "5.2 Flete") == "Tarifario › 5.2 Flete"


def test_quitar_repetidas_deja_solo_la_primera_aparicion():
    assert quitar_repetidas([A, A, B, A]) == [A, None, B, None]


def test_posicion_del_primer_relevante():
    assert posicion([X, B, A], [A, B]) == 2
    assert posicion([X, Y], [A]) is None


def test_hit_y_mrr_como_en_la_sesion_10():
    posiciones = [1, 2, None, 4]
    assert hit_a_k(posiciones, 3) == pytest.approx(0.5)
    assert mrr(posiciones) == pytest.approx((1 + 0.5 + 0 + 0.25) / 4)


def test_recall_precision_y_su_techo():
    resultados, relevantes = [A, X, B, Y, None], [A, B, C]
    assert recall_k(resultados, relevantes) == pytest.approx(2 / 3)
    assert precision_k(resultados, relevantes, 5) == pytest.approx(2 / 5)
    assert precision_maxima(relevantes, 5) == pytest.approx(3 / 5)


def test_ndcg_perfecto_vale_uno_y_baja_si_el_relevante_sale_abajo():
    assert ndcg_k([A, B, X], [A, B], 3) == pytest.approx(1.0)
    esperado = (1 / math.log2(3)) / (1 / math.log2(2))      # el único relevante salió segundo
    assert ndcg_k([X, A, Y], [A], 3) == pytest.approx(esperado)


def test_una_seccion_repetida_no_infla_las_metricas():
    dataset = [{"pregunta": "p", "relevantes": [A]}]

    def buscar(pregunta, k):
        return [A, A, A]                                     # tres chunks de la misma sección

    resultado = evaluar(dataset, buscar, k=3)
    assert resultado["NDCG@3"] == pytest.approx(1.0)
    assert resultado["precision@3"] == pytest.approx(1 / 3, abs=1e-3)   # evaluar redondea a 3 decimales
    assert resultado["precision@3"] <= resultado["precision máxima posible"]


def test_evaluar_promedia_sobre_el_dataset():
    dataset = [{"pregunta": "una", "relevantes": [A]}, {"pregunta": "dos", "relevantes": [B, C]}]
    respuestas = {"una": [A, X], "dos": [X, Y]}

    def buscar(pregunta, k):
        return respuestas[pregunta]

    resultado = evaluar(dataset, buscar, k=2)
    assert resultado["hit@2"] == pytest.approx(0.5)
    assert resultado["MRR"] == pytest.approx(0.5)
    assert resultado["recall@2"] == pytest.approx(0.5)
    assert resultado["precision@2"] == pytest.approx((1 / 2 + 0) / 2)
