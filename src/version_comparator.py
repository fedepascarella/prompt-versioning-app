import difflib
import re
from typing import Dict, List, Tuple
import html

class VersionComparator:
    def __init__(self):
        pass
    
    def compare_versions(self, version_a_id: int, version_b_id: int, db) -> Dict:
        """
        Compara dos versiones de prompts
        
        Args:
            version_a_id: ID de la primera versión
            version_b_id: ID de la segunda versión
            db: Instancia de la base de datos
            
        Returns:
            Dict con los resultados de la comparación
        """
        # Obtener las versiones de la base de datos
        version_a = db.get_version_by_id(version_a_id)
        version_b = db.get_version_by_id(version_b_id)
        
        if not version_a or not version_b:
            return {
                'error': 'Una o ambas versiones no fueron encontradas'
            }
        
        # Realizar la comparación
        comparison_result = self._perform_comparison(
            version_a['content'], 
            version_b['content']
        )
        
        # Agregar información de las versiones
        comparison_result.update({
            'version_a_info': {
                'id': version_a['id'],
                'name': version_a['name'],
                'version': version_a['version'],
                'content': version_a['content'],
                'description': version_a['description'],
                'created_at': version_a['created_at'],
                'tags': version_a['tags']
            },
            'version_b_info': {
                'id': version_b['id'],
                'name': version_b['name'],
                'version': version_b['version'],
                'content': version_b['content'],
                'description': version_b['description'],
                'created_at': version_b['created_at'],
                'tags': version_b['tags']
            }
        })
        
        # Guardar la comparación en la base de datos
        db.save_comparison(version_a_id, version_b_id, comparison_result['similarity'])
        
        return comparison_result

    def compare_texts(self, content_a: str, content_b: str) -> Dict:
        """
        Compara dos textos arbitrarios (por ejemplo, respuestas de modelos)
        y retorna las mismas métricas que la comparación de versiones.

        Args:
            content_a: Texto A
            content_b: Texto B

        Returns:
            Dict con métricas de comparación (similarity, lines_added, diff_html, etc.)
        """
        return self._perform_comparison(content_a, content_b)

    def _perform_comparison(self, content_a: str, content_b: str) -> Dict:
        """
        Realiza la comparación detallada entre dos contenidos
        
        Args:
            content_a: Contenido de la primera versión
            content_b: Contenido de la segunda versión
            
        Returns:
            Dict con métricas de comparación
        """
        lines_a = content_a.splitlines()
        lines_b = content_b.splitlines()
        
        # Calcular similitud usando SequenceMatcher
        similarity = difflib.SequenceMatcher(None, content_a, content_b).ratio()
        
        # Generar diff detallado
        differ = difflib.unified_diff(
            lines_a, 
            lines_b, 
            fromfile='Versión A', 
            tofile='Versión B',
            lineterm=''
        )
        
        diff_lines = list(differ)
        
        # Contar cambios
        lines_added = sum(1 for line in diff_lines if line.startswith('+') and not line.startswith('+++'))
        lines_removed = sum(1 for line in diff_lines if line.startswith('-') and not line.startswith('---'))
        lines_modified = min(lines_added, lines_removed)
        lines_added = lines_added - lines_modified
        lines_removed = lines_removed - lines_modified
        
        # Generar HTML diff para visualización
        html_diff = self._generate_html_diff(content_a, content_b)
        
        # Análisis de cambios por palabras
        word_changes = self._analyze_word_changes(content_a, content_b)
        
        # Análisis de cambios estructurales
        structural_changes = self._analyze_structural_changes(lines_a, lines_b)
        
        return {
            'similarity': similarity,
            'lines_added': lines_added,
            'lines_removed': lines_removed,
            'lines_modified': lines_modified,
            'diff_lines': diff_lines,
            'diff_html': html_diff,
            'word_changes': word_changes,
            'structural_changes': structural_changes,
            'total_changes': lines_added + lines_removed + lines_modified
        }
    
    def _generate_html_diff(self, content_a: str, content_b: str) -> str:
        """
        Genera un diff HTML para visualización en Streamlit
        
        Args:
            content_a: Contenido de la primera versión
            content_b: Contenido de la segunda versión
            
        Returns:
            String con HTML del diff
        """
        lines_a = content_a.splitlines()
        lines_b = content_b.splitlines()
        
        # Generar diff HTML usando difflib
        differ = difflib.HtmlDiff(wrapcolumn=80)
        html_diff = differ.make_table(
            lines_a, 
            lines_b, 
            fromdesc='Versión A', 
            todesc='Versión B',
            context=True,
            numlines=3
        )
        
        # Personalizar estilos para Streamlit
        html_diff = html_diff.replace(
            '<table class="diff"',
            '<table class="diff" style="font-family: monospace; font-size: 12px; border-collapse: collapse; width: 100%;"'
        )
        
        return html_diff
    
    def _analyze_word_changes(self, content_a: str, content_b: str) -> Dict:
        """
        Analiza cambios a nivel de palabras
        
        Args:
            content_a: Contenido de la primera versión
            content_b: Contenido de la segunda versión
            
        Returns:
            Dict con análisis de cambios de palabras
        """
        words_a = set(re.findall(r'\w+', content_a.lower()))
        words_b = set(re.findall(r'\w+', content_b.lower()))
        
        words_added = words_b - words_a
        words_removed = words_a - words_b
        words_common = words_a & words_b
        
        return {
            'words_added': len(words_added),
            'words_removed': len(words_removed),
            'words_common': len(words_common),
            'words_added_list': list(words_added)[:10],  # Primeras 10
            'words_removed_list': list(words_removed)[:10],  # Primeras 10
            'vocabulary_similarity': len(words_common) / max(len(words_a), len(words_b)) if max(len(words_a), len(words_b)) > 0 else 0
        }
    
    def _analyze_structural_changes(self, lines_a: List[str], lines_b: List[str]) -> Dict:
        """
        Analiza cambios estructurales (líneas vacías, indentación, etc.)
        
        Args:
            lines_a: Líneas de la primera versión
            lines_b: Líneas de la segunda versión
            
        Returns:
            Dict con análisis estructural
        """
        # Contar líneas vacías
        empty_lines_a = sum(1 for line in lines_a if line.strip() == '')
        empty_lines_b = sum(1 for line in lines_b if line.strip() == '')
        
        # Analizar indentación promedio
        indent_a = self._calculate_average_indentation(lines_a)
        indent_b = self._calculate_average_indentation(lines_b)
        
        # Detectar patrones (listas, numeración, etc.)
        patterns_a = self._detect_patterns(lines_a)
        patterns_b = self._detect_patterns(lines_b)
        
        return {
            'line_count_change': len(lines_b) - len(lines_a),
            'empty_lines_change': empty_lines_b - empty_lines_a,
            'indentation_change': indent_b - indent_a,
            'patterns_a': patterns_a,
            'patterns_b': patterns_b,
            'structural_similarity': self._calculate_structural_similarity(lines_a, lines_b)
        }
    
    def _calculate_average_indentation(self, lines: List[str]) -> float:
        """Calcula la indentación promedio de las líneas"""
        total_indent = 0
        non_empty_lines = 0
        
        for line in lines:
            if line.strip():
                leading_spaces = len(line) - len(line.lstrip())
                total_indent += leading_spaces
                non_empty_lines += 1
        
        return total_indent / non_empty_lines if non_empty_lines > 0 else 0
    
    def _detect_patterns(self, lines: List[str]) -> Dict:
        """Detecta patrones comunes en el texto"""
        patterns = {
            'bullet_points': 0,
            'numbered_lists': 0,
            'questions': 0,
            'code_blocks': 0,
            'placeholders': 0
        }
        
        for line in lines:
            line_stripped = line.strip()
            
            # Puntos de lista
            if re.match(r'^[-*•]\s', line_stripped):
                patterns['bullet_points'] += 1
            
            # Listas numeradas
            if re.match(r'^\d+\.\s', line_stripped):
                patterns['numbered_lists'] += 1
            
            # Preguntas
            if line_stripped.endswith('?'):
                patterns['questions'] += 1
            
            # Bloques de código (detectar por indentación o markdown)
            if line.startswith('    ') or line.startswith('\t') or line_stripped.startswith('```'):
                patterns['code_blocks'] += 1
            
            # Placeholders
            if re.search(r'\{[^}]+\}|\[[^\]]+\]|<[^>]+>', line_stripped):
                patterns['placeholders'] += 1
        
        return patterns
    
    def _calculate_structural_similarity(self, lines_a: List[str], lines_b: List[str]) -> float:
        """Calcula similitud estructural basada en patrones de líneas"""
        # Crear "firma" estructural de cada versión
        signature_a = self._create_structural_signature(lines_a)
        signature_b = self._create_structural_signature(lines_b)
        
        # Calcular similitud de las firmas
        return difflib.SequenceMatcher(None, signature_a, signature_b).ratio()
    
    def _create_structural_signature(self, lines: List[str]) -> str:
        """Crea una firma estructural del contenido"""
        signature = []
        
        for line in lines:
            if not line.strip():
                signature.append('E')  # Empty line
            elif line.strip().startswith('#'):
                signature.append('H')  # Header
            elif re.match(r'^[-*•]\s', line.strip()):
                signature.append('B')  # Bullet point
            elif re.match(r'^\d+\.\s', line.strip()):
                signature.append('N')  # Numbered list
            elif line.startswith('    ') or line.startswith('\t'):
                signature.append('I')  # Indented (possibly code)
            else:
                signature.append('T')  # Regular text
        
        return ''.join(signature)
    
    def get_comparison_summary(self, comparison_result: Dict) -> str:
        """
        Genera un resumen textual de la comparación
        
        Args:
            comparison_result: Resultado de la comparación
            
        Returns:
            String con resumen de la comparación
        """
        if 'error' in comparison_result:
            return f"Error en la comparación: {comparison_result['error']}"
        
        similarity = comparison_result['similarity']
        total_changes = comparison_result['total_changes']
        
        # Determinar el nivel de cambios
        if similarity > 0.9:
            change_level = "mínimos"
        elif similarity > 0.7:
            change_level = "moderados"
        elif similarity > 0.5:
            change_level = "significativos"
        else:
            change_level = "extensos"
        
        summary = f"Las versiones tienen una similitud del {similarity:.1%} con cambios {change_level}. "
        
        if comparison_result['lines_added'] > 0:
            summary += f"Se agregaron {comparison_result['lines_added']} líneas. "
        
        if comparison_result['lines_removed'] > 0:
            summary += f"Se eliminaron {comparison_result['lines_removed']} líneas. "
        
        if comparison_result['lines_modified'] > 0:
            summary += f"Se modificaron {comparison_result['lines_modified']} líneas. "
        
        # Agregar información sobre cambios de palabras
        word_changes = comparison_result.get('word_changes', {})
        if word_changes.get('words_added', 0) > 0:
            summary += f"Se agregaron {word_changes['words_added']} palabras nuevas. "
        
        if word_changes.get('words_removed', 0) > 0:
            summary += f"Se eliminaron {word_changes['words_removed']} palabras. "
        
        return summary.strip()
    
    def compare_multiple_versions(self, version_ids: List[int], db) -> Dict:
        """
        Compara múltiples versiones y genera una matriz de similitud
        
        Args:
            version_ids: Lista de IDs de versiones a comparar
            db: Instancia de la base de datos
            
        Returns:
            Dict con matriz de similitud y estadísticas
        """
        if len(version_ids) < 2:
            return {'error': 'Se necesitan al menos 2 versiones para comparar'}
        
        versions = []
        for vid in version_ids:
            version = db.get_version_by_id(vid)
            if version:
                versions.append(version)
        
        if len(versions) != len(version_ids):
            return {'error': 'Algunas versiones no fueron encontradas'}
        
        # Crear matriz de similitud
        similarity_matrix = []
        for i, version_a in enumerate(versions):
            row = []
            for j, version_b in enumerate(versions):
                if i == j:
                    similarity = 1.0
                else:
                    similarity = difflib.SequenceMatcher(
                        None, 
                        version_a['content'], 
                        version_b['content']
                    ).ratio()
                row.append(similarity)
            similarity_matrix.append(row)
        
        # Encontrar la versión más similar a todas las demás
        avg_similarities = []
        for i, row in enumerate(similarity_matrix):
            avg_sim = sum(row) / len(row)
            avg_similarities.append((i, avg_sim, versions[i]))
        
        avg_similarities.sort(key=lambda x: x[1], reverse=True)
        most_central_version = avg_similarities[0][2]
        
        return {
            'similarity_matrix': similarity_matrix,
            'versions': versions,
            'most_central_version': most_central_version,
            'average_similarities': avg_similarities
        }
