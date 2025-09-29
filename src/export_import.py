import json
import csv
import datetime
import zipfile
import io
from typing import List, Dict, Any, Optional
import pandas as pd

class ExportImport:
    def __init__(self, database):
        self.db = database
    
    def export_prompts(self, prompt_names: List[str], format: str = 'json', include_metadata: bool = True) -> str:
        """
        Exporta prompts seleccionados en el formato especificado
        
        Args:
            prompt_names: Lista de nombres de prompts a exportar
            format: Formato de exportación ('json', 'csv', 'txt')
            include_metadata: Si incluir metadatos adicionales
            
        Returns:
            String con los datos exportados
        """
        if format.lower() == 'json':
            return self._export_json(prompt_names, include_metadata)
        elif format.lower() == 'csv':
            return self._export_csv(prompt_names, include_metadata)
        elif format.lower() == 'txt':
            return self._export_txt(prompt_names, include_metadata)
        else:
            raise ValueError(f"Formato no soportado: {format}")
    
    def _export_json(self, prompt_names: List[str], include_metadata: bool) -> str:
        """Exporta en formato JSON"""
        export_data = {
            'export_info': {
                'created_at': datetime.datetime.now().isoformat(),
                'format_version': '1.0',
                'total_prompts': len(prompt_names),
                'include_metadata': include_metadata
            },
            'prompts': []
        }
        
        for prompt_name in prompt_names:
            versions = self.db.get_prompt_versions(prompt_name)
            if versions:
                prompt_data = {
                    'name': prompt_name,
                    'total_versions': len(versions),
                    'versions': []
                }
                
                for version in versions:
                    version_data = {
                        'version': version['version'],
                        'content': version['content'],
                        'description': version['description'],
                        'tags': version['tags'],
                        'created_at': version['created_at'],
                        'content_hash': version['content_hash']
                    }
                    
                    if include_metadata:
                        version_data.update({
                            'character_count': version.get('character_count', 0),
                            'word_count': version.get('word_count', 0),
                            'metadata': self._get_version_metadata(version['id'])
                        })
                    
                    prompt_data['versions'].append(version_data)
                
                export_data['prompts'].append(prompt_data)
        
        return json.dumps(export_data, indent=2, ensure_ascii=False)
    
    def _export_csv(self, prompt_names: List[str], include_metadata: bool) -> str:
        """Exporta en formato CSV"""
        rows = []
        
        for prompt_name in prompt_names:
            versions = self.db.get_prompt_versions(prompt_name)
            for version in versions:
                row = {
                    'prompt_name': prompt_name,
                    'version': version['version'],
                    'content': version['content'],
                    'description': version['description'],
                    'tags': json.dumps(version['tags']),
                    'created_at': version['created_at'],
                    'content_hash': version['content_hash']
                }
                
                if include_metadata:
                    row.update({
                        'character_count': version.get('character_count', 0),
                        'word_count': version.get('word_count', 0)
                    })
                
                rows.append(row)
        
        if not rows:
            return ""
        
        # Convertir a CSV
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
        return output.getvalue()
    
    def _export_txt(self, prompt_names: List[str], include_metadata: bool) -> str:
        """Exporta en formato TXT"""
        output = []
        output.append("=" * 80)
        output.append("PROMPT EXPORT")
        output.append(f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        output.append(f"Total Prompts: {len(prompt_names)}")
        output.append("=" * 80)
        output.append("")
        
        for prompt_name in prompt_names:
            versions = self.db.get_prompt_versions(prompt_name)
            if versions:
                output.append(f"PROMPT: {prompt_name}")
                output.append("-" * 60)
                output.append(f"Total Versions: {len(versions)}")
                output.append("")
                
                for version in versions:
                    output.append(f"VERSION {version['version']}")
                    output.append(f"Created: {version['created_at']}")
                    if version['description']:
                        output.append(f"Description: {version['description']}")
                    if version['tags']:
                        output.append(f"Tags: {', '.join(version['tags'])}")
                    
                    if include_metadata:
                        output.append(f"Characters: {version.get('character_count', 0)}")
                        output.append(f"Words: {version.get('word_count', 0)}")
                    
                    output.append("")
                    output.append("CONTENT:")
                    output.append("-" * 30)
                    output.append(version['content'])
                    output.append("")
                    output.append("=" * 40)
                    output.append("")
        
        return "\n".join(output)
    
    def export_versions(self, version_ids: List[int]) -> str:
        """
        Exporta versiones específicas por ID
        
        Args:
            version_ids: Lista de IDs de versiones a exportar
            
        Returns:
            String JSON con las versiones exportadas
        """
        export_data = {
            'export_info': {
                'created_at': datetime.datetime.now().isoformat(),
                'format_version': '1.0',
                'total_versions': len(version_ids),
                'export_type': 'specific_versions'
            },
            'versions': []
        }
        
        for version_id in version_ids:
            version = self.db.get_version_by_id(version_id)
            if version:
                version_data = {
                    'id': version['id'],
                    'name': version['name'],
                    'version': version['version'],
                    'content': version['content'],
                    'description': version['description'],
                    'tags': version['tags'],
                    'created_at': version['created_at'],
                    'content_hash': version['content_hash'],
                    'character_count': version.get('character_count', 0),
                    'word_count': version.get('word_count', 0)
                }
                export_data['versions'].append(version_data)
        
        return json.dumps(export_data, indent=2, ensure_ascii=False)
    
    def preview_import(self, import_data: bytes, file_type: str) -> Dict:
        """
        Genera una vista previa de los datos a importar
        
        Args:
            import_data: Datos del archivo a importar
            file_type: Tipo de archivo ('json', 'csv', 'txt')
            
        Returns:
            Dict con vista previa de los datos
        """
        try:
            if file_type == 'json':
                return self._preview_json_import(import_data)
            elif file_type == 'csv':
                return self._preview_csv_import(import_data)
            elif file_type == 'txt':
                return self._preview_txt_import(import_data)
            else:
                return {'error': f'Tipo de archivo no soportado: {file_type}'}
        except Exception as e:
            return {'error': f'Error al procesar archivo: {str(e)}'}
    
    def _preview_json_import(self, import_data: bytes) -> Dict:
        """Vista previa de importación JSON"""
        data = json.loads(import_data.decode('utf-8'))
        
        preview = {
            'format': 'JSON',
            'valid': True,
            'summary': {}
        }
        
        if 'export_info' in data:
            preview['export_info'] = data['export_info']
        
        if 'prompts' in data:
            preview['summary']['total_prompts'] = len(data['prompts'])
            preview['summary']['prompt_names'] = [p['name'] for p in data['prompts'][:5]]
            preview['summary']['total_versions'] = sum(len(p.get('versions', [])) for p in data['prompts'])
        elif 'versions' in data:
            preview['summary']['total_versions'] = len(data['versions'])
            preview['summary']['prompt_names'] = list(set(v['name'] for v in data['versions']))[:5]
        
        return preview
    
    def _preview_csv_import(self, import_data: bytes) -> Dict:
        """Vista previa de importación CSV"""
        import pandas as pd
        
        df = pd.read_csv(io.StringIO(import_data.decode('utf-8')))
        
        preview = {
            'format': 'CSV',
            'valid': True,
            'summary': {
                'total_rows': len(df),
                'columns': list(df.columns),
                'prompt_names': df['prompt_name'].unique()[:5].tolist() if 'prompt_name' in df.columns else [],
                'sample_data': df.head(3).to_dict('records')
            }
        }
        
        return preview
    
    def _preview_txt_import(self, import_data: bytes) -> Dict:
        """Vista previa de importación TXT"""
        content = import_data.decode('utf-8')
        lines = content.split('\n')
        
        # Análisis básico del contenido
        prompt_sections = content.count('PROMPT:')
        version_sections = content.count('VERSION ')
        
        preview = {
            'format': 'TXT',
            'valid': True,
            'summary': {
                'total_lines': len(lines),
                'estimated_prompts': prompt_sections,
                'estimated_versions': version_sections,
                'preview_lines': lines[:10]
            }
        }
        
        return preview
    
    def import_prompts(self, import_data: bytes, file_type: str, overwrite_existing: bool = False, create_backup: bool = True) -> bool:
        """
        Importa prompts desde datos
        
        Args:
            import_data: Datos a importar
            file_type: Tipo de archivo
            overwrite_existing: Si sobrescribir prompts existentes
            create_backup: Si crear backup antes de importar
            
        Returns:
            bool: True si la importación fue exitosa
        """
        try:
            if create_backup:
                self.db.create_backup()
            
            if file_type == 'json':
                return self._import_json(import_data, overwrite_existing)
            elif file_type == 'csv':
                return self._import_csv(import_data, overwrite_existing)
            elif file_type == 'txt':
                return self._import_txt(import_data, overwrite_existing)
            else:
                return False
        except Exception as e:
            print(f"Error durante la importación: {str(e)}")
            return False
    
    def _import_json(self, import_data: bytes, overwrite_existing: bool) -> bool:
        """Importa desde JSON"""
        data = json.loads(import_data.decode('utf-8'))
        
        if 'prompts' in data:
            # Formato de exportación completa
            for prompt_data in data['prompts']:
                prompt_name = prompt_data['name']
                
                # Verificar si el prompt ya existe
                if not overwrite_existing:
                    existing = self.db.get_all_prompt_names()
                    if prompt_name in existing:
                        continue
                
                for version_data in prompt_data['versions']:
                    success, _ = self.db.save_prompt_version(
                        name=prompt_name,
                        content=version_data['content'],
                        description=version_data.get('description', ''),
                        tags=version_data.get('tags', [])
                    )
                    if not success and overwrite_existing:
                        # Si no se pudo guardar y estamos sobrescribiendo, 
                        # puede ser porque ya existe esa versión exacta
                        continue
        
        elif 'versions' in data:
            # Formato de versiones específicas
            for version_data in data['versions']:
                success, _ = self.db.save_prompt_version(
                    name=version_data['name'],
                    content=version_data['content'],
                    description=version_data.get('description', ''),
                    tags=version_data.get('tags', [])
                )
        
        return True
    
    def _import_csv(self, import_data: bytes, overwrite_existing: bool) -> bool:
        """Importa desde CSV"""
        df = pd.read_csv(io.StringIO(import_data.decode('utf-8')))
        
        for _, row in df.iterrows():
            # Verificar si el prompt ya existe
            if not overwrite_existing:
                existing = self.db.get_all_prompt_names()
                if row['prompt_name'] in existing:
                    continue
            
            tags = []
            if 'tags' in row and pd.notna(row['tags']):
                try:
                    tags = json.loads(row['tags'])
                except:
                    tags = str(row['tags']).split(',')
            
            success, _ = self.db.save_prompt_version(
                name=row['prompt_name'],
                content=row['content'],
                description=row.get('description', ''),
                tags=tags
            )
        
        return True
    
    def _import_txt(self, import_data: bytes, overwrite_existing: bool) -> bool:
        """Importa desde TXT (formato básico)"""
        content = import_data.decode('utf-8')
        
        # Parser básico para formato TXT
        # Este es un parser simple, se podría hacer más robusto
        sections = content.split('PROMPT:')
        
        for section in sections[1:]:  # Omitir la primera sección (header)
            lines = section.split('\n')
            if not lines:
                continue
            
            prompt_name = lines[0].strip()
            if not prompt_name:
                continue
            
            # Verificar si el prompt ya existe
            if not overwrite_existing:
                existing = self.db.get_all_prompt_names()
                if prompt_name in existing:
                    continue
            
            # Buscar contenido
            content_start = -1
            for i, line in enumerate(lines):
                if line.strip() == 'CONTENT:':
                    content_start = i + 2  # Saltar la línea de guiones
                    break
            
            if content_start == -1:
                continue
            
            # Extraer contenido hasta la siguiente separación
            content_lines = []
            for line in lines[content_start:]:
                if line.strip() == '=' * 40:
                    break
                content_lines.append(line)
            
            prompt_content = '\n'.join(content_lines).strip()
            
            if prompt_content:
                success, _ = self.db.save_prompt_version(
                    name=prompt_name,
                    content=prompt_content,
                    description='Importado desde archivo TXT',
                    tags=['importado']
                )
        
        return True
    
    def _get_version_metadata(self, version_id: int) -> Dict:
        """Obtiene metadatos adicionales de una versión"""
        # Esta función podría extenderse para obtener metadatos de la tabla prompt_metadata
        return {
            'version_id': version_id,
            'export_timestamp': datetime.datetime.now().isoformat()
        }
    
    def export_to_zip(self, prompt_names: List[str], include_formats: List[str] = None) -> bytes:
        """
        Exporta prompts a un archivo ZIP con múltiples formatos
        
        Args:
            prompt_names: Lista de nombres de prompts a exportar
            include_formats: Lista de formatos a incluir ('json', 'csv', 'txt')
            
        Returns:
            bytes: Contenido del archivo ZIP
        """
        if include_formats is None:
            include_formats = ['json', 'csv', 'txt']
        
        zip_buffer = io.BytesIO()
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            
            for format_type in include_formats:
                if format_type in ['json', 'csv', 'txt']:
                    export_data = self.export_prompts(prompt_names, format_type, True)
                    filename = f"prompts_export_{timestamp}.{format_type}"
                    zip_file.writestr(filename, export_data.encode('utf-8'))
            
            # Agregar archivo de información
            info_content = f"""Prompt Export Information
Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Total Prompts: {len(prompt_names)}
Formats Included: {', '.join(include_formats)}
Prompts Exported:
{chr(10).join(f"- {name}" for name in prompt_names)}
"""
            zip_file.writestr("export_info.txt", info_content.encode('utf-8'))
        
        zip_buffer.seek(0)
        return zip_buffer.read()
    
    def validate_import_data(self, import_data: bytes, file_type: str) -> Dict:
        """
        Valida los datos de importación antes de procesarlos
        
        Args:
            import_data: Datos a validar
            file_type: Tipo de archivo
            
        Returns:
            Dict con resultado de validación
        """
        validation_result = {
            'valid': False,
            'errors': [],
            'warnings': [],
            'summary': {}
        }
        
        try:
            if file_type == 'json':
                data = json.loads(import_data.decode('utf-8'))
                
                # Validar estructura JSON
                if 'prompts' in data:
                    for prompt in data['prompts']:
                        if 'name' not in prompt:
                            validation_result['errors'].append("Prompt sin nombre encontrado")
                        if 'versions' not in prompt:
                            validation_result['warnings'].append(f"Prompt '{prompt.get('name', 'sin nombre')}' sin versiones")
                
                elif 'versions' in data:
                    for version in data['versions']:
                        required_fields = ['name', 'content']
                        for field in required_fields:
                            if field not in version:
                                validation_result['errors'].append(f"Campo requerido '{field}' faltante en versión")
                
                else:
                    validation_result['errors'].append("Estructura JSON no reconocida")
            
            elif file_type == 'csv':
                df = pd.read_csv(io.StringIO(import_data.decode('utf-8')))
                
                required_columns = ['prompt_name', 'content']
                for col in required_columns:
                    if col not in df.columns:
                        validation_result['errors'].append(f"Columna requerida '{col}' faltante")
                
                # Verificar filas vacías
                empty_rows = df[df['content'].isna()].shape[0]
                if empty_rows > 0:
                    validation_result['warnings'].append(f"{empty_rows} filas con contenido vacío")
            
            elif file_type == 'txt':
                content = import_data.decode('utf-8')
                if 'PROMPT:' not in content:
                    validation_result['warnings'].append("Formato TXT no estándar detectado")
            
            validation_result['valid'] = len(validation_result['errors']) == 0
            
        except Exception as e:
            validation_result['errors'].append(f"Error al procesar archivo: {str(e)}")
        
        return validation_result
