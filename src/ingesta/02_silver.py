# Databricks notebook source
# MAGIC %md
# MAGIC # 02 · Silver
# MAGIC Un documento por fila, en Markdown limpio. Si un documento tiene los dos parsers, usa ai_parse_document.

# COMMAND ----------

# MAGIC %pip install -q langchain-text-splitters==1.2.0

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

from transformaciones import a_markdown, elegir_parser, titulo_de

catalogo = dbutils.widgets.get("catalogo")
esquema = dbutils.widgets.get("esquema")
tabla_bronze = f"{catalogo}.{esquema}.documentos_bronze"
tabla_silver = f"{catalogo}.{esquema}.documentos_silver"

# COMMAND ----------

# 1. Agrupar las filas de bronze por documento
por_documento = {}
for fila in spark.table(tabla_bronze).collect():
    por_documento.setdefault(fila.doc_id, {})[fila.parser] = fila

# 2. Un registro por documento, con el parser preferido
registros = []
for doc_id, parsers in sorted(por_documento.items()):
    parser = elegir_parser(parsers)
    titulo, markdown = a_markdown(parser, parsers[parser].resultado)
    registros.append({"doc_id": doc_id, "titulo": titulo or titulo_de(parsers[parser].archivo),
                      "parser": parser, "secciones": markdown.count("\n## ") + markdown.startswith("## "),
                      "caracteres": len(markdown), "markdown": markdown})

# COMMAND ----------

# 3. Escribir silver
silver = spark.createDataFrame(registros)
silver.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(tabla_silver)
display(silver.drop("markdown"))
