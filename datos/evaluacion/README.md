# Preguntas de evaluación

Aquí van las preguntas de prueba, en formato JSON Lines: una pregunta por línea.

```json
{"inputs": {"pregunta": "¿Hasta cuándo puedo devolver un producto?"}, "expectations": {"expected_facts": ["30 días calendario"]}}
```

## El golden dataset

En la sesión 13 agregas aquí `golden_v1.jsonl`: los casos con los que se evalúan las respuestas del copiloto.

## Preguntas de recuperación

`recuperacion_comercial_andes.jsonl` trae **15 preguntas** para medir el índice de búsqueda (no la respuesta del
agente). Cada una dice qué secciones de los PDF tienen la respuesta:

```json
{"pregunta": "¿Cuánto dura la garantía de un electrodoméstico y se puede extender?", "relevantes": ["Comercial Andes Politica de Devoluciones y Garantias › 8. Garantías", "Comercial Andes Politica de Devoluciones y Garantias › 9. Garantía extendida"]}
```

Se etiqueta por **sección** y no por `chunk_id`, porque los `chunk_id` cambian si cambias el tamaño del chunk o el
parser. Nueve preguntas tienen una sección relevante (para hit@k y MRR) y seis tienen dos (para recall,
precision y NDCG). Las métricas están en `src/evaluacion/recuperacion.py`.

Hay dos tipos de pregunta, porque un vendedor busca de las dos formas:

- **10 en lenguaje natural**, como «¿En cuántos días hábiles se hace el reembolso de una devolución?». Aquí suele
  ganar la búsqueda semántica (`ANN`).
- **5 literales**, palabras sueltas o términos exactos como «hostigamiento» o «diferencia de caja mayor a S/ 20».
  Aquí ayuda la búsqueda por palabras clave (`FULL_TEXT` o `HYBRID`).

El modo que conviene depende de la mezcla real de preguntas: por eso `04_evaluacion` compara `ANN`, `HYBRID` y
`FULL_TEXT` sobre el mismo índice.

Explica cómo generaste tus preguntas (a mano, con datos sintéticos o a partir de trazas reales) en la sección
**Decisiones** del README principal.
