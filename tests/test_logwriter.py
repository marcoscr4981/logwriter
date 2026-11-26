from io import StringIO
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import tempfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from logwriter import LogWriter
from logwriter.logwriter import (
    COLORS,
    ColorFormatter,
    ensure_log_directory,
    LogWriterError,
    normalize_log_name
    )


class TestNormalizeLogName(unittest.TestCase):
    """Pruebas de normalización de nombres de registros."""

    def test_valid_names(self) -> None:
        """Comprueba la normalización de nombres válidos."""
        cases: dict[str, str] = {
            "Aplicacion": "aplicacion",
            "Mi Aplicacion": "mi_aplicacion",
            "Mi   Aplicacion": "mi_aplicacion",
            "LOG_PRINCIPAL": "log_principal",
            "Servidor-Web": "servidor-web",
            "app.log": "app.log",
            "  Aplicacion  ": "aplicacion",
        }

        for name, expected in cases.items():
            with self.subTest(name=name):
                self.assertEqual(normalize_log_name(name), expected)

    def test_special_characters(self) -> None:
        """Comprueba la normalización de caracteres especiales."""
        cases: dict[str, str] = {
            "Aplicación": "aplicacion",
            "Información": "informacion",
            "Año 2026": "ano_2026",
            "Gestión de usuarios": "gestion_de_usuarios",
            "Log@Principal!": "logprincipal",
            "Mi/Aplicacion": "miaplicacion",
            "Mi\\Aplicacion": "miaplicacion",
            "___Aplicacion___": "aplicacion",
            "...Aplicacion...": "aplicacion",
        }

        for name, expected in cases.items():
            with self.subTest(name=name):
                self.assertEqual(normalize_log_name(name), expected)

    def test_reserved_names(self) -> None:
        """Comprueba los nombres reservados de Windows."""
        cases: tuple[str, ...] = (
            "CON",
            "PRN",
            "AUX",
            "NUL",
            "COM1",
            "COM9",
            "LPT1",
            "LPT9",
            "CON.txt",
            "PRN.log",
        )

        for name in cases:
            with self.subTest(name=name):
                expected: str = f"{name.lower()}_log"

                self.assertEqual(normalize_log_name(name), expected)

    def test_empty_names(self) -> None:
        """Comprueba que los nombres vacíos generan un error."""
        cases: tuple[str, ...] = (
            "",
            " ",
            "   ",
            "...",
            "___",
            "@#$%",
        )

        for name in cases:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    normalize_log_name(name)

    def test_maximum_length(self) -> None:
        """Comprueba el límite máximo de 200 caracteres."""
        name: str = "a" * 250

        result: str = normalize_log_name(name)

        self.assertEqual(len(result), 200)
        self.assertEqual(result, "a" * 200)

    def test_maximum_length_with_trailing_characters(self) -> None:
        """Comprueba que no quedan separadores al final del nombre."""
        name: str = ("a" * 199) + "_" + ("b" * 50)

        result: str = normalize_log_name(name)

        self.assertEqual(result, "a" * 199)
        self.assertFalse(result.endswith(("_", ".")))

    def test_maximum_length(self) -> None:
        """Comprueba que el nombre no supera los 200 caracteres."""
        name = "a" * 250

        result = normalize_log_name(name)

        self.assertEqual(len(result), 200)
        self.assertEqual(result, "a" * 200)


    def test_reserved_names(self) -> None:
        """Comprueba los nombres reservados de Windows."""
        reserved_names = [
            "CON", "PRN", "AUX", "NUL",
            "COM1", "COM9", "LPT1", "LPT9",
            "con.txt", "COM1.log",
        ]

        for name in reserved_names:
            with self.subTest(name=name):
                result = normalize_log_name(name)

                self.assertTrue(result.endswith("_log"))
                self.assertLessEqual(len(result), 200)


    def test_unicode_reserved_names(self) -> None:
        """Comprueba nombres reservados con caracteres Unicode."""
        cases = {
            "COM¹": "com1_log",
            "LPT¹": "lpt1_log",
            "CÓN": "con_log",
        }

        for name, expected in cases.items():
            with self.subTest(name=name):
                self.assertEqual(
                    normalize_log_name(name),
                    expected
                )


    def test_truncation_removes_trailing_dots(self) -> None:
        """Comprueba que el truncamiento elimina puntos finales."""
        name = "a" * 199 + "." + "b" * 50

        result = normalize_log_name(name)

        self.assertEqual(result, "a" * 199)
        self.assertFalse(result.endswith("."))


