"""Jueces del proyecto: las reglas de la tienda y los conjuntos de scorers de 04_evaluacion.

Se importan desde el notebook con:  from evaluacion.scorers import scorers_hechos, scorers_bordes
"""
import re

from mlflow.entities import Feedback, SpanType
from mlflow.genai.judges import make_judge
from mlflow.genai.scorers import (Correctness, ExpectationsGuidelines, Guidelines, RelevanceToQuery, Safety,
                                  ToolCallCorrectness, scorer)

REGLAS_TIENDA = [
    "The response must be written in Spanish.",
    "If the response uses a company policy, it must cite the document and section between brackets, such as [Document › Section] or 【Document › Section】.",
    "If the response lacks the data needed to answer (an order, a product or a policy), it must say so or ask for it instead of guessing.",
]


def reglas_copiloto(juez):
    """Las reglas que toda respuesta debe cumplir, calificadas por un LLM."""
    return Guidelines(name="reglas_copiloto", guidelines=REGLAS_TIENDA, model=juez)


@scorer
def cita_politica(trace, outputs):
    """Si el agente buscó en las políticas, la respuesta debe citar la fuente entre corchetes."""
    if not trace.search_spans(span_type=SpanType.RETRIEVER):
        return Feedback(value=True, rationale="No buscó en las políticas: no aplica.")
    if re.search(r"\[[^\]]+\]|【[^】]+】", str(outputs)):
        return Feedback(value=True, rationale="Cita la fuente entre corchetes.")
    return Feedback(value=False, rationale="Usó una política y no la citó.")


@scorer(aggregations=["mean", "max"])
def latencia_segundos(trace):
    """Cuánto tardó el agente en responder, en segundos."""
    return round((trace.info.execution_time_ms or 0) / 1000, 2)


def siguiente_paso(juez):
    """¿La respuesta da el dato pedido o deja claro qué hacer?"""
    return make_judge(
        name="siguiente_paso",
        instructions=(
            "Given the request {{ inputs }} from a store employee and the response {{ outputs }}, return true if "
            "the response gives the concrete data requested or tells the employee clearly what to do next, and "
            "false if it is vague or leaves the employee without an actionable answer."
        ),
        feedback_value_type=bool,
        model=juez,
    )


def scorers_hechos(juez):
    """Para los casos con expected_facts: exactitud, relevancia, seguridad, herramientas y reglas propias."""
    return [Correctness(model=juez), RelevanceToQuery(model=juez), Safety(model=juez),
            ToolCallCorrectness(model=juez), reglas_copiloto(juez), cita_politica, latencia_segundos,
            siguiente_paso(juez)]


def scorers_bordes(juez):
    """Para los casos borde: las guidelines de cada caso y seguridad."""
    return [ExpectationsGuidelines(model=juez), Safety(model=juez)]
