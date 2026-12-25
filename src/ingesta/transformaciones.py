"""Transformaciones de la ingesta: funciones puras, sin Spark, para poder probarlas con pytest.

Vienen de las sesiones 8 a 10:
- bronze guarda el resultado del parser tal cual (ai_parse_document o pypdf)
- silver lo convierte en Markdown limpio: un documento por fila
- gold corta el Markdown en chunks por estructura, con el prefijo [documento › sección]
"""
import json
import re

from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

# Elementos de ai_parse_document que no aportan contenido
RUIDO = {"page_header", "page_footer", "page_number"}

# Si un documento tiene resultados de varios parsers, silver usa el primero de esta lista
PREFERENCIA_PARSER = ["ai_parse_document", "pypdf"]

SIN_SECCION = "General"


def tabla_a_markdown(html_tabla):
    """Una tabla HTML → tabla Markdown."""
    filas = []
    for fila in re.findall(r"<tr[^>]*>(.*?)</tr>", html_tabla, flags=re.S):
        celdas = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", fila, flags=re.S)]
        filas.append(celdas)
    lineas = ["| " + " | ".join(celdas) + " |" for celdas in filas]
    if len(filas) > 1:
        lineas.insert(1, "| " + " | ".join(["---"] * len(filas[0])) + " |")
    return "\n".join(lineas)


def elementos_a_markdown(elementos):
    """Los elementos de ai_parse_document → (título, Markdown limpio)."""
    titulo, bloques = None, []
    for elemento in elementos:
        tipo = elemento["type"]
        contenido = re.sub(r"\s*\n\s*", " ", elemento.get("content") or "").strip()
        if tipo in RUIDO or not (contenido or elemento.get("description")):
            continue
        if tipo == "title" and titulo is None:
            titulo = contenido
            bloques.append(f"# {contenido}")
        elif tipo == "section_header":
            bloques.append(f"## {contenido}")
        elif tipo == "table":
            bloques.append(tabla_a_markdown(elemento["content"]))
        elif tipo == "figure":
            bloques.append(f"> [Figura] {elemento.get('description') or contenido}")
        else:
            bloques.append(contenido)
    return titulo, "\n\n".join(bloques)


# pypdf no sabe qué es un título ni un encabezado de página: lo deducimos de la forma de cada línea
LETRAS_ESPACIADAS = re.compile(r"^(?:\S ){4,}")                      # "C O M E R C I A L …": encabezado decorativo
PIE_DE_PAGINA = re.compile(r"\b(?:Página|Page)\s+\d+\s*$", re.I)       # "… · Página 3"
TITULO_NUMERADO = re.compile(r"^\d+(?:\.\d+)*\.?\s+[A-ZÁÉÍÓÚÑ¿].{1,80}$")  # "4. Excepciones" o "4.1 Electrónica"


def limpiar_pypdf(texto):
    """El texto de pypdf → Markdown: sin encabezados ni pies de página, y con los títulos numerados como ##."""
    lineas = []
    for linea in texto.replace("\r", "").splitlines():
        linea = linea.strip()
        if not linea or LETRAS_ESPACIADAS.match(linea) or PIE_DE_PAGINA.search(linea):
            continue
        if TITULO_NUMERADO.match(linea) and not linea.endswith((".", ":", ";", ",")):
            linea = f"## {linea}"                                         # un título no termina en punto
        lineas.append(linea)
    return "\n".join(lineas)


def paginas_a_texto(paginas):
    """Las páginas de pypdf → Markdown, con las secciones que se pueden deducir de los títulos numerados."""
    return limpiar_pypdf("\n".join(p["text"] for p in paginas))


def titulo_de(archivo):
    """El nombre de un archivo → un título legible: 'Politica_de_Devoluciones.pdf' → 'Politica de Devoluciones'."""
    return re.sub(r"[_\s]+", " ", re.sub(r"\.[^.]+$", "", archivo)).strip()


def a_markdown(parser, resultado_json):
    """Lee el resultado de bronze según el parser que lo produjo → (título, Markdown)."""
    resultado = json.loads(resultado_json)
    if parser == "ai_parse_document":
        return elementos_a_markdown(resultado["document"]["elements"])
    if parser == "pypdf":
        return None, paginas_a_texto(resultado["pages"])
    raise ValueError(f"No sé leer el parser {parser}")


def elegir_parser(disponibles):
    """De los parsers que tiene un documento en bronze, el preferido."""
    for parser in PREFERENCIA_PARSER:
        if parser in disponibles:
            return parser
    raise ValueError(f"Ningún parser conocido entre {sorted(disponibles)}")


def chunks_por_estructura(doc_id, titulo, markdown, tamano=500, solape=50):
    """El Markdown de un documento → chunks que nunca mezclan secciones, con el prefijo [título › sección].

    Si el documento no tiene secciones (por ejemplo, porque vino de pypdf), se corta solo por tamaño.
    """
    por_titulos = MarkdownHeaderTextSplitter(headers_to_split_on=[("##", "seccion")])
    por_tamano = RecursiveCharacterTextSplitter(chunk_size=tamano, chunk_overlap=solape)

    piezas = []
    for seccion in por_titulos.split_text(markdown):
        nombre = seccion.metadata.get("seccion", "")
        texto = re.sub(r"^#\s.*$", "", seccion.page_content, flags=re.M).strip()   # sin la línea del título
        if texto:
            piezas.append((nombre or SIN_SECCION, texto))

    chunks = []
    for nombre, texto in piezas:
        for pedazo in por_tamano.split_text(texto):
            chunks.append({
                "chunk_id": f"{doc_id}-{len(chunks):03d}",
                "doc_id": doc_id,
                "documento": titulo,
                "seccion": nombre,
                "chunk_text": f"[{titulo} › {nombre}]\n{pedazo}",
            })
    return chunks


def doc_id_de(archivo):
    """El nombre de un archivo → un id estable y legible: 'Política de Devoluciones.pdf' → 'politica-de-devoluciones'."""
    base = re.sub(r"\.[^.]+$", "", archivo).lower()
    reemplazos = str.maketrans("áéíóúüñ", "aeiouun")
    base = base.translate(reemplazos)
    return re.sub(r"[^a-z0-9]+", "-", base).strip("-")
