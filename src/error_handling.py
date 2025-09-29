"""
Sistema centralizado de manejo de errores y logging
Proporciona manejo robusto de errores y logging comprehensivo
"""
import sys
import traceback
import functools
from typing import Any, Callable, Dict, Optional, Union
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import json
import streamlit as st
from loguru import logger
from enum import Enum


class ErrorSeverity(Enum):
    """Niveles de severidad de errores"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """Categorías de errores"""
    API_ERROR = "api_error"
    DATABASE_ERROR = "database_error"
    VALIDATION_ERROR = "validation_error"
    NETWORK_ERROR = "network_error"
    CONFIGURATION_ERROR = "configuration_error"
    USER_INPUT_ERROR = "user_input_error"
    SYSTEM_ERROR = "system_error"
    PERFORMANCE_ERROR = "performance_error"


@dataclass
class ErrorContext:
    """Contexto de error para debugging"""
    function_name: str
    file_name: str
    line_number: int
    user_input: Optional[Dict[str, Any]] = None
    session_state: Optional[Dict[str, Any]] = None
    system_info: Optional[Dict[str, Any]] = None


@dataclass
class ApplicationError:
    """Representación estructurada de un error de aplicación"""
    error_id: str
    timestamp: datetime
    severity: ErrorSeverity
    category: ErrorCategory
    message: str
    technical_details: str
    context: ErrorContext
    suggested_action: str
    user_friendly_message: str
    is_recoverable: bool = True


class ErrorHandler:
    """Manejador centralizado de errores"""

    def __init__(self):
        self.error_log: Dict[str, ApplicationError] = {}
        self.setup_logging()

    def setup_logging(self):
        """Configura el sistema de logging"""
        # Eliminar handlers por defecto
        logger.remove()

        # Log a archivo con rotación
        logger.add(
            "logs/app_errors_{time}.log",
            rotation="10 MB",
            retention="30 days",
            level="DEBUG",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {module}:{function}:{line} | {message}",
            backtrace=True,
            diagnose=True
        )

        # Log a consola en desarrollo
        logger.add(
            sys.stdout,
            level="INFO",
            format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | <cyan>{module}</cyan> | {message}",
            colorize=True
        )

        # Log de errores críticos a archivo separado
        logger.add(
            "logs/critical_errors_{time}.log",
            rotation="100 MB",
            retention="90 days",
            level="CRITICAL",
            format="{time:YYYY-MM-DD HH:mm:ss} | CRITICAL | {module}:{function}:{line} | {message}\n{exception}",
            backtrace=True,
            diagnose=True
        )

    def generate_error_id(self) -> str:
        """Genera un ID único para el error"""
        import hashlib
        timestamp = datetime.now().isoformat()
        hash_input = f"{timestamp}{len(self.error_log)}".encode()
        return hashlib.sha256(hash_input).hexdigest()[:12]

    def capture_context(self, function_name: str) -> ErrorContext:
        """Captura el contexto actual para debugging"""
        frame = sys._getframe(2)  # Frame del caller del decorator

        # Capturar información de Streamlit si está disponible
        session_state = {}
        try:
            if hasattr(st, 'session_state'):
                # Solo capturar keys seguros
                safe_keys = ['azure_manager_config', 'current_prompt', 'selected_models']
                session_state = {
                    key: str(getattr(st.session_state, key, None))
                    for key in safe_keys
                    if hasattr(st.session_state, key)
                }
        except Exception:
            pass

        return ErrorContext(
            function_name=function_name,
            file_name=frame.f_code.co_filename,
            line_number=frame.f_lineno,
            session_state=session_state,
            system_info={
                "python_version": sys.version,
                "platform": sys.platform
            }
        )

    def categorize_error(self, exception: Exception) -> ErrorCategory:
        """Categoriza automáticamente el error"""
        error_type = type(exception).__name__
        error_message = str(exception).lower()

        if "connection" in error_message or "network" in error_message or "timeout" in error_message:
            return ErrorCategory.NETWORK_ERROR

        if "api" in error_message or "unauthorized" in error_message or "rate limit" in error_message:
            return ErrorCategory.API_ERROR

        if "database" in error_message or "sqlite" in error_message or "sql" in error_message:
            return ErrorCategory.DATABASE_ERROR

        if "validation" in error_message or "invalid" in error_message:
            return ErrorCategory.VALIDATION_ERROR

        if "config" in error_message or "setting" in error_message:
            return ErrorCategory.CONFIGURATION_ERROR

        if error_type in ["ValueError", "TypeError", "KeyError"]:
            return ErrorCategory.USER_INPUT_ERROR

        if "memory" in error_message or "performance" in error_message:
            return ErrorCategory.PERFORMANCE_ERROR

        return ErrorCategory.SYSTEM_ERROR

    def determine_severity(self, exception: Exception, category: ErrorCategory) -> ErrorSeverity:
        """Determina la severidad del error"""
        error_type = type(exception).__name__

        # Errores críticos que impiden el funcionamiento
        if error_type in ["SystemExit", "KeyboardInterrupt", "MemoryError"]:
            return ErrorSeverity.CRITICAL

        # Errores de API y base de datos son importantes
        if category in [ErrorCategory.API_ERROR, ErrorCategory.DATABASE_ERROR]:
            return ErrorSeverity.HIGH

        # Errores de configuración y network son serios
        if category in [ErrorCategory.CONFIGURATION_ERROR, ErrorCategory.NETWORK_ERROR]:
            return ErrorSeverity.MEDIUM

        # Errores de input del usuario son menores
        if category == ErrorCategory.USER_INPUT_ERROR:
            return ErrorSeverity.LOW

        return ErrorSeverity.MEDIUM

    def get_user_friendly_message(self, category: ErrorCategory, exception: Exception) -> str:
        """Genera mensaje amigable para el usuario"""
        messages = {
            ErrorCategory.API_ERROR: "❌ Error de conexión con la API. Verifica tu configuración de Azure OpenAI.",
            ErrorCategory.DATABASE_ERROR: "🗄️ Error de base de datos. Los datos pueden no haberse guardado correctamente.",
            ErrorCategory.NETWORK_ERROR: "🌐 Error de conexión. Verifica tu conexión a internet.",
            ErrorCategory.CONFIGURATION_ERROR: "⚙️ Error de configuración. Revisa la configuración de la aplicación.",
            ErrorCategory.USER_INPUT_ERROR: "📝 Error en los datos ingresados. Verifica la información proporcionada.",
            ErrorCategory.VALIDATION_ERROR: "✅ Error de validación. Los datos no cumplen con los requisitos.",
            ErrorCategory.PERFORMANCE_ERROR: "⚡ Error de rendimiento. La operación puede tardar más de lo esperado.",
            ErrorCategory.SYSTEM_ERROR: "🔧 Error interno del sistema. Intenta nuevamente o contacta soporte.",
        }

        return messages.get(category, "❗ Ha ocurrido un error inesperado.")

    def get_suggested_action(self, category: ErrorCategory, exception: Exception) -> str:
        """Sugiere acciones para resolver el error"""
        actions = {
            ErrorCategory.API_ERROR: "1. Verifica las credenciales de Azure OpenAI\n2. Revisa la configuración del endpoint\n3. Comprueba los límites de la API",
            ErrorCategory.DATABASE_ERROR: "1. Reinicia la aplicación\n2. Verifica permisos de escritura\n3. Revisa el espacio disponible en disco",
            ErrorCategory.NETWORK_ERROR: "1. Verifica tu conexión a internet\n2. Revisa configuración de proxy\n3. Intenta nuevamente en unos momentos",
            ErrorCategory.CONFIGURATION_ERROR: "1. Revisa el archivo de configuración\n2. Verifica las variables de entorno\n3. Restaura configuración por defecto",
            ErrorCategory.USER_INPUT_ERROR: "1. Revisa los datos ingresados\n2. Verifica el formato requerido\n3. Completa todos los campos obligatorios",
            ErrorCategory.VALIDATION_ERROR: "1. Corrige los datos según las validaciones\n2. Verifica los formatos requeridos\n3. Revisa las restricciones de longitud",
            ErrorCategory.PERFORMANCE_ERROR: "1. Reduce la complejidad de la operación\n2. Intenta en horarios de menor carga\n3. Considera dividir la tarea",
            ErrorCategory.SYSTEM_ERROR: "1. Reinicia la aplicación\n2. Verifica logs para más detalles\n3. Contacta soporte si persiste",
        }

        return actions.get(category, "Intenta nuevamente o contacta soporte técnico.")

    def handle_error(
        self,
        exception: Exception,
        function_name: str,
        user_input: Optional[Dict[str, Any]] = None,
        show_to_user: bool = True
    ) -> ApplicationError:
        """Maneja un error de forma comprehensiva"""

        # Generar contexto
        context = self.capture_context(function_name)
        if user_input:
            context.user_input = user_input

        # Categorizar y evaluar severidad
        category = self.categorize_error(exception)
        severity = self.determine_severity(exception, category)

        # Crear objeto de error
        app_error = ApplicationError(
            error_id=self.generate_error_id(),
            timestamp=datetime.now(),
            severity=severity,
            category=category,
            message=str(exception),
            technical_details=traceback.format_exc(),
            context=context,
            suggested_action=self.get_suggested_action(category, exception),
            user_friendly_message=self.get_user_friendly_message(category, exception),
            is_recoverable=severity != ErrorSeverity.CRITICAL
        )

        # Almacenar error
        self.error_log[app_error.error_id] = app_error

        # Log según severidad
        log_message = f"[{app_error.error_id}] {app_error.message}"

        if severity == ErrorSeverity.CRITICAL:
            logger.critical(log_message)
        elif severity == ErrorSeverity.HIGH:
            logger.error(log_message)
        elif severity == ErrorSeverity.MEDIUM:
            logger.warning(log_message)
        else:
            logger.info(log_message)

        # Mostrar al usuario si está habilitado
        if show_to_user and hasattr(st, 'error'):
            self.display_error_to_user(app_error)

        return app_error

    def display_error_to_user(self, app_error: ApplicationError):
        """Muestra el error al usuario en la interfaz"""
        if app_error.severity == ErrorSeverity.CRITICAL:
            st.error(f"🚨 **Error Crítico**: {app_error.user_friendly_message}")
            st.error(f"**ID del Error**: {app_error.error_id}")
            with st.expander("Detalles técnicos"):
                st.code(app_error.technical_details)

        elif app_error.severity == ErrorSeverity.HIGH:
            st.error(f"{app_error.user_friendly_message}")
            with st.expander("¿Qué puedo hacer?"):
                st.info(app_error.suggested_action)

        elif app_error.severity == ErrorSeverity.MEDIUM:
            st.warning(f"{app_error.user_friendly_message}")
            with st.expander("Sugerencias"):
                st.info(app_error.suggested_action)

        else:
            st.info(f"{app_error.user_friendly_message}")

    def get_error_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Obtiene resumen de errores recientes"""
        cutoff_time = datetime.now() - datetime.timedelta(hours=hours)
        recent_errors = [
            error for error in self.error_log.values()
            if error.timestamp >= cutoff_time
        ]

        # Agrupar por categoría y severidad
        by_category = {}
        by_severity = {}

        for error in recent_errors:
            category = error.category.value
            severity = error.severity.value

            by_category[category] = by_category.get(category, 0) + 1
            by_severity[severity] = by_severity.get(severity, 0) + 1

        return {
            "total_errors": len(recent_errors),
            "by_category": by_category,
            "by_severity": by_severity,
            "recent_errors": [
                {
                    "error_id": error.error_id,
                    "timestamp": error.timestamp.isoformat(),
                    "category": error.category.value,
                    "severity": error.severity.value,
                    "message": error.message
                }
                for error in sorted(recent_errors, key=lambda x: x.timestamp, reverse=True)[:10]
            ]
        }