class TestEnsureLogDirectory(unittest.TestCase):
    """Pruebas de creación de directorios de registros."""

    def test_create_directory(self) -> None:
        """Comprueba que se crea un directorio inexistente."""
        with tempfile.TemporaryDirectory() as temp_dir:
            directory_path: Path = Path(temp_dir) / "logs"

            ensure_log_directory(directory_path)

            self.assertTrue(directory_path.is_dir())

    def test_existing_directory(self) -> None:
        """Comprueba que se acepta un directorio existente."""
        with tempfile.TemporaryDirectory() as temp_dir:
            directory_path: Path = Path(temp_dir)

            ensure_log_directory(directory_path)

            self.assertTrue(directory_path.is_dir())

    def test_create_nested_directories(self) -> None:
        """Comprueba que se crean directorios intermedios."""
        with tempfile.TemporaryDirectory() as temp_dir:
            directory_path: Path = Path(temp_dir) / "logs" / "app"

            ensure_log_directory(directory_path)

            self.assertTrue(directory_path.is_dir())

    def test_path_is_file(self) -> None:
        """Comprueba que se rechaza una ruta que corresponde a un archivo."""
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path: Path = Path(temp_dir) / "logs"
            file_path.touch()

            with self.assertRaises(FileExistsError):
                ensure_log_directory(file_path)


class TestColorFormatter(unittest.TestCase):
    """Pruebas del formateador de colores ANSI."""

    def test_colors_by_level(self) -> None:
        """Comprueba que se aplica el color correspondiente a cada nivel."""
        cases: dict[int, str] = {
            logging.DEBUG: "debug",
            logging.INFO: "info",
            logging.WARNING: "warning",
            logging.ERROR: "error",
            logging.CRITICAL: "critical",
        }

        formatter = ColorFormatter("[%(levelname)s] %(message)s")

        for level, color_name in cases.items():
            with self.subTest(level=level):
                record = logging.LogRecord(
                    name="test",
                    level=level,
                    pathname=__file__,
                    lineno=1,
                    msg="Mensaje de prueba",
                    args=(),
                    exc_info=None,
                )

                result = formatter.format(record)

                self.assertTrue(result.startswith(COLORS[color_name]))
                self.assertTrue(result.endswith(COLORS["reset"]))
                self.assertIn("Mensaje de prueba", result)

    def test_unknown_level(self) -> None:
        """Comprueba que un nivel desconocido no recibe colores."""
        formatter = ColorFormatter("%(message)s")

        record = logging.LogRecord(
            name="test",
            level=35,
            pathname=__file__,
            lineno=1,
            msg="Mensaje personalizado",
            args=(),
            exc_info=None,
        )

        result = formatter.format(record)

        self.assertEqual(result, "Mensaje personalizado")

    def test_original_message_unchanged(self) -> None:
        """Comprueba que el formateador no modifica el mensaje original."""
        formatter = ColorFormatter("%(message)s")

        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="Mensaje original",
            args=(),
            exc_info=None,
        )

        formatter.format(record)

        self.assertEqual(record.msg, "Mensaje original")


