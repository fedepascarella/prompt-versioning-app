"""
Tests unitarios para el sistema de versionado de prompts

Para ejecutar los tests:
    pytest tests/

Para ejecutar con coverage:
    pytest --cov=src tests/
"""

import unittest
import tempfile
import os
import sys
from pathlib import Path

# Agregar el directorio raíz al path para importar módulos
root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir))

from src.database import Database
from src.prompt_manager import PromptManager
from src.version_comparator import VersionComparator
from src.export_import import ExportImport


class TestDatabase(unittest.TestCase):
    """Tests para la clase Database"""
    
    def setUp(self):
        """Configuración antes de cada test"""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db = Database(self.temp_db.name)
    
    def tearDown(self):
        """Limpieza después de cada test"""
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def test_database_initialization(self):
        """Test de inicialización de la base de datos"""
        # Verificar que el archivo de BD se creó
        self.assertTrue(os.path.exists(self.temp_db.name))
        
        # Verificar que se pueden obtener estadísticas (tabla existe)
        stats = self.db.get_stats()
        self.assertIsInstance(stats, dict)
        self.assertIn('total_prompts', stats)
    
    def test_save_prompt_version(self):
        """Test de guardado de versiones de prompts"""
        success, message = self.db.save_prompt_version(
            name="test_prompt",
            content="Este es un prompt de prueba",
            description="Versión inicial",
            tags=["test", "inicial"]
        )
        
        self.assertTrue(success)
        self.assertIn("exitosamente", message)
    
    def test_duplicate_version_prevention(self):
        """Test de prevención de versiones duplicadas"""
        content = "Contenido único de prueba"
        
        # Guardar primera versión
        success1, _ = self.db.save_prompt_version("test", content, "v1")
        self.assertTrue(success1)
        
        # Intentar guardar la misma versión
        success2, message2 = self.db.save_prompt_version("test", content, "v2")
        self.assertFalse(success2)
        self.assertIn("ya existe", message2)
    
    def test_get_prompt_versions(self):
        """Test de obtención de versiones"""
        # Guardar algunas versiones
        self.db.save_prompt_version("test", "contenido v1", "desc v1")
        self.db.save_prompt_version("test", "contenido v2", "desc v2")
        
        versions = self.db.get_prompt_versions("test")
        
        self.assertEqual(len(versions), 2)
        self.assertEqual(versions[0]['version'], 2)  # Más reciente primero
        self.assertEqual(versions[1]['version'], 1)


class TestPromptManager(unittest.TestCase):
    """Tests para la clase PromptManager"""
    
    def setUp(self):
        """Configuración antes de cada test"""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db = Database(self.temp_db.name)
        self.manager = PromptManager(self.db)
    
    def tearDown(self):
        """Limpieza después de cada test"""
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def test_save_prompt_version(self):
        """Test de guardado a través del manager"""
        success = self.manager.save_prompt_version(
            name="test prompt",
            content="Contenido de prueba",
            description="Descripción de prueba",
            tags=["tag1", "tag2"]
        )
        
        self.assertTrue(success)
    
    def test_prompt_name_normalization(self):
        """Test de normalización de nombres"""
        success = self.manager.save_prompt_version(
            name="Test Prompt With Spaces",
            content="Contenido"
        )
        
        self.assertTrue(success)
        
        # Verificar que el nombre se normalizó
        names = self.manager.get_all_prompt_names()
        self.assertIn("test_prompt_with_spaces", names)
    
    def test_validate_prompt_name(self):
        """Test de validación de nombres de prompts"""
        # Nombre válido
        valid, _ = self.manager.validate_prompt_name("prompt_valido_123")
        self.assertTrue(valid)
        
        # Nombre muy corto
        invalid_short, _ = self.manager.validate_prompt_name("ab")
        self.assertFalse(invalid_short)
        
        # Nombre con caracteres inválidos
        invalid_chars, _ = self.manager.validate_prompt_name("prompt@invalid")
        self.assertFalse(invalid_chars)
    
    def test_content_analysis(self):
        """Test de análisis de contenido"""
        content = "Este es un prompt de prueba con {variable} y [placeholder]."
        analysis = self.manager.get_content_analysis(content)
        
        self.assertIn('word_count', analysis)
        self.assertIn('character_count', analysis)
        self.assertIn('placeholders_found', analysis)
        self.assertEqual(analysis['placeholders_found'], 2)