# Singleton global
_error_handler = None


def get_error_handler() -> ErrorHandler:
    """Obtiene la instancia global del manejador de errores"""
    global _error_handler
    if _error_handler is None:
        _error_handler = ErrorHandler()
    return _error_handler


def handle_exceptions(
    show_to_user: bool = True,
    return_none_on_error: bool = False
):
    """Decorator para manejo automático de excepciones"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_handler = get_error_handler()

                # Capturar input del usuario si está disponible
                user_input = None
                if kwargs:
                    # Filtrar solo valores serializables
                    safe_kwargs = {}
                    for k, v in kwargs.items():
                        try:
                            json.dumps(v)
                            safe_kwargs[k] = v
                        except (TypeError, ValueError):
                            safe_kwargs[k] = str(v)
                    user_input = safe_kwargs

                app_error = error_handler.handle_error(
                    exception=e,
                    function_name=func.__name__,
                    user_input=user_input,
                    show_to_user=show_to_user
                )

                if return_none_on_error:
                    return None
                else:
                    raise

        return wrapper
    return decorator


def log_performance(func: Callable) -> Callable:
    """Decorator para logging de performance"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        import time
        start_time = time.time()

        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time

            if duration > 5.0:  # Log si toma más de 5 segundos
                logger.warning(f"Performance: {func.__name__} took {duration:.2f}s")
            else:
                logger.debug(f"Performance: {func.__name__} took {duration:.2f}s")

            return result

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"Performance: {func.__name__} failed after {duration:.2f}s")
            raise

    return wrapper


def safe_streamlit_call(func: Callable, *args, **kwargs) -> Any:
    """Ejecuta una función de Streamlit de forma segura"""
    try:
        return func(*args, **kwargs)
    except Exception as e:
        error_handler = get_error_handler()
        app_error = error_handler.handle_error(
            exception=e,
            function_name=func.__name__,
            show_to_user=False  # No mostrar en UI para evitar loops
        )
        logger.error(f"Streamlit call failed: {func.__name__} - {app_error.error_id}")
        return None


# Función para configurar el sistema de logging globalmente
def setup_global_logging():
    """Configura el logging global de la aplicación"""
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    # Inicializar el error handler global
    get_error_handler()

    logger.info("Sistema de logging inicializado correctamente")