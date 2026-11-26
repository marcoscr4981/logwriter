import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import re
import unicodedata
from types import TracebackType
from typing import ClassVar


COLORS: dict[str, str] = {
    "debug": "\033[0;35m",
    "info": "\033[0;36m",
    "warning": "\033[0;33m",
    "error": "\033[0;31m",
    "critical": "\033[1;31m",
    "reset": "\033[0m",
}


class LogWriterError(Exception):
    """Excepción para los errores relacionados con LogWriter."""


def normalize_log_name(name: str) -> str:
    """Normaliza un nombre para utilizarlo en archivos y directorios.

    Args:
        name (str): Nombre que se desea normalizar.

    Returns:
        str: Nombre normalizado.

    Raises:
        ValueError: Si el nombre normalizado no es válido.
    """
    reserved_names: set[str] = {
        "con", "prn", "aux", "nul",
        *(f"com{i}" for i in range(1, 10)),
        *(f"lpt{i}" for i in range(1, 10)),
    }

    normalized: str = (
        unicodedata.normalize("NFKD", name)
        .encode("ascii", "ignore")
        .decode("ascii")
    )

    normalized = re.sub(r"\s+", "_", normalized.lower().strip())
    normalized = re.sub(r"[^a-z0-9_.-]", "", normalized)
    normalized = re.sub(r"_+", "_", normalized)
    normalized = normalized.strip("._")

    if not normalized:
        raise ValueError("El nombre del log no puede estar vacío")

    # Limitar la longitud del nombre.
    normalized = normalized[:200].rstrip("._")

    # Evitar nombres reservados de Windows.
    if normalized.split(".")[0] in reserved_names:
        normalized = f"{normalized[:196].rstrip('._')}_log"

    return normalized


def ensure_log_directory(directory_path: Path) -> None:
    """Comprueba que el directorio de registros existe y lo crea si es necesario.

    Args:
        directory_path (Path): Ruta del directorio de registros.

    Raises:
        NotADirectoryError: Si la ruta existe, pero no es un directorio.
        PermissionError: Si no hay permisos para crear el directorio.
        OSError: Si ocurre un error del sistema de archivos.
    """
    directory_path.mkdir(parents=True, exist_ok=True)


class ColorFormatter(logging.Formatter):
    """Aplica colores ANSI a los niveles de registro en consola."""

    def format(self, record: logging.LogRecord) -> str:
        """Formatea un registro aplicando el color correspondiente.

        Args:
            record (logging.LogRecord): Registro que se desea formatear.

        Returns:
            str: Mensaje formateado con códigos ANSI.
        """
        message: str = super().format(record)

        color: str = COLORS.get(
            record.levelname.lower(),
            ""
        )

        if not color:
            return message

        return f"{color}{message}{COLORS['reset']}"


