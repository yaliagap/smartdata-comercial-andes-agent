# Databricks App

Aquí va la interfaz de chat de tu agente. Elige el framework y el diseño que prefieras.

Requisitos mínimos:

- Llama al endpoint de tu agente, no al LLM directamente.
- Envía `user_id` y `thread_id` en `custom_inputs`, tomando el usuario de la identidad autenticada de la App.
- Se declara en `resources/` para desplegarse con el bundle.
