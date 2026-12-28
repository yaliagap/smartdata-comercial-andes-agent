# Comercial Andes · agente para colaboradores

Proyecto de referencia del curso **IA Generativa en Databricks** de SmartData, creado desde la plantilla [smartdata-agent-template-ai-gen-dtbr](https://github.com/yaliagap/smartdata-agent-template-ai-gen-dtbr).

Es un agente interno para los colaboradores de Comercial Andes, una cadena de tiendas ficticia: responde con las políticas de la empresa y consulta pedidos, stock y vacaciones. Se construye en clase, sesión por sesión; tu proyecto sigue los mismos pasos con tu propio reto.

---

## 🧭 Cómo usar esta plantilla

1. Haz clic en **Use this template → Create a new repository**. No hagas fork: el repositorio nuevo queda independiente y puede ser privado.
2. Si tu repositorio es privado, dale acceso de lectura a tu profesor (**Settings → Collaborators**).
3. En Databricks, crea una **Git folder** con la URL de tu repositorio (**Workspace → Create → Git folder**).
4. Trabaja en una rama por avance (por ejemplo `feature/s13-evaluacion`) y únela a `main` con un pull request.

## 🧭 Estructura

| Carpeta | Qué va ahí | Quién la completa |
|---|---|---|
| `databricks.yml` y `resources/` | El bundle: jobs, pipeline y App definidos como código | Tú |
| `src/ingesta/` | Parseo, limpieza, chunks e índice de búsqueda | Viene lista: solo configúrala |
| `tests/` | Pruebas de la lógica de `src/`, que corren sin Databricks | Viene con las de la ingesta; suma las tuyas |
| `src/agente/` | El agente, su configuración y sus herramientas | Tú |
| `src/evaluacion/` | Tus scorers: reglas de código, Guidelines y jueces LLM | Tú |
| `app/` | La interfaz de chat (Databricks App) | Tú, con la UI que prefieras |
| `notebooks/` | Notebooks delgados que llaman al código de `src/` | Tú |
| `datos/proyecto/` | Tablas y documentos de tu reto | Te los entrega tu profesor |
| `datos/evaluacion/` | Tus preguntas de prueba (`.jsonl`) | Tú |
| `docs/` | Arquitectura y decisiones del proyecto | Tú |
| `evidencias/` | Capturas que prueban cada entrega | Tú |

**Notebooks esperados**, en este orden:

| Notebook | Para qué |
|---|---|
| `00_setup` | Crea las tablas de tienda y RRHH con datos generados desde hoy (sin CSV: así los casos de prueba no vencen) |
| `00_identidad` | Crea la identidad del agente: Lakebase, su service principal y el secret scope `copiloto_andes`. Una vez por workspace |
| `01_ingesta` | Corre las cinco etapas de `src/ingesta/` y crea el índice, sin necesidad del bundle |
| `02_herramientas` | Crea las cuatro funciones de tienda que usa el agente |
| `03_despliegue` | Registra el agente en Unity Catalog y lo despliega en un endpoint |
| `04_evaluacion` | Crea el dataset de evaluación y corre los scorers |
| `99_limpieza` | Borra lo que creaste para liberar las cuotas de Free Edition |

**Formatos:** los notebooks van en `.ipynb`, porque guardan el entorno de serverless (versión 5) y se abren listos para correr. El código reutilizable va en módulos `.py` dentro de `src/`. Las salidas de los notebooks no se suben al repositorio.

## 🧭 La ingesta (ya viene lista)

El job `ingesta_documentos` hace lo que viste en las sesiones 8 a 10, en cinco tareas:

| Tarea | Qué hace | Tabla que deja |
|---|---|---|
| `preparar` | Crea el esquema y el volumen, y deja el volumen igual a `datos/proyecto/documentos/`: copia lo nuevo y borra lo que ya no está | — |
| `bronze` | Lee cada PDF con pypdf y, si está disponible, con `ai_parse_document` | `documentos_bronze` |
| `silver` | Convierte cada documento en Markdown limpio, con sus secciones | `documentos_silver` |
| `gold` | Corta por sección y antepone `[documento › sección]` a cada chunk | `documentos_chunks_gold` |
| `indice` | Crea el índice gestionado de AI Search o lo sincroniza | `documentos_chunks_indice` |

Para usarla:

1. Pon tus PDF en `datos/proyecto/documentos/`.
2. Completa los `TODO` de `databricks.yml`: catálogo y endpoint de AI Search.
3. Despliega el bundle y corre el job `ingesta_documentos`.

La lógica vive en `src/ingesta/transformaciones.py` y tiene pruebas en `tests/`. Para correrlas en tu computadora:

```bash
pip install pytest langchain-text-splitters==1.2.0
pytest tests/
```

## 🧭 Las credenciales del agente

El agente usa **su propio service principal** (nunca tu usuario) para lo que la autenticación automática no
cubre: el model service del LLM, el Prompt Registry y Lakebase. Sus credenciales viven en un **secret scope**:

- `notebooks/00_identidad` crea el service principal, el scope `copiloto_andes` y guarda ahí sus dos claves: el secret
  se genera en el notebook y va directo al scope, sin pasar por tus manos ni por el repositorio.
- El scope **no está en el bundle**: el bundle no puede generar el secret, y si declarara un scope que ya creó
  `00_identidad`, el `bundle deploy` fallaría porque ya existe. Un recurso, un solo dueño.
- El endpoint los lee como `{{secrets/<scope>/sp_client_id}}`. Un scope por agente: así se revocan y rotan
  por separado.

## 🧭 Cómo desplegar

**Desde el workspace (recomendado):** abre `databricks.yml` en tu Git folder, haz clic en el ícono de **Deployments**, elige el target y haz clic en **Deploy**. No necesitas instalar nada.

**Desde tu computadora (opcional):**

```bash
databricks bundle validate -t dev
databricks bundle deploy -t dev
```

| Target | Para qué | Cómo se ven los recursos |
|---|---|---|
| `dev` | Probar tus cambios | `[dev tu_usuario] nombre_del_recurso` |
| `prod` | La versión que entregas | `nombre_del_recurso` |

> **Free Edition:** una cuenta tiene un solo workspace, hasta 3 Apps y hasta 5 tareas de jobs en paralelo. Las Apps se detienen solas 24 horas después de iniciarse o redesplegarse.

## 🧭 Reglas de entrega

- **Nunca subas secretos.** Tokens, contraseñas y credenciales van en un secret scope de Databricks, no en el repositorio.
- **Cada entrega es un pull request a `main`** con sus capturas en `evidencias/`.
- **Nombra las capturas** con la sesión y lo que muestran: `s12_endpoint_listo.png`, `s13_resultados_evaluacion.png`.
- **Antes de cerrar**, corre `99_limpieza` si ya no vas a usar el endpoint o la App.

---

## ✍️ ¿Qué preguntas responde este proyecto?

Las preguntas que una vendedora o un vendedor le hace al agente durante su turno:

- *«Un cliente quiere devolver un televisor que compró hace 20 días, ¿todavía puede?»*
- *«¿En qué estado está el pedido P-1024?»*
- *«¿Hay stock del Colchón Descanso Plus 2 plazas en Andes Miraflores? Si no, ¿en qué tienda hay?»*
- *«¿Cuántos días de vacaciones me quedan y con cuánta anticipación debo pedirlos?»*

## ✍️ Arquitectura

El diagrama interactivo y su versión editable se agregan en `docs/` a medida que avanza el curso.

## ✍️ Decisiones

- **Chunks por estructura:** cada sección de una política es un chunk (o varios, si es larga), con el prefijo `[documento › sección]`. Así un chunk nunca mezcla dos reglas y la respuesta puede citar de dónde salió.
- **Parser:** `auto`. Si `ai_parse_document` no está disponible en el workspace, la ingesta usa pypdf y deduce las secciones de los títulos numerados.
- **Índice gestionado:** el índice calcula los embeddings con Qwen3 0.6B; el agente busca con texto.

> ⚠️ El job de ingesta escribe en `comercial_andes.conocimiento`, el mismo esquema que construimos en las sesiones 8 a 10. Al correrlo, reemplaza esos chunks y sincroniza el índice que usa el agente.
