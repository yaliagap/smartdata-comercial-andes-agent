# Databricks notebook source
# MAGIC %md
# MAGIC # 03 · Gold
# MAGIC Los chunks: por sección del Markdown y, si una sección es larga, por tamaño. Cada chunk lleva el prefijo
# MAGIC `[documento › sección]`. La tabla tiene **Change Data Feed**, que el índice usa para sincronizarse.

# COMMAND ----------

# MAGIC %pip install -q langchain-text-splitters==1.2.0

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

from transformaciones import chunks_por_estructura

catalogo = dbutils.widgets.get("catalogo")
esquema = dbutils.widgets.get("esquema")
tamano = int(dbutils.widgets.get("tamano_chunk"))
solape = int(dbutils.widgets.get("solape_chunk"))
tabla_silver = f"{catalogo}.{esquema}.documentos_silver"
tabla_gold = f"{catalogo}.{esquema}.documentos_chunks_gold"

# COMMAND ----------

# 1. La tabla se crea una sola vez: si se recreara, el índice perdería su historial de cambios
spark.sql(f"""
    CREATE TABLE IF NOT EXISTS {tabla_gold} (
        chunk_id STRING, doc_id STRING, documento STRING, seccion STRING, chunk_text STRING)
    TBLPROPERTIES (delta.enableChangeDataFeed = true)""")

# COMMAND ----------

# 2. Los chunks de cada documento
chunks = []
for fila in spark.table(tabla_silver).collect():
    chunks.extend(chunks_por_estructura(fila.doc_id, fila.titulo, fila.markdown, tamano, solape))

# 3. Reemplazar el contenido (no el esquema): el índice ve qué chunks se borraron y cuáles son nuevos
gold = spark.createDataFrame(chunks, schema=spark.table(tabla_gold).schema)
gold.write.mode("overwrite").saveAsTable(tabla_gold)
print(f"✅ {len(chunks)} chunks en {tabla_gold}")
display(spark.sql(f"SELECT doc_id, count(*) AS chunks FROM {tabla_gold} GROUP BY doc_id ORDER BY doc_id"))
