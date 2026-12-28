# Preguntas de evaluación

Aquí van las preguntas de prueba, en formato JSON Lines: una pregunta por línea.

```json
{"inputs": {"pregunta": "¿Hasta cuándo puedo devolver un producto?"}, "expectations": {"expected_facts": ["30 días calendario"]}}
```

## El golden dataset

En la sesión 13 agregas aquí `golden_v1.jsonl`: los casos con los que se evalúan las respuestas del copiloto.

## Preguntas de recuperación

`recuperacion_comercial_andes.jsonl` trae **10 preguntas** para medir el índice de búsqueda (no la respuesta del
agente). Cada una dice qué secciones de los PDF tienen la respuesta:

```json
{"pregunta": "¿Cuánto dura la garantía de un electrodoméstico y se puede extender?", "relevantes": ["Comercial Andes Politica de Devoluciones y Garantias › 8. Garantías", "Comercial Andes Politica de Devoluciones y Garantias › 9. Garantía extendida"]}
```

Se etiqueta por **sección** y no por `chunk_id`, porque los `chunk_id` cambian si cambias el tamaño del chunk o el
parser. Seis preguntas tienen una sección relevante (para hit@k y MRR) y cuatro tienen dos (para recall,
precision y NDCG). Las métricas están en `src/evaluacion/recuperacion.py`.

Explica cómo generaste tus preguntas (a mano, con datos sintéticos o a partir de trazas reales) en la sección
**Decisiones** del README principal.
