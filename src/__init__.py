# Prompt Versioning System - Source Package
"""
Sistema de versionado de prompts con Streamlit

Este paquete contiene todos los módulos necesarios para el funcionamiento
del sistema de versionado de prompts.

Módulos:
- database: Manejo de la base de datos SQLite
- prompt_manager: Gestión de prompts y versiones
- version_comparator: Comparación entre versiones
- export_import: Funcionalidades de exportación e importación
"""

__version__ = "1.0.0"
__author__ = "AI Engineer"
__description__ = "Sistema profesional de versionado de prompts"

from .database import Database
from .prompt_manager import PromptManager
from .version_comparator import VersionComparator
from .export_import import ExportImport

__all__ = [
    'Database',
    'PromptManager', 
    'VersionComparator',
    'ExportImport'
]
