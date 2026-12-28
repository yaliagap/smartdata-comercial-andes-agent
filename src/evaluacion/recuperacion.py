"""Métricas de recuperación (retrieval) para evaluar el índice de búsqueda. Funciones puras, sin Spark.

Son las mismas fórmulas de la sesión 10, con una diferencia: lo relevante se etiqueta por SECCIÓN
("Documento › Sección") y no por chunk_id. Los chunk_id cambian cada vez que cambias el tamaño del chunk o el
parser; la sección no. Así puedes comparar configuraciones distintas con las mismas preguntas.

Uso:
    from recuperacion import etiqueta, evaluar
    resultado = evaluar(dataset, buscar, k=5)   # buscar(pregunta, k) → lista de etiquetas, en orden
"""
import math


def etiqueta(documento, seccion):
    """La etiqueta de un resultado: 'Documento › Sección', igual al prefijo de cada chunk."""
    return f"{documento} › {seccion}"


def quitar_repetidas(etiquetas):
    """Deja la primera vez que aparece cada sección y cambia las siguientes por None.

    Dos chunks de la misma sección aportan la misma evidencia: el segundo ocupa un lugar sin sumar nada nuevo.
    Sin esto, NDCG podría pasar de 1 y precision@k podría superar su techo.
    """
    vistas, unicas = set(), []
    for e in etiquetas:
        unicas.append(None if e in vistas else e)
        vistas.add(e)
    return unicas


def posicion(etiquetas, relevantes):
    """1, 2, 3… el lugar del primer resultado relevante; None si ninguno aparece."""
    for lugar, e in enumerate(etiquetas, 1):
        if e in relevantes:
            return lugar
    return None


def hit_a_k(posiciones, k):
    """La fracción de preguntas con algún relevante en el top k."""
    return sum(1 for p in posiciones if p is not None and p <= k) / len(posiciones)


def mrr(posiciones):
    """El promedio de 1 / posición del primer relevante (0 si no apareció)."""
    return sum(1 / p if p else 0 for p in posiciones) / len(posiciones)


def recall_k(etiquetas, relevantes):
    """De los relevantes, ¿cuántos llegaron al top k?"""
    return len(set(etiquetas) & set(relevantes)) / len(relevantes)


def precision_k(etiquetas, relevantes, k):
    """De los k lugares del top k, ¿cuántos ocupa un relevante? Los lugares vacíos cuentan como fallo."""
    return sum(1 for e in etiquetas[:k] if e in relevantes) / k


def precision_maxima(relevantes, k):
    """El techo de precision@k: con 2 relevantes y k = 5, ni una búsqueda perfecta pasa de 2/5."""
    return min(len(relevantes), k) / k


def ndcg_k(etiquetas, relevantes, k):
    """Premia los relevantes que salen arriba: 1 / log2(posición + 1), dividido por el máximo posible."""
    dcg = 0.0
    for lugar, e in enumerate(etiquetas[:k], 1):
        if e in relevantes:
            dcg += 1 / math.log2(lugar + 1)
    ideal = 0.0
    for lugar in range(1, min(len(relevantes), k) + 1):
        ideal += 1 / math.log2(lugar + 1)
    return dcg / ideal


def evaluar(dataset, buscar, k=5):
    """Promedio de las métricas sobre el dataset.

    dataset: lista de {"pregunta": str, "relevantes": [etiquetas]}
    buscar:  función buscar(pregunta, k) que devuelve las etiquetas de los resultados, en orden
    """
    posiciones, recalls, precisiones, techos, ndcgs = [], [], [], [], []
    for caso in dataset:
        resultados = quitar_repetidas(buscar(caso["pregunta"], k)[:k])
        relevantes = caso["relevantes"]
        posiciones.append(posicion(resultados, relevantes))
        recalls.append(recall_k(resultados, relevantes))
        precisiones.append(precision_k(resultados, relevantes, k))
        techos.append(precision_maxima(relevantes, k))
        ndcgs.append(ndcg_k(resultados, relevantes, k))
    n = len(dataset)
    return {
        f"hit@{k}": round(hit_a_k(posiciones, k), 3),
        "MRR": round(mrr(posiciones), 3),
        f"recall@{k}": round(sum(recalls) / n, 3),
        f"precision@{k}": round(sum(precisiones) / n, 3),
        "precision máxima posible": round(sum(techos) / n, 3),
        f"NDCG@{k}": round(sum(ndcgs) / n, 3),
    }