class LogWriter:

    """Sistema de registro para aplicaciones Python."""

    DEBUG: ClassVar[int] = logging.DEBUG
    INFO: ClassVar[int] = logging.INFO
    WARNING: ClassVar[int] = logging.WARNING
    ERROR: ClassVar[int] = logging.ERROR
    CRITICAL: ClassVar[int] = logging.CRITICAL

    def __init__(
        self,
        log_name: str,
        screen: bool = True,
        file: bool = False,
        log_directory: Path | None = None,
        max_file_size: int = 5_242_880,
        backup_count: int = 3,
        level: int = DEBUG
    ) -> None:
        """Inicializa y configura el sistema de registro.

        Args:
            log_name (str): Nombre identificativo del registro.
            screen (bool): Habilita la salida por consola.
            file (bool): Habilita la escritura en archivo.
            log_directory (Path | None): Directorio de los registros.
            max_file_size (int): Tamaño máximo de cada archivo en bytes.
            backup_count (int): Número de copias de seguridad.
            level (int): Nivel de registro.

        Raises:
            TypeError: Si algún parámetro tiene un tipo incorrecto.
            ValueError: Si algún parámetro tiene un valor inválido.
            OSError: Si falla la configuración del archivo.
        """
        if not isinstance(log_name, str):
            raise TypeError("El nombre del log debe ser una cadena de texto")

        if not isinstance(screen, bool):
            raise TypeError("El parámetro screen debe ser booleano")

        if not isinstance(file, bool):
            raise TypeError("El parámetro file debe ser booleano")

        if not screen and not file:
            raise ValueError("Debe habilitarse al menos un destino de registro")

        if log_directory is not None and not isinstance(log_directory, Path):
            raise TypeError("El directorio debe ser un objeto Path o None")

        if type(max_file_size) is not int:
            raise TypeError("El tamaño máximo debe ser un número entero")

        if max_file_size <= 0:
            raise ValueError("El tamaño máximo debe ser mayor que cero")

        if type(backup_count) is not int:
            raise TypeError("El número de copias debe ser un entero")

        if backup_count < 1:
            raise ValueError("El número de copias de seguridad debe ser mayor que cero")

        if type(level) is not int:
            raise TypeError("El nivel de registro debe ser un número entero")

        if level not in (
            self.DEBUG,
            self.INFO,
            self.WARNING,
            self.ERROR,
            self.CRITICAL
        ):
            raise ValueError(
                "El nivel de registro debe ser 10 (DEBUG), 20 (INFO), "
                "30 (WARNING), 40 (ERROR) o 50 (CRITICAL)"
            )

        self.log_name: str = normalize_log_name(log_name)
        self.screen: bool = screen
        self.file: bool = file
        self.log_directory: Path = (
            log_directory if log_directory is not None else Path("logs")
        )
        self.max_file_size: int = max_file_size
        self.backup_count: int = backup_count
        self.level: int = level

        self._closed: bool = False

        try:
            self._configure_logger()
        except Exception:
            if hasattr(self, "_logger"):
                try:
                    self.close()
                except Exception:
                    pass
            raise


    def __enter__(self) -> "LogWriter":
        """Devuelve la instancia al iniciar el gestor de contexto."""
        return self


    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Cierra los handlers al finalizar el gestor de contexto."""
        self.close()


    def _configure_logger(self) -> None:
        """Configura el sistema de registro."""
        self._logger: logging.Logger = logging.Logger(
            name=self.log_name,
            level=self.level
            )

        self._logger.propagate = False

        if self.screen:
            self._screen()

        if self.file:
            self._file()


    def _screen(self) -> None:
        """Configura la salida de registros por consola."""
        pattern: str = (
            "[%(levelname)s] (%(filename)s:%(lineno)d - %(funcName)s) %(message)s"
        )

        handler: logging.StreamHandler = logging.StreamHandler()
        formatter: ColorFormatter = ColorFormatter(pattern)

        handler.setFormatter(formatter)
        self._logger.addHandler(handler)


    def _file(self) -> None:
        """Configura la escritura y rotación de archivos de registro."""
        pattern: str = (
            "%(asctime)s::%(levelname)s::%(filename)s::"
            "%(funcName)s::%(lineno)d::%(message)s"
        )

        log_file_path: Path = self.log_directory / f"{self.log_name}.log"

        ensure_log_directory(self.log_directory)

        handler: RotatingFileHandler = RotatingFileHandler(
            filename=log_file_path,
            mode="a",
            maxBytes=self.max_file_size,
            backupCount=self.backup_count,
            encoding="utf-8",
        )

        formatter: logging.Formatter = logging.Formatter(pattern)

        handler.setFormatter(formatter)
        self._logger.addHandler(handler)


    def _check_closed(self) -> None:
        """Comprueba que el logger no esté cerrado.

        Raises:
            LogWriterError: Si el logger ya está cerrado.
        """
        if self._closed:
            raise LogWriterError("No se pueden registrar mensajes en un logger cerrado")


    def close(self) -> None:
        """Cierra y elimina todos los handlers del logger.

        Intenta cerrar todos los handlers aunque alguno genere una excepción.

        Raises:
            Exception: Primera excepción producida al cerrar alguno de los handlers.
        """
        if self._closed:
            return

        first_error: Exception | None = None

        try:
            for handler in self._logger.handlers[:]:
                self._logger.removeHandler(handler)

                try:
                    handler.close()
                except Exception as e:
                    if first_error is None:
                        first_error = e
        finally:
            self._closed = True

        if first_error is not None:
            raise first_error


    def debug(self, message: str) -> None:
        """Registra un mensaje de depuración."""
        self._check_closed()
        self._logger.debug(message, stacklevel=2)


    def info(self, message: str) -> None:
        """Registra un mensaje informativo."""
        self._check_closed()
        self._logger.info(message, stacklevel=2)


    def warning(self, message: str) -> None:
        """Registra un mensaje advertencia."""
        self._check_closed()
        self._logger.warning(message, stacklevel=2)


    def error(self, message: str) -> None:
        """Registra un mensaje de error."""
        self._check_closed()
        self._logger.error(message, stacklevel=2)


    def critical(self, message: str) -> None:
        """Registra un mensaje de un error crítico."""
        self._check_closed()
        self._logger.critical(message, stacklevel=2)

