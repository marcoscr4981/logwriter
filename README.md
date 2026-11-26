# LogWriter

Biblioteca ligera de registro de eventos (*logging*) para aplicaciones Python, con soporte para salida por consola, archivos de registro y rotación automática.

LogWriter está desarrollada utilizando exclusivamente la biblioteca estándar de Python, por lo que **no requiere instalar dependencias externas**.

Su principal objetivo es proporcionar un sistema de registro sencillo, configurable y reutilizable que pueda incorporarse a cualquier proyecto copiando un único archivo.

## Características

- Registro de mensajes en cinco niveles: `DEBUG`, `INFO`, `WARNING`, `ERROR` y `CRITICAL`.
- Salida por consola con colores ANSI según el nivel del mensaje.
- Escritura de registros en archivos `.log`.
- Rotación automática de archivos cuando alcanzan el tamaño máximo configurado.
- Número configurable de copias de seguridad.
- Configuración independiente de los destinos de registro.
- Identificación de la función y línea desde la que se genera cada mensaje.
- Normalización de nombres de archivos, incluyendo caracteres Unicode.
- Creación automática del directorio de registros.
- Soporte para gestores de contexto mediante `with`.
- Cierre explícito de los handlers.
- Validación de parámetros y gestión de errores.
- Sin dependencias externas.

## Requisitos

- Python 3.10 o superior.
- Compatible con los sistemas operativos soportados por Python, teniendo en cuenta las limitaciones de la terminal para mostrar colores ANSI.

## Instalación

LogWriter no necesita instalación mediante `pip`.

Descarga el archivo `logwriter.py` y cópialo dentro del proyecto donde quieras utilizarlo.

Ejemplo de estructura:

```text
mi_proyecto/
├── main.py
└── logwriter.py
```

Después, importa la clase:

```python
from logwriter import LogWriter
```

También puedes copiar el paquete completo, incluyendo su archivo `__init__.py`, si prefieres organizarlo como un módulo independiente.

## Uso básico

### Registro por consola

```python
from logwriter import LogWriter

logger = LogWriter("mi_aplicacion")

logger.debug("Mensaje de depuración")
logger.info("Mensaje informativo")
logger.warning("Mensaje de advertencia")
logger.error("Mensaje de error")
logger.critical("Mensaje de error crítico")

logger.close()
```

Por defecto, LogWriter muestra los registros en consola y utiliza el nivel `DEBUG`.

Cada nivel se representa mediante un color diferente:

| Nivel | Color |
|---|---|
| DEBUG | Magenta |
| INFO | Cian |
| WARNING | Amarillo |
| ERROR | Rojo |
| CRITICAL | Rojo intenso |

Ejemplo de salida:

```text
[DEBUG] (<module>) Mensaje de depuración
[INFO] (<module>) Mensaje informativo
[WARNING] (<module>) Mensaje de advertencia
[ERROR] (<module>) Mensaje de error
[CRITICAL] (<module>) Mensaje de error crítico

[DEBUG] (main.py.py:10 - <module>) Mensaje de depuración
[INFO] (main.py.py:11 - <module>) Mensaje informativo
[WARNING] (main.py.py:12 - <module>) Mensaje de advertencia
[ERROR] (main.py.py:13 - <module>) Mensaje de error
[CRITICAL] (main.py.py:14 - <module>) Mensaje de error crítico
```

Los mensajes aparecen coloreados en las terminales compatibles con ANSI.

### Registro en archivos

Para almacenar los mensajes en archivos, habilita el parámetro `file`.

```python
from logwriter import LogWriter

logger = LogWriter(
    log_name="mi_aplicacion",
    screen=False,
    file=True
)

logger.info("Aplicación iniciada")
logger.error("Se ha producido un error")

logger.close()
```

Se creará automáticamente el directorio `logs` y el archivo correspondiente:

```text
mi_proyecto/
├── main.py
├── logwriter.py
└── logs/
    └── mi_aplicacion.log
```

El formato de los registros almacenados en archivos es:

```text
FECHA::NIVEL::ARCHIVO::FUNCIÓN::LÍNEA::MENSAJE
```

Ejemplo:

```text
2026-11-26 16:27:29,945::DEBUG::main.py::<module>::10::Mensaje de depuración
2026-11-26 16:27:29,946::INFO::main.py::<module>::11::Mensaje informativo
2026-11-26 16:27:29,946::WARNING::main.py::<module>::12::Mensaje de advertencia
2026-11-26 16:27:29,946::ERROR::main.py::<module>::13::Mensaje de error
2026-11-26 16:27:29,946::CRITICAL::main.py::<module>::14::Mensaje de error crítico
```

El número de línea y el nombre de la función corresponden al lugar desde el que se llama al método de registro.

Cuando la llamada se realiza fuera de una función, Python identifica el contexto como `<module>`.

### Consola y archivo simultáneamente

Es posible habilitar ambos destinos:

```python
logger = LogWriter(
    log_name="mi_aplicacion",
    screen=True,
    file=True
)
```

De esta forma, los mensajes se muestran en consola y se almacenan en el archivo de registro.

## Niveles de registro

LogWriter proporciona cinco constantes para configurar el nivel mínimo de los mensajes registrados.

| Constante | Valor |
|---|---:|
| `LogWriter.DEBUG` | 10 |
| `LogWriter.INFO` | 20 |
| `LogWriter.WARNING` | 30 |
| `LogWriter.ERROR` | 40 |
| `LogWriter.CRITICAL` | 50 |

Ejemplo:

```python
logger = LogWriter(
    log_name="mi_aplicacion",
    level=LogWriter.WARNING
)

logger.debug("Este mensaje no se mostrará")
logger.info("Este mensaje tampoco")
logger.warning("Este mensaje sí se mostrará")
logger.error("Este mensaje también")

logger.close()
```

