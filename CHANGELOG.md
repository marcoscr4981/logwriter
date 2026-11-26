# Registro de cambios

Todos los cambios importantes de LogWriter se documentarán en este archivo.

El formato está basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto sigue [Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

### Añadido

## [1.0.0] - 2026-11-26

### Añadido

- Sistema de registro de eventos para aplicaciones Python, sin dependencias externas.
- Cinco niveles de registro: `DEBUG`, `INFO`, `WARNING`, `ERROR` y `CRITICAL`.
- Constantes públicas para configurar los niveles mediante `LogWriter.DEBUG`, `LogWriter.INFO`, etc.
- Salida por consola con colores ANSI según el nivel de registro.
- Escritura de registros en archivos `.log`.
- Formato de consola con nivel, archivo de origen, número de línea, función y mensaje.
- Formato de archivo con fecha, nivel, archivo de origen, función, número de línea y mensaje, utilizando `::` como separador.
- Rotación automática de archivos mediante `RotatingFileHandler`.
- Configuración del tamaño máximo de archivo y del número de copias de seguridad.
- Configuración independiente de los destinos de consola y archivo.
- Creación automática del directorio de registros.
- Normalización de nombres con soporte Unicode, caracteres no permitidos y nombres reservados de Windows.
- Validación de parámetros de configuración.
- Excepción personalizada `LogWriterError`.
- Cierre explícito y seguro de los handlers mediante `close()`.
- Protección frente al registro de mensajes después del cierre.
- Soporte para gestores de contexto mediante `with`.
- Limpieza de recursos ante errores de inicialización.
- Batería de 84 pruebas unitarias con `unittest`.
- Documentación de instalación, configuración y uso en `README.md`.

---

[Sin publicar]: https://github.com/marcoscr4981/logwriter/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/marcoscr4981/logwriter/releases/tag/v1.0.0