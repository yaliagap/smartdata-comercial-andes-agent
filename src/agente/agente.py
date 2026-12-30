"""El copiloto de tienda de Comercial Andes como ResponsesAgent (models from code).

MLflow ejecuta este archivo tal cual para reconstruir el agente: tiene que ser autocontenido.
Todo lo que cambia entre versiones vive en la configuración (config.yml), no en el código.
"""
import json
import os
import uuid
from collections.abc import Generator

import mlflow
from databricks.sdk import WorkspaceClient
from databricks_langchain import ChatDatabricks, CheckpointSaver, DatabricksVectorSearch, UCFunctionToolkit
from langchain.agents import create_agent
from langchain.agents.middleware import wrap_tool_call
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from mlflow.entities import SpanType
from mlflow.models import ModelConfig
from mlflow.pyfunc import ResponsesAgent
from mlflow.types.responses import (ResponsesAgentRequest, ResponsesAgentResponse, ResponsesAgentStreamEvent,
                                     output_to_responses_items_stream, to_chat_completions_input)

# En desarrollo lee config.yml (o la ruta de CONFIG_AGENTE); registrado, MLflow usa la config guardada
config = ModelConfig(development_config=os.environ.get("CONFIG_AGENTE", "config.yml"))
mlflow.set_tracking_uri("databricks")
mlflow.set_registry_uri("databricks-uc")
mlflow.langchain.autolog()


# 1. Las instrucciones, desde el Prompt Registry
def cargar_instrucciones():
    """Lee el prompt con el service principal del agente, solo durante esta lectura.

    El Prompt Registry no entra en la autenticación automática del endpoint. Las UC Functions y el
    índice siguen usando la autenticación automática de los resources."""
    credenciales = {"DATABRICKS_HOST": config.get("host"), "DATABRICKS_AUTH_TYPE": "oauth-m2m",
                    "DATABRICKS_CLIENT_ID": os.environ.get("AGENTE_CLIENT_ID", ""),
                    "DATABRICKS_CLIENT_SECRET": os.environ.get("AGENTE_CLIENT_SECRET", "")}
    previas = {clave: os.environ.get(clave) for clave in [*credenciales, "MLFLOW_EXPERIMENT_ID"]}
    try:
        os.environ.update(credenciales)
        os.environ.pop("MLFLOW_EXPERIMENT_ID", None)     # el experimento del endpoint no es del service principal
        return mlflow.genai.load_prompt(config.get("prompt_uri")).template, "prompt_registry"
    except Exception as error:
        return config.get("instrucciones_respaldo"), f"respaldo ({type(error).__name__})"
    finally:
        for clave, valor in previas.items():
            if valor is None:
                os.environ.pop(clave, None)
            else:
                os.environ[clave] = valor


INSTRUCCIONES, ORIGEN_PROMPT = cargar_instrucciones()

# 2. El LLM y las herramientas: las UC Functions de la sesión 11
def cliente_del_agente():
    """El service principal del agente: lo usan el LLM (model service) y la memoria (Lakebase).

    La autenticación automática del endpoint no cubre los model services de Unity Gateway."""
    return WorkspaceClient(host=config.get("host"), auth_type="oauth-m2m",
                           client_id=os.environ["AGENTE_CLIENT_ID"],
                           client_secret=os.environ["AGENTE_CLIENT_SECRET"])


LLM = ChatDatabricks(endpoint=config.get("llm_endpoint"), temperature=0, use_ai_gateway=True,
                     workspace_client=cliente_del_agente())
HERRAMIENTAS_UC = UCFunctionToolkit(function_names=config.get("funciones")).tools
INDICE = DatabricksVectorSearch(index_name=config.get("indice"), columns=["chunk_id", "documento", "seccion"])


@mlflow.trace(name="recuperar_politicas", span_type=SpanType.RETRIEVER)
def recuperar_politicas(consulta):
    """Un span RETRIEVER que devuelve DOCUMENTOS: es lo que leen los jueces de la sesión 13."""
    documentos = INDICE.similarity_search(consulta, k=4, query_type="HYBRID")
    return [{"page_content": d.page_content, "metadata": {**d.metadata, "doc_uri": d.metadata.get("documento")}}
            for d in documentos]


@tool
def buscar_politicas(consulta: str) -> str:
    """Busca en las políticas de Comercial Andes: devoluciones, manual del colaborador y vacaciones.
    Úsala para reglas, plazos generales y requisitos. No sirve para datos de un pedido concreto."""
    textos = []
    for documento in recuperar_politicas(consulta):
        meta = documento["metadata"]
        textos.append(f"[{meta.get('documento')} › {meta.get('seccion')}]\n{documento['page_content']}")
    return "\n\n".join(textos)


@wrap_tool_call
def errores_de_herramientas(request, handler):
    """Si una herramienta falla, el error vuelve al LLM como mensaje en vez de tumbar al agente."""
    try:
        return handler(request)
    except Exception as error:
        return ToolMessage(content=f"Error en la herramienta: {error}", tool_call_id=request.tool_call["id"])