class TestLogWriterHandlers(unittest.TestCase):
    """Pruebas de configuración y cierre de handlers."""

    def test_screen_only(self) -> None:
        """Comprueba que se configura únicamente la consola."""
        logger = LogWriter(
            log_name="test_screen",
            screen=True,
            file=False,
        )

        try:
            self.assertEqual(len(logger._logger.handlers), 1)

            handler = logger._logger.handlers[0]

            self.assertIs(type(handler), logging.StreamHandler)
            self.assertIsInstance(handler.formatter, ColorFormatter)
        finally:
            logger.close()

    def test_file_only(self) -> None:
        """Comprueba que se configura únicamente el archivo."""
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            logger = LogWriter(
                log_name="test_file",
                screen=False,
                file=True,
                log_directory=directory,
            )

            try:
                self.assertEqual(len(logger._logger.handlers), 1)

                handler = logger._logger.handlers[0]

                self.assertIsInstance(handler, RotatingFileHandler)
                self.assertTrue((directory / "test_file.log").is_file())
            finally:
                logger.close()

    def test_screen_and_file(self) -> None:
        """Comprueba que se configuran ambos destinos."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger = LogWriter(
                log_name="test_both",
                screen=True,
                file=True,
                log_directory=Path(temp_dir),
            )

            try:
                handlers = logger._logger.handlers

                self.assertEqual(len(handlers), 2)

                self.assertTrue(
                    any(
                        type(handler) is logging.StreamHandler
                        for handler in handlers
                    )
                )

                self.assertTrue(
                    any(
                        isinstance(handler, RotatingFileHandler)
                        for handler in handlers
                    )
                )
            finally:
                logger.close()

    def test_no_directory_when_file_disabled(self) -> None:
        """Comprueba que no se crea un directorio si no se escribe en archivo."""
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir) / "logs"

            logger = LogWriter(
                log_name="test_console",
                screen=True,
                file=False,
                log_directory=directory,
            )

            try:
                self.assertFalse(directory.exists())
            finally:
                logger.close()

    def test_logger_instances_are_independent(self) -> None:
        """Comprueba que dos instancias no comparten logger ni handlers."""
        logger1 = LogWriter("same_name", screen=True, file=False)
        logger2 = LogWriter("same_name", screen=True, file=False)

        try:
            self.assertIsNot(logger1._logger, logger2._logger)

            self.assertIsNot(
                logger1._logger.handlers[0],
                logger2._logger.handlers[0],
            )
        finally:
            logger1.close()
            logger2.close()

    def test_close_handlers(self) -> None:
        """Comprueba que close elimina los handlers del logger."""
        logger = LogWriter("test_close", screen=True, file=False)

        self.assertEqual(len(logger._logger.handlers), 1)

        logger.close()

        self.assertEqual(len(logger._logger.handlers), 0)

    def test_file_handler_closed(self) -> None:
        """Comprueba que el archivo se cierra correctamente."""
        with tempfile.TemporaryDirectory() as temp_dir:
            logger = LogWriter(
                log_name="test_close_file",
                screen=False,
                file=True,
                log_directory=Path(temp_dir),
            )

            handler = logger._logger.handlers[0]

            self.assertIsInstance(handler, RotatingFileHandler)
            self.assertIsNotNone(handler.stream)

            logger.close()

            self.assertIsNone(handler.stream)

    @patch.object(LogWriter, "_file", side_effect=PermissionError("Sin permisos"))
    @patch.object(LogWriter, "close")
    def test_cleanup_on_configuration_error(
        self,
        mock_close,
        mock_file,
    ) -> None:
        """Comprueba que se limpian los recursos si falla la configuración."""
        with self.assertRaises(PermissionError):
            LogWriter(
                log_name="test_error",
                screen=True,
                file=True,
            )

        mock_file.assert_called_once()
        mock_close.assert_called_once()


class TestLogWriterConstructor(unittest.TestCase):
    """Pruebas de validación del constructor de LogWriter."""

    def test_invalid_log_name_type(self) -> None:
        """Rechaza nombres que no sean cadenas de texto."""
        with self.assertRaises(TypeError):
            LogWriter(log_name=123)

    def test_empty_log_name(self) -> None:
        """Rechaza nombres vacíos o sin caracteres válidos."""
        for name in ("", "   ", "!!!"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    LogWriter(log_name=name)

    def test_invalid_screen_type(self) -> None:
        """Rechaza valores no booleanos para screen."""
        with self.assertRaises(TypeError):
            LogWriter(log_name="test", screen=1)

    def test_invalid_file_type(self) -> None:
        """Rechaza valores no booleanos para file."""
        with self.assertRaises(TypeError):
            LogWriter(log_name="test", file="True")

    def test_no_output_destination(self) -> None:
        """Exige al menos un destino de registro."""
        with self.assertRaises(ValueError):
            LogWriter(
                log_name="test",
                screen=False,
                file=False,
            )

    def test_invalid_directory_type(self) -> None:
        """Rechaza directorios que no sean Path o None."""
        with self.assertRaises(TypeError):
            LogWriter(
                log_name="test",
                log_directory="logs",
            )

    def test_invalid_max_file_size_type(self) -> None:
        """Rechaza tamaños que no sean enteros."""
        for value in (1.5, "1024", True):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    LogWriter(
                        log_name="test",
                        max_file_size=value,
                    )

    def test_invalid_max_file_size_value(self) -> None:
        """Rechaza tamaños iguales o inferiores a cero."""
        for value in (0, -1, -1024):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    LogWriter(
                        log_name="test",
                        max_file_size=value,
                    )

    def test_invalid_backup_count_type(self) -> None:
        """Rechaza cantidades de copias que no sean enteros."""
        for value in (1.5, "3", True):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    LogWriter(
                        log_name="test",
                        backup_count=value,
                    )

    def test_invalid_backup_count_value(self) -> None:
        """Exige al menos una copia de seguridad."""
        for value in (0, -1, -3):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    LogWriter(
                        log_name="test",
                        backup_count=value,
                    )

    def test_default_values(self) -> None:
        """Comprueba los valores predeterminados."""
        logger = LogWriter(log_name="test")

        try:
            self.assertTrue(logger.screen)
            self.assertFalse(logger.file)
            self.assertEqual(logger.log_directory, Path("logs"))
            self.assertEqual(logger.max_file_size, 5_242_880)
            self.assertEqual(logger.backup_count, 3)
        finally:
            logger.close()

    def test_log_name_normalization(self) -> None:
        """Normaliza el nombre al crear el logger."""
        logger = LogWriter(log_name="Mi Aplicación")

        try:
            self.assertEqual(logger.log_name, "mi_aplicacion")
        finally:
            logger.close()

    def test_default_directory_without_file_creation(self) -> None:
        """No crea el directorio predeterminado si file=False."""
        with TemporaryDirectory() as temp_dir:
            with patch("pathlib.Path.cwd", return_value=Path(temp_dir)):
                # Comprobamos la ausencia de operaciones de escritura
                # sin depender del directorio actual del proceso.
                with patch(
                    "logwriter.logwriter.ensure_log_directory"
                ) as mock_directory:
                    logger = LogWriter(
                        log_name="test",
                        screen=True,
                        file=False,
                    )

                    try:
                        mock_directory.assert_not_called()
                    finally:
                        logger.close()

    def test_create_missing_log_directory(self) -> None:
        """Crea automáticamente directorios inexistentes."""
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir) / "logs" / "app"

            logger = LogWriter(
                log_name="test",
                screen=False,
                file=True,
                log_directory=directory,
            )

            try:
                self.assertTrue(directory.is_dir())
                self.assertTrue((directory / "test.log").is_file())
            finally:
                logger.close()

    def test_cleanup_on_configuration_error(self) -> None:
        """Comprueba que se intenta limpiar si falla la configuración."""
        with patch.object(
            LogWriter,
            "_file",
            side_effect=OSError("Error de configuración")
        ):
            with patch.object(LogWriter, "close") as mock_close:
                with self.assertRaisesRegex(
                    OSError, "Error de configuración"
                ):
                    LogWriter(
                        log_name="test_cleanup",
                        screen=True,
                        file=True
                    )

                mock_close.assert_called_once()


    def test_original_error_preserved_when_cleanup_fails(self) -> None:
        """Comprueba que se conserva el error original si falla el cierre."""
        with patch.object(
            LogWriter,
            "_file",
            side_effect=OSError("Error de configuración")
        ):
            with patch.object(
                LogWriter,
                "close",
                side_effect=RuntimeError("Error de cierre")
            ) as mock_close:
                with self.assertRaisesRegex(
                    OSError, "Error de configuración"
                ):
                    LogWriter(
                        log_name="test_cleanup",
                        screen=True,
                        file=True
                    )

                mock_close.assert_called_once()

    def test_log_level_constants(self) -> None:
        """Comprueba que las constantes coinciden con logging."""
        levels = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL,
        }

        for name, expected in levels.items():
            with self.subTest(level=name):
                self.assertEqual(
                    getattr(LogWriter, name),
                    expected
                )

    def test_constructor_with_level_constants(self) -> None:
        """Comprueba que el constructor acepta las constantes de LogWriter."""
        levels = (
            LogWriter.DEBUG,
            LogWriter.INFO,
            LogWriter.WARNING,
            LogWriter.ERROR,
            LogWriter.CRITICAL,
        )

        for level in levels:
            with self.subTest(level=level):
                with LogWriter(
                    log_name="test_level_constants",
                    level=level
                ) as logger:
                    self.assertEqual(logger.level, level)
                    self.assertEqual(logger._logger.level, level)


class TestLogWriterMessages(unittest.TestCase):
    """Pruebas de los métodos públicos de registro."""

    def setUp(self) -> None:
        """Prepara el logger para cada prueba."""
        self.temp_dir = TemporaryDirectory()

        self.logger = LogWriter(
            log_name="test_messages",
            screen=False,
            file=True,
            log_directory=Path(self.temp_dir.name),
        )

        self.records: list[logging.LogRecord] = []

        self.handler = logging.Handler()
        self.handler.emit = self.records.append

        for handler in self.logger._logger.handlers[:]:
            self.logger._logger.removeHandler(handler)
            handler.close()

        self.logger._logger.addHandler(self.handler)


    def tearDown(self) -> None:
        """Libera los recursos después de cada prueba."""
        self.logger.close()
        self.temp_dir.cleanup()

    def tearDown(self) -> None:
        """Libera los recursos después de cada prueba."""
        self.logger.close()

    def test_debug_level(self) -> None:
        """Comprueba el nivel DEBUG."""
        self.logger.debug("Mensaje de depuración")

        self.assertEqual(self.records[0].levelno, logging.DEBUG)

    def test_info_level(self) -> None:
        """Comprueba el nivel INFO."""
        self.logger.info("Mensaje informativo")

        self.assertEqual(self.records[0].levelno, logging.INFO)

    def test_warning_level(self) -> None:
        """Comprueba el nivel WARNING."""
        self.logger.warning("Mensaje de advertencia")

        self.assertEqual(self.records[0].levelno, logging.WARNING)

    def test_error_level(self) -> None:
        """Comprueba el nivel ERROR."""
        self.logger.error("Mensaje de error")

        self.assertEqual(self.records[0].levelno, logging.ERROR)

    def test_critical_level(self) -> None:
        """Comprueba el nivel CRITICAL."""
        self.logger.critical("Mensaje crítico")

        self.assertEqual(self.records[0].levelno, logging.CRITICAL)

    def test_message_content(self) -> None:
        """Comprueba que el contenido del mensaje se conserva."""
        message = "Prueba de contenido del registro"

        self.logger.info(message)

        self.assertEqual(self.records[0].getMessage(), message)

    def test_caller_function_name(self) -> None:
        """Comprueba que se identifica la función que llama al logger."""
        self.logger.info("Comprobando función")

        self.assertEqual(
            self.records[0].funcName,
            "test_caller_function_name",
        )

    def test_caller_line_number(self) -> None:
        """Comprueba que se identifica la línea de llamada."""
        import inspect

        expected_line = inspect.currentframe().f_lineno + 1
        self.logger.info("Comprobando línea")

        self.assertEqual(
            self.records[0].lineno,
            expected_line,
        )

    def test_multiple_messages(self) -> None:
        """Comprueba el registro de varios mensajes consecutivos."""
        self.logger.debug("Primero")
        self.logger.info("Segundo")
        self.logger.error("Tercero")

        self.assertEqual(len(self.records), 3)

        self.assertEqual(
            [record.getMessage() for record in self.records],
            ["Primero", "Segundo", "Tercero"],
        )


class TestLogWriterOutput(unittest.TestCase):
    """Pruebas de escritura real de los registros."""

    def test_console_output(self) -> None:
        """Comprueba la escritura de mensajes en consola."""
        with patch("sys.stderr", new_callable=StringIO) as output:
            logger = LogWriter(
                log_name="test_console",
                screen=True,
                file=False,
            )

            try:
                logger.info("Mensaje de prueba")

                content = output.getvalue()

                self.assertIn("[INFO]", content)
                self.assertIn("Mensaje de prueba", content)
            finally:
                logger.close()

    def test_console_colors(self) -> None:
        """Comprueba los colores de los niveles."""
        with patch("sys.stderr", new_callable=StringIO) as output:
            logger = LogWriter(
                log_name="test_colors",
                screen=True,
                file=False,
            )

            try:
                logger.error("Error de prueba")

                content = output.getvalue()

                self.assertIn(COLORS["error"], content)
                self.assertIn(COLORS["reset"], content)
            finally:
                logger.close()

    def test_file_output(self) -> None:
        """Comprueba la escritura de mensajes en archivo."""
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            logger = LogWriter(
                log_name="test_file",
                screen=False,
                file=True,
                log_directory=directory,
            )

            try:
                logger.info("Mensaje guardado")
            finally:
                logger.close()

            content = (directory / "test_file.log").read_text(
                encoding="utf-8"
            )

            self.assertIn("INFO", content)
            self.assertIn("Mensaje guardado", content)

    def test_file_without_colors(self) -> None:
        """Comprueba que el archivo no contiene códigos ANSI."""
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            logger = LogWriter(
                log_name="test_plain",
                screen=False,
                file=True,
                log_directory=directory,
            )

            try:
                logger.error("Error sin colores")
            finally:
                logger.close()

            content = (directory / "test_plain.log").read_text(
                encoding="utf-8"
            )

            self.assertNotIn("\033[", content)
            self.assertIn("Error sin colores", content)

    def test_console_and_file_output(self) -> None:
        """Comprueba la escritura simultánea en ambos destinos."""
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            with patch("sys.stderr", new_callable=StringIO) as output:
                logger = LogWriter(
                    log_name="test_both",
                    screen=True,
                    file=True,
                    log_directory=directory,
                )

                try:
                    logger.warning("Mensaje simultáneo")
                finally:
                    logger.close()

                console_content = output.getvalue()

            file_content = (directory / "test_both.log").read_text(
                encoding="utf-8"
            )

            self.assertIn("Mensaje simultáneo", console_content)
            self.assertIn("Mensaje simultáneo", file_content)

            self.assertIn(COLORS["warning"], console_content)
            self.assertNotIn("\033[", file_content)

    def test_multiple_file_messages(self) -> None:
        """Comprueba que se guardan varios mensajes consecutivos."""
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            logger = LogWriter(
                log_name="test_multiple",
                screen=False,
                file=True,
                log_directory=directory,
            )

            try:
                logger.debug("Primer mensaje")
                logger.info("Segundo mensaje")
                logger.critical("Tercer mensaje")
            finally:
                logger.close()

            content = (directory / "test_multiple.log").read_text(
                encoding="utf-8"
            )

            self.assertIn("Primer mensaje", content)
            self.assertIn("Segundo mensaje", content)
            self.assertIn("Tercer mensaje", content)


class TestLogWriterRotation(unittest.TestCase):
    """Pruebas de rotación de los archivos de registro."""

    def test_file_rotation(self) -> None:
        """Comprueba que se genera una copia al superar el tamaño máximo."""
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            logger = LogWriter(
                log_name="test_rotation",
                screen=False,
                file=True,
                log_directory=directory,
                max_file_size=200,
                backup_count=3,
            )

            try:
                for i in range(20):
                    logger.info(f"Mensaje de prueba número {i}")
            finally:
                logger.close()

            self.assertTrue(
                (directory / "test_rotation.log.1").is_file()
            )

    def test_backup_filename(self) -> None:
        """Comprueba los nombres de los archivos de respaldo."""
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            logger = LogWriter(
                log_name="test_backup",
                screen=False,
                file=True,
                log_directory=directory,
                max_file_size=200,
                backup_count=3,
            )

            try:
                for i in range(30):
                    logger.info(f"Mensaje de prueba número {i}")
            finally:
                logger.close()

            for i in range(1, 4):
                with self.subTest(backup=i):
                    self.assertTrue(
                        (directory / f"test_backup.log.{i}").is_file()
                    )

    def test_backup_count_limit(self) -> None:
        """Comprueba que no se supera el número de copias permitido."""
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            logger = LogWriter(
                log_name="test_limit",
                screen=False,
                file=True,
                log_directory=directory,
                max_file_size=200,
                backup_count=2,
            )

            try:
                for i in range(50):
                    logger.info(f"Mensaje de prueba número {i}")
            finally:
                logger.close()

            self.assertTrue((directory / "test_limit.log").is_file())
            self.assertTrue((directory / "test_limit.log.1").is_file())
            self.assertTrue((directory / "test_limit.log.2").is_file())

            self.assertFalse(
                (directory / "test_limit.log.3").exists()
            )

    def test_messages_after_rotation(self) -> None:
        """Comprueba que se sigue escribiendo después de una rotación."""
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            logger = LogWriter(
                log_name="test_continue",
                screen=False,
                file=True,
                log_directory=directory,
                max_file_size=200,
                backup_count=3,
            )

            try:
                for i in range(20):
                    logger.info(f"Mensaje de prueba número {i}")

                logger.info("ÚLTIMO MENSAJE")
            finally:
                logger.close()

            content = (directory / "test_continue.log").read_text(
                encoding="utf-8"
            )

            self.assertIn("ÚLTIMO MENSAJE", content)

    def test_messages_preserved(self) -> None:
        """Comprueba que los registros recientes se conservan."""
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            logger = LogWriter(
                log_name="test_preserved",
                screen=False,
                file=True,
                log_directory=directory,
                max_file_size=200,
                backup_count=3,
            )

            try:
                for i in range(20):
                    logger.info(f"Mensaje número {i}")
            finally:
                logger.close()

            log_files = [
                directory / "test_preserved.log",
                *(
                    directory / f"test_preserved.log.{i}"
                    for i in range(1, 4)
                ),
            ]

            content = "".join(
                path.read_text(encoding="utf-8")
                for path in log_files
                if path.exists()
            )

            self.assertIn("Mensaje número 19", content)
            self.assertIn("Mensaje número 18", content)


class TestLogWriterLevel(unittest.TestCase):
    """Pruebas de configuración y filtrado del nivel de registro."""

    def test_default_level(self) -> None:
        """Comprueba que DEBUG es el nivel predeterminado."""
        logger = LogWriter(log_name="test_level")

        try:
            self.assertEqual(logger.level, logging.DEBUG)
            self.assertEqual(logger._logger.level, logging.DEBUG)
        finally:
            logger.close()

    def test_valid_levels(self) -> None:
        """Acepta los cinco niveles de registro."""
        levels = (
            logging.DEBUG,
            logging.INFO,
            logging.WARNING,
            logging.ERROR,
            logging.CRITICAL,
        )

        for level in levels:
            with self.subTest(level=level):
                logger = LogWriter(
                    log_name="test_level",
                    level=level,
                )

                try:
                    self.assertEqual(logger._logger.level, level)
                finally:
                    logger.close()

    def test_invalid_level_type(self) -> None:
        """Rechaza niveles que no sean enteros."""
        for level in ("INFO", 20.0, True, None):
            with self.subTest(level=level):
                with self.assertRaises(TypeError):
                    LogWriter(log_name="test", level=level)

    def test_invalid_level_value(self) -> None:
        """Rechaza niveles numéricos no permitidos."""
        for level in (-10, 0, 15, 25, 60):
            with self.subTest(level=level):
                with self.assertRaises(ValueError):
                    LogWriter(log_name="test", level=level)

    def test_warning_filters_lower_levels(self) -> None:
        """WARNING descarta DEBUG e INFO."""
        with patch("sys.stderr", new_callable=StringIO) as output:
            logger = LogWriter(
                log_name="test_warning",
                level=logging.WARNING,
            )

            try:
                logger.debug("Mensaje DEBUG")
                logger.info("Mensaje INFO")
                logger.warning("Mensaje WARNING")
                logger.error("Mensaje ERROR")
                logger.critical("Mensaje CRITICAL")
            finally:
                logger.close()

            content = output.getvalue()

            self.assertNotIn("Mensaje DEBUG", content)
            self.assertNotIn("Mensaje INFO", content)
            self.assertIn("Mensaje WARNING", content)
            self.assertIn("Mensaje ERROR", content)
            self.assertIn("Mensaje CRITICAL", content)

    def test_critical_only(self) -> None:
        """CRITICAL permite únicamente mensajes críticos."""
        with patch("sys.stderr", new_callable=StringIO) as output:
            logger = LogWriter(
                log_name="test_critical",
                level=logging.CRITICAL,
            )

            try:
                logger.error("Mensaje ERROR")
                logger.critical("Mensaje CRITICAL")
            finally:
                logger.close()

            content = output.getvalue()

            self.assertNotIn("Mensaje ERROR", content)
            self.assertIn("Mensaje CRITICAL", content)

    def test_debug_allows_all_levels(self) -> None:
        """DEBUG permite registrar los cinco niveles."""
        with patch("sys.stderr", new_callable=StringIO) as output:
            logger = LogWriter(
                log_name="test_debug",
                level=logging.DEBUG,
            )

            try:
                logger.debug("Mensaje DEBUG")
                logger.info("Mensaje INFO")
                logger.warning("Mensaje WARNING")
                logger.error("Mensaje ERROR")
                logger.critical("Mensaje CRITICAL")
            finally:
                logger.close()

            content = output.getvalue()

            for level in (
                "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"
            ):
                with self.subTest(level=level):
                    self.assertIn(f"Mensaje {level}", content)


class TestLogWriterContextManager(unittest.TestCase):
    """Pruebas del gestor de contexto de LogWriter."""

    def test_enter_returns_instance(self) -> None:
        """Comprueba que __enter__ devuelve la instancia."""
        with LogWriter(log_name="test_context") as logger:
            self.assertIsInstance(logger, LogWriter)

    def test_handlers_closed_on_exit(self) -> None:
        """Comprueba que los handlers se eliminan al salir."""
        with LogWriter(log_name="test_context") as logger:
            self.assertEqual(len(logger._logger.handlers), 1)

        self.assertEqual(len(logger._logger.handlers), 0)

    def test_file_closed_on_exit(self) -> None:
        """Comprueba que el archivo se cierra automáticamente."""
        with TemporaryDirectory() as temp_dir:
            with LogWriter(
                log_name="test_context",
                screen=False,
                file=True,
                log_directory=Path(temp_dir),
            ) as logger:
                handler = logger._logger.handlers[0]
                logger.info("Mensaje de prueba")

                self.assertIsNotNone(handler.stream)

            self.assertIsNone(handler.stream)
            self.assertEqual(len(logger._logger.handlers), 0)

    def test_exception_propagation(self) -> None:
        """Comprueba que las excepciones no se ocultan."""
        with self.assertRaises(ValueError):
            with LogWriter(log_name="test_context") as logger:
                raise ValueError("Error de prueba")

        self.assertEqual(len(logger._logger.handlers), 0)

    def test_manual_close_inside_context(self) -> None:
        """Comprueba que cerrar manualmente no impide salir del with."""
        with LogWriter(log_name="test_context") as logger:
            logger.close()

            self.assertEqual(len(logger._logger.handlers), 0)

        self.assertEqual(len(logger._logger.handlers), 0)


class TestLogWriterClosed(unittest.TestCase):
    """Pruebas del comportamiento del logger cerrado."""

    def test_initial_state(self) -> None:
        """Comprueba que el logger comienza abierto."""
        logger = LogWriter(log_name="test_closed")

        try:
            self.assertFalse(logger._closed)
        finally:
            logger.close()

    def test_closed_state(self) -> None:
        """Comprueba que close modifica el estado."""
        logger = LogWriter(log_name="test_closed")

        logger.close()

        self.assertTrue(logger._closed)

    def test_multiple_close(self) -> None:
        """Comprueba que close puede ejecutarse varias veces."""
        logger = LogWriter(log_name="test_closed")

        logger.close()
        logger.close()

        self.assertTrue(logger._closed)
        self.assertEqual(len(logger._logger.handlers), 0)

    def test_messages_after_close(self) -> None:
        """Rechaza mensajes de todos los niveles tras el cierre."""
        logger = LogWriter(log_name="test_closed")
        logger.close()

        methods = (
            logger.debug,
            logger.info,
            logger.warning,
            logger.error,
            logger.critical,
        )

        for method in methods:
            with self.subTest(method=method.__name__):
                with self.assertRaises(LogWriterError):
                    method("Mensaje de prueba")

    def test_messages_inside_context(self) -> None:
        """Permite registrar dentro del gestor de contexto."""
        with patch("sys.stderr", new_callable=StringIO) as output:
            with LogWriter(log_name="test_context") as logger:
                logger.info("Mensaje permitido")

            self.assertIn("Mensaje permitido", output.getvalue())
            self.assertTrue(logger._closed)

    def test_messages_after_context(self) -> None:
        """Rechaza mensajes después de salir del gestor de contexto."""
        with LogWriter(log_name="test_context") as logger:
            pass

        with self.assertRaises(LogWriterError):
            logger.info("Mensaje posterior al cierre")

class TestLogWriterCloseErrors(unittest.TestCase):
    """Pruebas de gestión de errores durante el cierre."""

    def setUp(self) -> None:
        """Prepara el logger y los handlers simulados."""
        self.logger = LogWriter(log_name="test_close_errors")

        # Eliminamos los handlers originales.
        self.logger.close()

        # Preparamos la instancia para probar close().
        self.logger._closed = False

        self.handler1 = Mock(spec=logging.Handler)
        self.handler2 = Mock(spec=logging.Handler)
        self.handler3 = Mock(spec=logging.Handler)

        self.logger._logger.addHandler(self.handler1)
        self.logger._logger.addHandler(self.handler2)
        self.logger._logger.addHandler(self.handler3)

    def tearDown(self) -> None:
        """Libera los recursos restantes."""
        self.logger.close()

    def test_all_handlers_closed(self) -> None:
        """Comprueba que todos los handlers se cierran."""
        self.logger.close()

        self.handler1.close.assert_called_once()
        self.handler2.close.assert_called_once()
        self.handler3.close.assert_called_once()

    def test_continue_after_error(self) -> None:
        """Comprueba que un error no impide cerrar los demás."""
        self.handler2.close.side_effect = OSError("Error de cierre")

        with self.assertRaises(OSError):
            self.logger.close()

        self.handler1.close.assert_called_once()
        self.handler2.close.assert_called_once()
        self.handler3.close.assert_called_once()

    def test_first_error_propagation(self) -> None:
        """Comprueba que se propaga la primera excepción."""
        self.handler1.close.side_effect = OSError("Primer error")
        self.handler2.close.side_effect = ValueError("Segundo error")

        with self.assertRaisesRegex(OSError, "Primer error"):
            self.logger.close()

        self.handler3.close.assert_called_once()

    def test_closed_state_after_error(self) -> None:
        """Comprueba que el logger queda cerrado tras un error."""
        self.handler1.close.side_effect = OSError("Error de cierre")

        with self.assertRaises(OSError):
            self.logger.close()

        self.assertTrue(self.logger._closed)
        self.assertEqual(len(self.logger._logger.handlers), 0)

    def test_no_repeated_close_after_error(self) -> None:
        """Comprueba que no se repite el cierre tras un error."""
        self.handler1.close.side_effect = OSError("Error de cierre")

        with self.assertRaises(OSError):
            self.logger.close()

        self.logger.close()

        self.handler1.close.assert_called_once()
        self.handler2.close.assert_called_once()
        self.handler3.close.assert_called_once()

