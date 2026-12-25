# Databricks notebook source
# MAGIC %md
# MAGIC # 00 · Preparar
# MAGIC Crea el esquema y el volumen si no existen, y copia los documentos de `datos/proyecto/documentos/` al volumen.

# COMMAND ----------

import os
import shutil

catalogo = dbutils.widgets.get("catalogo")
esquema = dbutils.widgets.get("esquema")
volumen = dbutils.widgets.get("volumen")
carpeta_documentos = dbutils.widgets.get("carpeta_documentos")

# COMMAND ----------

# 1. El esquema y el volumen (si ya existen, no pasa nada)
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalogo}.{esquema}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {catalogo}.{esquema}.{volumen}")
ruta_volumen = f"/Volumes/{catalogo}/{esquema}/{volumen}"
print("Volumen:", ruta_volumen)

# COMMAND ----------

# 2. Copiar los documentos nuevos o modificados (compara el tamaño)
copiados = 0
for archivo in sorted(os.listdir(carpeta_documentos)):
    if archivo.startswith(".") or archivo.lower().endswith(".md"):
        continue
    origen = os.path.join(carpeta_documentos, archivo)
    destino = os.path.join(ruta_volumen, archivo)
    if not os.path.exists(destino) or os.path.getsize(destino) != os.path.getsize(origen):
        shutil.copyfile(origen, destino)
        copiados += 1
        print("📄 copiado:", archivo)
print(f"✅ {copiados} documentos copiados · {len(os.listdir(ruta_volumen))} en el volumen")
