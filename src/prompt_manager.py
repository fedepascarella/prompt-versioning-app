import json
import datetime
import hashlib
from typing import List, Dict, Optional, Tuple

class PromptManager:
    def __init__(self, database):
        self.db = database
    
    def save_prompt_version(self, name: str, content: str, description: str = "", tags: List[str] = None) -> bool:
        """
        Guarda una nueva versión de un prompt
        
        Args:
            name: Nombre del prompt
            content: Contenido del prompt
            description: Descripción de los cambios
            tags: Lista de tags
            
        Returns:
            bool: True si se guardó exitosamente
        """
        if not name or not content:
            return False
        
        # Limpiar el nombre del prompt
        name = name.strip().replace(' ', '_').lower()
        
        # Validar contenido
        if len(content.strip()) == 0:
            return False
        
        # Limpiar tags
        if tags:
            tags = [tag.strip() for tag in tags if tag.strip()]
        else:
            tags = []
        
        success, message = self.db.save_prompt_version(name, content, description, tags)
        return success
    
    def get_all_prompt_names(self) -> List[str]:
        """Obtiene todos los nombres de prompts"""
        return self.db.get_all_prompt_names()
    
    def get_latest_version(self, name: str) -> Optional[Dict]:
        """Obtiene la última versión de un prompt"""
        return self.db.get_latest_version(name)
    
    def get_versions_for_prompt(self, name: str) -> List[Dict]:
        """Obtiene todas las versiones de un prompt específico"""
        versions = self.db.get_prompt_versions(name)
        
        # Formatear para el selectbox de Streamlit
        formatted_versions = []
        for version in versions:
            label = f"v{version['version']} - {version['created_at'][:16]} - {version['description'][:30]}..."
            formatted_versions.append({
                'label': label,
                'value': version['id'],
                'version_data': version
            })
        
        return formatted_versions
    
    def get_version_details(self, version_id: int) -> Optional[Dict]:
        """Obtiene los detalles completos de una versión específica"""
        return self.db.get_version_by_id(version_id)
    
    def get_history(self, prompt_name: str = None, search_term: str = "", date_range: List = None) -> List[Dict]:
        """
        Obtiene el historial de versiones con filtros
        
        Args:
            prompt_name: Filtrar por nombre de prompt
            search_term: Término de búsqueda en contenido
            date_range: Rango de fechas [start, end]
            
        Returns:
            Lista de versiones que coinciden con los filtros
        """
        return self.db.search_prompts(search_term, prompt_name, date_range)
    
    def get_stats(self) -> Dict:
        """Obtiene estadísticas básicas"""
        return self.db.get_stats()
    
    def get_recent_activity(self, limit: int = 10) -> List[Dict]:
        """Obtiene actividad reciente"""
        return self.db.get_recent_activity(limit)
    
    def get_detailed_stats(self) -> Dict:
        """Obtiene estadísticas detalladas para gráficos"""
        return self.db.get_detailed_stats()
    
    def search_prompts_by_content(self, search_term: str) -> List[Dict]:
        """Busca prompts por contenido"""
        if not search_term.strip():
            return []
        
        return self.db.search_prompts(search_term=search_term)
    
    def get_prompts_by_tag(self, tag: str) -> List[Dict]:
        """Obtiene prompts que tienen un tag específico"""
        all_prompts = self.db.search_prompts()
        filtered_prompts = []
        
        for prompt in all_prompts:
            if tag.lower() in [t.lower() for t in prompt.get('tags', [])]:
                filtered_prompts.append(prompt)
        
        return filtered_prompts
    
    def get_all_tags(self) -> List[str]:
        """Obtiene todos los tags únicos en uso"""
        all_prompts = self.db.search_prompts()
        all_tags = set()
        
        for prompt in all_prompts:
            for tag in prompt.get('tags', []):
                if tag.strip():
                    all_tags.add(tag.strip())
        
        return sorted(list(all_tags))
    
    def duplicate_prompt_version(self, version_id: int, new_name: str) -> Tuple[bool, str]:
        """
        Duplica una versión existente con un nuevo nombre
        
        Args:
            version_id: ID de la versión a duplicar
            new_name: Nuevo nombre para el prompt duplicado
            
        Returns:
            Tuple[bool, str]: (éxito, mensaje)
        """
        version = self.get_version_details(version_id)
        if not version:
            return False, "Versión no encontrada"
        
        success = self.save_prompt_version(
            name=new_name,
            content=version['content'],
            description=f"Duplicado de {version['name']} v{version['version']}",
            tags=version['tags']
        )
        
        if success:
            return True, f"Prompt duplicado como '{new_name}'"
        else:
            return False, "Error al duplicar el prompt"
    
    def archive_prompt(self, name: str) -> bool:
        """
        Archiva un prompt (lo marca como inactivo)
        
        Args:
            name: Nombre del prompt a archivar
            
        Returns:
            bool: True si se archivó exitosamente
        """
        # Esta funcionalidad requeriría modificar la base de datos
        # Por ahora, retornamos False ya que no está implementada
        return False
    
    def restore_prompt(self, name: str) -> bool:
        """
        Restaura un prompt archivado
        
        Args:
            name: Nombre del prompt a restaurar
            
        Returns:
            bool: True si se restauró exitosamente
        """
        # Esta funcionalidad requeriría modificar la base de datos
        # Por ahora, retornamos False ya que no está implementada
        return False
    
    def get_prompt_analytics(self, name: str) -> Dict:
        """
        Obtiene análisis detallado de un prompt específico
        
        Args:
            name: Nombre del prompt
            
        Returns:
            Dict con estadísticas del prompt
        """
        versions = self.db.get_prompt_versions(name)
        
        if not versions:
            return {}
        
        # Calcular estadísticas
        total_versions = len(versions)
        latest_version = versions[0]  # Las versiones vienen ordenadas DESC
        
        # Calcular crecimiento de contenido
        content_lengths = [len(v['content']) for v in versions]
        avg_content_length = sum(content_lengths) / len(content_lengths)
        
        # Frecuencia de actualización
        if total_versions > 1:
            first_date = datetime.datetime.fromisoformat(versions[-1]['created_at'])
            last_date = datetime.datetime.fromisoformat(versions[0]['created_at'])
            days_span = (last_date - first_date).days
            update_frequency = days_span / (total_versions - 1) if total_versions > 1 else 0
        else:
            update_frequency = 0
        
        # Tags más utilizados
        all_tags = []
        for version in versions:
            all_tags.extend(version.get('tags', []))
        
        tag_counts = {}
        for tag in all_tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        return {
            'name': name,
            'total_versions': total_versions,
            'latest_version': latest_version['version'],
            'created_at': versions[-1]['created_at'],
            'last_updated': versions[0]['created_at'],
            'avg_content_length': avg_content_length,
            'current_content_length': len(latest_version['content']),
            'update_frequency_days': update_frequency,
            'most_used_tags': sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:5],
            'content_growth': {
                'initial_length': content_lengths[-1] if content_lengths else 0,
                'current_length': content_lengths[0] if content_lengths else 0,
                'growth_percentage': ((content_lengths[0] - content_lengths[-1]) / content_lengths[-1] * 100) if len(content_lengths) > 1 and content_lengths[-1] > 0 else 0
            }
        }
    
    def suggest_similar_prompts(self, content: str, limit: int = 5) -> List[Dict]:
        """
        Sugiere prompts similares basado en el contenido
        
        Args:
            content: Contenido para comparar
            limit: Número máximo de sugerencias
            
        Returns:
            Lista de prompts similares
        """
        # Implementación básica usando palabras clave comunes
        content_words = set(content.lower().split())
        all_prompts = self.db.search_prompts()
        
        similarities = []
        for prompt in all_prompts:
            prompt_details = self.get_version_details(prompt['id'])
            if prompt_details:
                prompt_words = set(prompt_details['content'].lower().split())
                
                # Calcular similitud básica (intersección de palabras)
                common_words = content_words.intersection(prompt_words)
                similarity = len(common_words) / max(len(content_words), len(prompt_words))
                
                if similarity > 0.1:  # Threshold mínimo
                    similarities.append({
                        'prompt': prompt,
                        'similarity': similarity
                    })
        
        # Ordenar por similitud y retornar top N
        similarities.sort(key=lambda x: x['similarity'], reverse=True)
        return [item['prompt'] for item in similarities[:limit]]
    
    def validate_prompt_name(self, name: str) -> Tuple[bool, str]:
        """
        Valida si un nombre de prompt es válido
        
        Args:
            name: Nombre a validar
            
        Returns:
            Tuple[bool, str]: (es_válido, mensaje)
        """
        if not name or not name.strip():
            return False, "El nombre no puede estar vacío"
        
        name = name.strip()
        
        if len(name) < 3:
            return False, "El nombre debe tener al menos 3 caracteres"
        
        if len(name) > 100:
            return False, "El nombre no puede tener más de 100 caracteres"
        
        # Caracteres permitidos: letras, números, guiones, guiones bajos
        import re
        if not re.match(r'^[a-zA-Z0-9_-]+$', name):
            return False, "Solo se permiten letras, números, guiones y guiones bajos"
        
        return True, "Nombre válido"
    
    def get_content_analysis(self, content: str) -> Dict:
        """
        Analiza el contenido de un prompt
        
        Args:
            content: Contenido a analizar
            
        Returns:
            Dict con análisis del contenido
        """
        words = content.split()
        characters = len(content)
        characters_no_spaces = len(content.replace(' ', ''))
        lines = len(content.split('\n'))
        
        # Análisis básico de complejidad
        unique_words = len(set(word.lower().strip('.,!?;:') for word in words))
        avg_word_length = sum(len(word) for word in words) / len(words) if words else 0
        
        # Detectar posibles variables o placeholders
        import re
        placeholders = re.findall(r'\{[^}]+\}|\[[^\]]+\]|<[^>]+>', content)
        
        return {
            'word_count': len(words),
            'character_count': characters,
            'character_count_no_spaces': characters_no_spaces,
            'line_count': lines,
            'unique_words': unique_words,
            'avg_word_length': avg_word_length,
            'vocabulary_richness': unique_words / len(words) if words else 0,
            'placeholders_found': len(placeholders),
            'placeholder_examples': placeholders[:5],  # Primeros 5 ejemplos
            'estimated_reading_time_seconds': len(words) * 0.25,  # ~4 palabras por segundo
        }
