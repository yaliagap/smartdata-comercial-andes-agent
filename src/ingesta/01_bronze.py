# Databricks notebook source
# MAGIC %md
# MAGIC # 01 · Bronze
# MAGIC Guarda el resultado de cada parser tal cual: una fila por documento y parser.
# MAGIC - **pypdf** siempre: es rápido y funciona en cualquier workspace.
# MAGIC - **ai_parse_document** según el parámetro `parser`. Con `auto`, si la función no está disponible, sigue solo con pypdf.

# COMMAND ----------

# MAGIC %pip install -q pypdf==7.4.0 langchain-text-splitters==1.2.0

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import json
import os

from pypdf import PdfReader
from transformaciones import doc_id_de

catalogo = dbutils.widgets.get("catalogo")
esquema = dbutils.widgets.get("esquema")
volumen = dbutils.widgets.get("volumen")
parser = dbutils.widgets.get("parser")          # auto · ai_parse_document · pypdf
ruta_volumen = f"/Volumes/{catalogo}/{esquema}/{volumen}"
tabla_bronze = f"{catalogo}.{esquema}.documentos_bronze"

# COMMAND ----------

# 1. pypdf: el texto de cada página, como JSON
filas = []
for archivo in sorted(os.listdir(ruta_volumen)):
    if not archivo.lower().endswith(".pdf"):
        continue
    ruta = os.path.join(ruta_volumen, archivo)
    lector = PdfReader(ruta)
    paginas = [{"page": n, "text": p.extract_text() or ""} for n, p in enumerate(lector.pages, 1)]
    filas.append({"doc_id": doc_id_de(archivo), "archivo": archivo, "ruta": ruta, "bytes": os.path.getsize(ruta),
                  "paginas": len(paginas), "parser": "pypdf", "resultado": json.dumps({"pages": paginas}, ensure_ascii=False)})
print(f"pypdf: {len(filas)} documentos")

# COMMAND ----------

# 2. ai_parse_document: los elementos con su tipo (título, sección, tabla…)
if parser in ("auto", "ai_parse_document"):
    try:
        resultados = spark.sql(f"""
            SELECT path, to_json(ai_parse_document(content)) AS resultado
            FROM read_files('{ruta_volumen}', format => 'binaryFile', pathGlobFilter => '*.pdf')""").collect()
        por_ruta = {r.path.replace("dbfs:", ""): r.resultado for r in resultados}
        for fila in list(filas):
            filas.append({**fila, "parser": "ai_parse_document", "resultado": por_ruta[fila["ruta"]]})
        print(f"ai_parse_document: {len(por_ruta)} documentos")
    except Exception as error:
        if parser == "ai_parse_document":
            raise
        print("⚠️ ai_parse_document no está disponible; sigo solo con pypdf:", str(error).splitlines()[0][:200])

# COMMAND ----------

# 3. Escribir bronze (se reemplaza en cada corrida)
for fila in filas:
    fila["bronze_id"] = f"{fila['doc_id']}-{fila['parser']}"
bronze = spark.createDataFrame(filas).select("bronze_id", "doc_id", "archivo", "ruta", "bytes", "paginas", "parser", "resultado")
bronze.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(tabla_bronze)
print(f"✅ {bronze.count()} filas en {tabla_bronze}")
