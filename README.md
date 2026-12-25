# Proyecto final · Agente de IA en Databricks

Plantilla del proyecto final del curso **IA Generativa en Databricks** de SmartData.

Con esta plantilla construyes, para el reto que te asignaron, un agente que responde preguntas sobre los documentos de una empresa y consulta sus datos. El agente se despliega en Databricks Free Edition como un proyecto de código.

> **Antes de empezar:** borra las secciones marcadas con 🧭 cuando ya no las necesites y completa las marcadas con ✍️.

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
| `00_setup` | Crea el catálogo, los esquemas y el volumen, y carga `datos/proyecto/` |
| `01_ingesta` | Corre la ingesta de documentos y crea el índice |
| `02_agente` | Prueba el agente en el notebook |
| `03_despliegue` | Registra el agente en Unity Catalog y lo despliega en un endpoint |
| `04_evaluacion` | Crea el dataset de evaluación y corre los scorers |
| `99_limpieza` | Borra lo que creaste para liberar las cuotas de Free Edition |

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

Escribe aquí, con ejemplos reales, lo que tu agente le resuelve a sus usuarios. Empieza por esto: si no puedes escribirlo, todavía no sabes qué estás construyendo.

- *«…»*
- *«…»*
- *«…»*

## ✍️ Arquitectura

Agrega el diagrama de tu proyecto en `docs/` y enlázalo aquí.

## ✍️ Decisiones

Explica brevemente qué elegiste y por qué: estrategia de chunks, herramientas del agente, cómo generaste el dataset de evaluación y qué scorers usaste.