class TestVersionComparator(unittest.TestCase):
    """Tests para la clase VersionComparator"""
    
    def setUp(self):
        """Configuración antes de cada test"""
        self.comparator = VersionComparator()
    
    def test_perform_comparison(self):
        """Test de comparación básica"""
        content_a = "Este es el contenido original"
        content_b = "Este es el contenido modificado"
        
        result = self.comparator._perform_comparison(content_a, content_b)
        
        self.assertIn('similarity', result)
        self.assertIn('lines_added', result)
        self.assertIn('lines_removed', result)
        self.assertIn('word_changes', result)
        
        # La similitud debe estar entre 0 y 1
        self.assertGreaterEqual(result['similarity'], 0)
        self.assertLessEqual(result['similarity'], 1)
    
    def test_identical_content_comparison(self):
        """Test de comparación de contenido idéntico"""
        content = "Contenido idéntico"
        
        result = self.comparator._perform_comparison(content, content)
        
        self.assertEqual(result['similarity'], 1.0)
        self.assertEqual(result['total_changes'], 0)
    
    def test_word_changes_analysis(self):
        """Test de análisis de cambios de palabras"""
        content_a = "palabra uno dos"
        content_b = "palabra tres cuatro"
        
        word_changes = self.comparator._analyze_word_changes(content_a, content_b)
        
        self.assertEqual(word_changes['words_added'], 2)  # tres, cuatro
        self.assertEqual(word_changes['words_removed'], 2)  # uno, dos
        self.assertEqual(word_changes['words_common'], 1)  # palabra


class TestExportImport(unittest.TestCase):
    """Tests para la clase ExportImport"""
    
    def setUp(self):
        """Configuración antes de cada test"""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db = Database(self.temp_db.name)
        self.export_import = ExportImport(self.db)
        
        # Crear algunos datos de prueba
        self.db.save_prompt_version("test1", "contenido 1", "desc 1", ["tag1"])
        self.db.save_prompt_version("test2", "contenido 2", "desc 2", ["tag2"])
    
    def tearDown(self):
        """Limpieza después de cada test"""
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def test_export_json(self):
        """Test de exportación JSON"""
        export_data = self.export_import.export_prompts(
            ["test1", "test2"], 
            format="json", 
            include_metadata=True
        )
        
        self.assertIsInstance(export_data, str)
        
        # Verificar que es JSON válido
        import json
        data = json.loads(export_data)
        
        self.assertIn('export_info', data)
        self.assertIn('prompts', data)
        self.assertEqual(len(data['prompts']), 2)
    
    def test_export_csv(self):
        """Test de exportación CSV"""
        export_data = self.export_import.export_prompts(
            ["test1"], 
            format="csv"
        )
        
        self.assertIsInstance(export_data, str)
        
        # Verificar que contiene headers CSV
        lines = export_data.split('\n')
        headers = lines[0].split(',')
        self.assertIn('prompt_name', headers)
        self.assertIn('content', headers)
    
    def test_preview_import_json(self):
        """Test de vista previa de importación JSON"""
        # Exportar datos primero
        export_data = self.export_import.export_prompts(["test1"], "json")
        
        # Previsualizar la importación
        preview = self.export_import.preview_import(
            export_data.encode('utf-8'), 
            'json'
        )
        
        self.assertTrue(preview['valid'])
        self.assertEqual(preview['format'], 'JSON')
        self.assertIn('summary', preview)
    
    def test_validate_import_data(self):
        """Test de validación de datos de importación"""
        # JSON válido
        valid_json = '{"prompts": [{"name": "test", "versions": []}]}'
        validation = self.export_import.validate_import_data(
            valid_json.encode('utf-8'), 
            'json'
        )
        
        self.assertTrue(validation['valid'])
        
        # JSON inválido
        invalid_json = '{"invalid": structure}'
        validation_invalid = self.export_import.validate_import_data(
            invalid_json.encode('utf-8'), 
            'json'
        )
        
        self.assertFalse(validation_invalid['valid'])
        self.assertGreater(len(validation_invalid['errors']), 0)


class TestIntegration(unittest.TestCase):
    """Tests de integración entre componentes"""
    
    def setUp(self):
        """Configuración antes de cada test"""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db = Database(self.temp_db.name)
        self.manager = PromptManager(self.db)
        self.comparator = VersionComparator()
        self.export_import = ExportImport(self.db)
    
    def tearDown(self):
        """Limpieza después de cada test"""
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def test_full_workflow(self):
        """Test del flujo completo: crear, versionar, comparar, exportar"""
        # 1. Crear prompt inicial
        success1 = self.manager.save_prompt_version(
            "test_workflow",
            "Contenido inicial del prompt",
            "Versión inicial"
        )
        self.assertTrue(success1)
        
        # 2. Crear segunda versión
        success2 = self.manager.save_prompt_version(
            "test_workflow",
            "Contenido modificado del prompt",
            "Versión modificada"
        )
        self.assertTrue(success2)
        
        # 3. Obtener versiones
        versions = self.manager.get_versions_for_prompt("test_workflow")
        self.assertEqual(len(versions), 2)
        
        # 4. Comparar versiones
        version_ids = [v['value'] for v in versions]
        comparison = self.comparator.compare_versions(
            version_ids[1], version_ids[0], self.db
        )
        
        self.assertIn('similarity', comparison)
        self.assertLess(comparison['similarity'], 1.0)  # No deben ser idénticas
        
        # 5. Exportar
        export_data = self.export_import.export_prompts(
            ["test_workflow"], 
            "json"
        )
        
        self.assertIsInstance(export_data, str)
        
        import json
        data = json.loads(export_data)
        self.assertEqual(len(data['prompts']), 1)
        self.assertEqual(len(data['prompts'][0]['versions']), 2)


if __name__ == '__main__':
    # Configurar el runner de tests
    unittest.main(verbosity=2)