El nivel configurado determina el nivel mínimo que se registrará.

Por defecto, se utiliza `LogWriter.DEBUG`.

## Configuración del directorio

Puedes seleccionar un directorio personalizado utilizando `pathlib.Path`.

```python
from pathlib import Path
from logwriter import LogWriter

logger = LogWriter(
    log_name="mi_aplicacion",
    file=True,
    log_directory=Path("data/logs")
)

logger.info("Registro almacenado en un directorio personalizado")

logger.close()
```

Si el directorio no existe, LogWriter intentará crearlo automáticamente.

## Rotación de archivos

LogWriter utiliza `RotatingFileHandler` de la biblioteca estándar de Python.

Cuando un archivo alcanza el tamaño máximo configurado, se realiza una rotación y se conservan las copias de seguridad indicadas.

```python
logger = LogWriter(
    log_name="mi_aplicacion",
    file=True,
    max_file_size=1_048_576,
    backup_count=5
)
```

En este ejemplo:

- El tamaño máximo configurado es de 1 MiB.
- Se conservan hasta cinco archivos de respaldo.
- Los registros antiguos se eliminan conforme se supera el número de copias configurado.

Ejemplo de archivos:

```text
logs/
├── mi_aplicacion.log
├── mi_aplicacion.log.1
├── mi_aplicacion.log.2
├── mi_aplicacion.log.3
├── mi_aplicacion.log.4
└── mi_aplicacion.log.5
```

El archivo `.log` contiene los registros actuales y los archivos numerados corresponden a las copias anteriores.

## Gestor de contexto

Se recomienda utilizar LogWriter mediante `with` cuando sea posible.

```python
from logwriter import LogWriter

with LogWriter(
    log_name="mi_aplicacion",
    screen=True,
    file=True
) as logger:
    logger.info("Iniciando proceso")
    logger.debug("Ejecutando operaciones")
    logger.info("Proceso finalizado")
```

Al finalizar el bloque, LogWriter cierra automáticamente los handlers.

El cierre también se realiza si se produce una excepción dentro del bloque.

## Cierre manual

Cuando no se utiliza un gestor de contexto, los recursos pueden liberarse mediante `close()`.

```python
logger = LogWriter("mi_aplicacion")

logger.info("Mensaje de prueba")

logger.close()
```

Una vez cerrado el logger, no se permite registrar nuevos mensajes.

```python
from logwriter import LogWriter, LogWriterError

logger = LogWriter("mi_aplicacion")
logger.close()

try:
    logger.info("Mensaje después del cierre")
except LogWriterError as e:
    print(e)
```

El método `close()` puede invocarse varias veces sin intentar cerrar nuevamente los handlers.

## Parámetros de configuración

| Parámetro | Tipo | Valor predeterminado | Descripción |
|---|---|---|---|
| `log_name` | `str` | Obligatorio | Nombre del registro |
| `screen` | `bool` | `True` | Habilita la consola |
| `file` | `bool` | `False` | Habilita el archivo |
| `log_directory` | `Path \| None` | `None` | Directorio de registros; utiliza `logs` por defecto |
| `max_file_size` | `int` | `5_242_880` | Tamaño máximo en bytes (5 MiB) |
| `backup_count` | `int` | `3` | Número de copias de seguridad |
| `level` | `int` | `LogWriter.DEBUG` | Nivel mínimo de registro |

**Consideraciones:**

- Debe habilitarse al menos uno de los destinos (`screen` o `file`).
- `max_file_size` debe ser mayor que cero.
- `backup_count` debe ser mayor o igual que uno.
- `level` debe corresponder a uno de los cinco niveles admitidos.
- `log_directory` debe ser un objeto `Path` o `None`.

## Normalización de nombres

LogWriter normaliza automáticamente el nombre proporcionado para generar un archivo válido.

Por ejemplo:

```python
logger = LogWriter(
    log_name="Mi Aplicación",
    file=True
)
```

El archivo generado será:

```text
logs/mi_aplicacion.log
```

La normalización contempla espacios, caracteres Unicode, caracteres no admitidos y nombres reservados de Windows.

Los nombres normalizados tienen una longitud máxima de 200 caracteres.

Ten en cuenta que dos nombres originales diferentes pueden producir el mismo nombre normalizado.

## Limitaciones

- Los colores ANSI pueden no visualizarse correctamente en determinadas terminales.
- La salida por consola utiliza códigos ANSI incluso cuando se redirige a un archivo.
- La rotación de archivos no está diseñada para que varios procesos independientes escriban simultáneamente sobre un mismo archivo.
- Dos instancias que utilicen el mismo archivo pueden interferir durante la rotación.
- No es posible reutilizar una instancia después de cerrarla; debe crearse otra.

## Pruebas

El proyecto utiliza `unittest`, incluido en la biblioteca estándar de Python.

Para ejecutar la batería completa de pruebas desde la raíz del repositorio:

```bash
python -m unittest discover -s tests -v
```

La versión actual ha superado **84 pruebas unitarias**, que incluyen validación de parámetros, normalización, registro, rotación, gestión de contexto y cierre de recursos.

## Estructura del proyecto

```text
logwriter/
├── logwriter/
│   ├── __init__.py
│   └── logwriter.py
├── tests/
│   ├── __init__.py
│   └── test_logwriter.py
├── README.md
├── CHANGELOG.md
└── LICENSE
```

Para utilizar LogWriter en otro proyecto no es necesario copiar el repositorio completo. Basta con incorporar `logwriter.py`.

## Licencia

ste proyecto se distribuye bajo los términos indicados en el archivo `LICENSE`.

## Versión

**1.0.0** — Primera versión estable prevista.