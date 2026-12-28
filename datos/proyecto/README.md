# Caso de la clase: Comercial Andes

**Comercial Andes** es una cadena peruana de tiendas por departamento con tiendas físicas, tienda web y
aplicación. Sus colaboradores atienden todo el día las mismas consultas: el estado de un pedido, si hay stock en
una tienda, hasta cuándo se puede devolver un producto y qué dicen las políticas internas.

El reto de la clase es construir el **copiloto interno de los colaboradores**: un agente que consulta pedidos y
stock, calcula plazos de devolución, responde con las políticas de la empresa y registra solicitudes con la
confirmación del colaborador.

> La empresa, sus clientes y sus políticas son ficticios.

## Lo que hay aquí

```
datos/proyecto/
├── documentos/   3 PDF para el RAG
└── tablas/       vacía: las tablas las genera notebooks/00_setup
```

## Cómo cargarlo

1. **Las tablas:** abre `notebooks/00_setup.ipynb` desde tu Git folder, conéctalo a Serverless y ejecuta todo.
   Crea los esquemas `comercial_andes.tienda` y `comercial_andes.rrhh` con datos generados.
2. **Los documentos:** corre `notebooks/01_ingesta.ipynb` (o el job `ingesta_documentos` del bundle). Carga los PDF de
   `documentos/` y crea el índice.
3. **Las herramientas:** corre `notebooks/02_herramientas.ipynb`. Crea las UC Functions del esquema `tienda`.

### Documentos

| Archivo | Qué contiene |
|---|---|
| `Comercial_Andes_Politica_de_Devoluciones_y_Garantias.pdf` | Plazos de cambio y devolución, excepciones por categoría, reembolsos, garantías y reclamos |
| `Comercial_Andes_Manual_del_Colaborador.pdf` | Ingreso, jornada, atención en tienda, caja, seguridad, conducta, beneficios y canal de denuncias |
| `Comercial_Andes_Politica_de_Vacaciones_y_Permisos.pdf` | Derecho a vacaciones, programación, solicitud, venta, acumulación y permisos |

### Tablas

| Esquema | Tabla | Filas | Qué contiene |
|---|---|---|---|
| `tienda` | `tiendas` | 6 | Tiendas físicas |
| `tienda` | `productos` | 30 | Catálogo con categoría y precio en soles |
| `tienda` | `stock_tienda` | 180 | Unidades de cada producto en cada tienda |
| `tienda` | `clientes` | 40 | Clientes registrados |
| `tienda` | `pedidos` | 150 | Pedidos con canal, estado y fechas |
| `tienda` | `detalle_pedido` | 303 | Productos de cada pedido, una fila por línea |
| `rrhh` | `colaboradores` | 24 | Colaboradores con cargo y tienda |
| `rrhh` | `saldos_vacaciones` | 48 | Días ganados, tomados y pendientes por período |
| `rrhh` | `solicitudes_vacaciones` | 18 | Solicitudes de vacaciones con fechas y estado |

## Casos para probar

| Caso | Qué tiene de interesante |
|---|---|
| Pedido `P-1024` | Televisor entregado: sirve para preguntar hasta cuándo se puede devolver |
| Stock del Televisor Andes Vision 55 en Arequipa | Consulta de stock por tienda |
| «Compré un televisor hace 20 días» | La excepción de 15 días de electrónica |
