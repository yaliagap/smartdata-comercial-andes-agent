# Databricks notebook source
# MAGIC %md
# MAGIC # 04 · Índice
# MAGIC Crea el endpoint y el índice de AI Search si no existen; si ya existen, sincroniza el índice.
# MAGIC Es un índice **gestionado**: calcula los embeddings de `chunk_text` con el modelo que indiques.
# MAGIC
# MAGIC > Free Edition permite un solo endpoint y un solo índice por cuenta.

# COMMAND ----------

# MAGIC %pip install -q databricks-ai-search==0.85

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import time

from databricks.ai_search.client import AISearchClient

catalogo = dbutils.widgets.get("catalogo")
esquema = dbutils.widgets.get("esquema")
endpoint = dbutils.widgets.get("endpoint_busqueda")
modelo = dbutils.widgets.get("modelo_embeddings")
tabla_gold = f"{catalogo}.{esquema}.documentos_chunks_gold"
indice_nombre = f"{catalogo}.{esquema}.documentos_chunks_indice"
cliente = AISearchClient(disable_notice=True)

# COMMAND ----------

# 1. El endpoint
existentes = [e["name"] for e in cliente.list_endpoints().get("endpoints", [])]
if endpoint not in existentes:
    cliente.create_endpoint(name=endpoint, endpoint_type="STANDARD")
    print("⏳ Creando el endpoint", endpoint)
cliente.wait_for_endpoint(endpoint, verbose=False)
print("✅ Endpoint listo:", endpoint)

# COMMAND ----------

# 2. El índice: crearlo la primera vez, sincronizarlo las siguientes
if cliente.index_exists(endpoint_name=endpoint, index_name=indice_nombre):
    indice = cliente.get_index(endpoint_name=endpoint, index_name=indice_nombre)
    indice.sync()
    print("🔄 Sincronizando", indice_nombre)
else:
    indice = cliente.create_delta_sync_index(
        endpoint_name=endpoint,
        index_name=indice_nombre,
        source_table_name=tabla_gold,
        primary_key="chunk_id",
        pipeline_type="TRIGGERED",
        embedding_source_column="chunk_text",
        embedding_model_endpoint_name=modelo,
    )
    print("⏳ Creando", indice_nombre)

inicio = time.time()
indice.wait_until_ready(verbose=False)
print(f"✅ Índice listo en {time.time() - inicio:.0f} s")