HERRAMIENTAS = [*HERRAMIENTAS_UC, buscar_politicas]


# 3. La memoria (solo si la configuración la activa)
def texto_de(item):
    """El texto de un mensaje del request, venga como string o como lista de partes."""
    contenido = item.content
    return contenido if isinstance(contenido, str) else contenido[0]["text"]


# 4. Quién pregunta y en qué conversación (mismas claves que las plantillas de agentes de Databricks)
def hilo_de(request):
    """thread_id de custom_inputs, o el conversation_id del contexto; si no viene, uno nuevo."""
    entradas = request.custom_inputs or {}
    contexto = getattr(request.context, "conversation_id", None) if request.context else None
    return entradas.get("thread_id") or contexto or f"hilo-{uuid.uuid4().hex[:8]}"


def usuario_de(request):
    """user_id de custom_inputs, o el del contexto. La App de la sesión 14 lo manda autenticado."""
    entradas = request.custom_inputs or {}
    contexto = getattr(request.context, "user_id", None) if request.context else None
    return entradas.get("user_id") or contexto


# 5. La interfaz común: ResponsesAgent, en streaming y en batch (MLflow traza ambos, como span AGENT)
class CopilotoTienda(ResponsesAgent):
    def predict_stream(self, request: ResponsesAgentRequest) -> Generator[ResponsesAgentStreamEvent, None, None]:
        """Streaming: emite cada paso apenas ocurre. Es lo que usa una App de chat."""
        yield from self.ejecutar(request, custom_outputs={})

    def predict(self, request: ResponsesAgentRequest) -> ResponsesAgentResponse:
        """Batch: los mismos pasos, devueltos todos juntos al final. Lo usan la evaluación y las pruebas."""
        custom_outputs = {}
        items = [evento.item for evento in self.ejecutar(request, custom_outputs)
                 if evento.type == "response.output_item.done"]
        return ResponsesAgentResponse(output=items, custom_outputs=custom_outputs)

    def ejecutar(self, request, custom_outputs):
        """Corre el agente y emite sus pasos; deja en custom_outputs los datos extra de la respuesta."""
        hilo = hilo_de(request)
        usuario = usuario_de(request)
        # Sesión y usuario en la traza: los jueces de conversación y el monitoreo agrupan por estos campos
        metadatos = {"mlflow.trace.session": hilo}
        if usuario:
            metadatos["mlflow.trace.user"] = usuario
        mlflow.update_current_trace(metadata=metadatos)
        custom_outputs.update({"thread_id": hilo, "user_id": usuario, "origen_prompt": ORIGEN_PROMPT,
                               "version_config": config.get("version")})

        if config.get("memoria"):
            # Con memoria: solo el mensaje nuevo; el resto lo lee de Lakebase por el thread_id
            with CheckpointSaver(project=config.get("lakebase_proyecto"), branch="production",
                                 workspace_client=cliente_del_agente(), schema="memoria_copiloto") as memoria:
                agente = create_agent(LLM, tools=HERRAMIENTAS, system_prompt=INSTRUCCIONES,
                                      middleware=[errores_de_herramientas], checkpointer=memoria)
                configuracion = {"configurable": {"thread_id": hilo, "user_id": usuario}}
                entrada = {"messages": [{"role": "user", "content": texto_de(request.input[-1])}]}
                yield from self.pasos(agente, entrada, configuracion, custom_outputs)
                custom_outputs["mensajes_en_memoria"] = len(agente.get_state(configuracion).values["messages"])
        else:
            # Sin memoria: el cliente manda todo el historial en cada llamada
            agente = create_agent(LLM, tools=HERRAMIENTAS, system_prompt=INSTRUCCIONES,
                                  middleware=[errores_de_herramientas])
            historial = to_chat_completions_input([item.model_dump() for item in request.input])
            yield from self.pasos(agente, {"messages": historial}, {}, custom_outputs)

    def pasos(self, agente, entrada, configuracion, custom_outputs):
        """agente.stream avisa cada vez que un nodo termina; sus mensajes se convierten en items.

        La llamada a una herramienta, su resultado y la respuesta final llegan como items separados
        (el mismo patrón que la plantilla agent-langgraph de Databricks)."""
        for actualizacion in agente.stream(entrada, configuracion, stream_mode="updates"):
            for nodo, datos in actualizacion.items():
                if not datos or "messages" not in datos:
                    continue
                for mensaje in datos["messages"]:
                    # Una herramienta puede devolver una lista o un diccionario: el item necesita texto
                    if isinstance(mensaje, ToolMessage) and not isinstance(mensaje.content, str):
                        mensaje.content = json.dumps(mensaje.content, ensure_ascii=False)
                yield from output_to_responses_items_stream(datos["messages"])


AGENTE = CopilotoTienda()
mlflow.models.set_model(AGENTE)
