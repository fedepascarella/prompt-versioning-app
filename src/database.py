import sqlite3
import json
import datetime
import hashlib
import os
from pathlib import Path

class Database:
    def __init__(self, db_path="data/prompt_versions.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_database()
    
    def init_database(self):
        """Inicializa la base de datos con las tablas necesarias"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Tabla principal de prompts
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS prompts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    description TEXT,
                    tags TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1,
                    file_size INTEGER,
                    character_count INTEGER,
                    word_count INTEGER,
                    UNIQUE(name, version)
                )
            ''')
            
            # Tabla de metadatos
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS prompt_metadata (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    prompt_id INTEGER,
                    key TEXT NOT NULL,
                    value TEXT,
                    FOREIGN KEY (prompt_id) REFERENCES prompts (id) ON DELETE CASCADE
                )
            ''')
            
            # Tabla de comparaciones (historial)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS comparisons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    prompt_a_id INTEGER,
                    prompt_b_id INTEGER,
                    similarity_score REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (prompt_a_id) REFERENCES prompts (id) ON DELETE CASCADE,
                    FOREIGN KEY (prompt_b_id) REFERENCES prompts (id) ON DELETE CASCADE
                )
            ''')
            
            # Tabla de configuración
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS app_config (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Índices para mejor rendimiento
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_prompts_name ON prompts(name)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_prompts_created_at ON prompts(created_at)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_prompts_hash ON prompts(content_hash)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_metadata_prompt_id ON prompt_metadata(prompt_id)')
            
            conn.commit()
    
    def save_prompt_version(self, name, content, description="", tags=None):
        """Guarda una nueva versión de un prompt"""
        if tags is None:
            tags = []
        
        content_hash = hashlib.sha256(content.encode()).hexdigest()
        tags_str = json.dumps(tags) if tags else ""
        character_count = len(content)
        word_count = len(content.split())
        file_size = len(content.encode('utf-8'))
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Verificar si ya existe esta versión exacta
            cursor.execute('''
                SELECT id FROM prompts 
                WHERE name = ? AND content_hash = ?
            ''', (name, content_hash))
            
            if cursor.fetchone():
                return False, "Esta versión ya existe"
            
            # Obtener el siguiente número de versión
            cursor.execute('''
                SELECT COALESCE(MAX(version), 0) + 1 
                FROM prompts 
                WHERE name = ?
            ''', (name,))
            next_version = cursor.fetchone()[0]
            
            # Insertar nueva versión
            cursor.execute('''
                INSERT INTO prompts (
                    name, version, content, content_hash, description, tags,
                    file_size, character_count, word_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (name, next_version, content, content_hash, description, 
                  tags_str, file_size, character_count, word_count))
            
            prompt_id = cursor.lastrowid
            
            # Guardar metadatos adicionales
            metadata = {
                'creation_source': 'streamlit_app',
                'version_type': 'manual',
                'content_type': 'text/plain'
            }
            
            for key, value in metadata.items():
                cursor.execute('''
                    INSERT INTO prompt_metadata (prompt_id, key, value)
                    VALUES (?, ?, ?)
                ''', (prompt_id, key, str(value)))
            
            conn.commit()
            return True, f"Versión {next_version} guardada exitosamente"
    
    def get_prompt_versions(self, name):
        """Obtiene todas las versiones de un prompt"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, version, content, description, tags, created_at,
                       character_count, word_count, content_hash
                FROM prompts 
                WHERE name = ? AND is_active = 1
                ORDER BY version DESC
            ''', (name,))
            
            versions = []
            for row in cursor.fetchall():
                versions.append({
                    'id': row[0],
                    'version': row[1],
                    'content': row[2],
                    'description': row[3],
                    'tags': json.loads(row[4]) if row[4] else [],
                    'created_at': row[5],
                    'character_count': row[6],
                    'word_count': row[7],
                    'content_hash': row[8]
                })
            
            return versions
    
    def get_latest_version(self, name):
        """Obtiene la última versión de un prompt"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT content, description, tags
                FROM prompts 
                WHERE name = ? AND is_active = 1
                ORDER BY version DESC 
                LIMIT 1
            ''', (name,))
            
            row = cursor.fetchone()
            if row:
                return {
                    'content': row[0],
                    'description': row[1],
                    'tags': json.loads(row[2]) if row[2] else []
                }
            return None
    
    def get_all_prompt_names(self):
        """Obtiene todos los nombres de prompts únicos"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT DISTINCT name 
                FROM prompts 
                WHERE is_active = 1
                ORDER BY name
            ''')
            return [row[0] for row in cursor.fetchall()]
    
    def get_version_by_id(self, version_id):
        """Obtiene una versión específica por ID"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, name, version, content, description, tags, created_at,
                       content_hash, character_count, word_count
                FROM prompts 
                WHERE id = ? AND is_active = 1
            ''', (version_id,))
            
            row = cursor.fetchone()
            if row:
                return {
                    'id': row[0],
                    'name': row[1],
                    'version': row[2],
                    'content': row[3],
                    'description': row[4],
                    'tags': json.loads(row[5]) if row[5] else [],
                    'created_at': row[6],
                    'content_hash': row[7],
                    'character_count': row[8],
                    'word_count': row[9]
                }
            return None
    
    def search_prompts(self, search_term="", prompt_name=None, date_range=None):
        """Busca prompts por contenido, nombre o rango de fechas"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            query = '''
                SELECT id, name, version, description, created_at, tags
                FROM prompts 
                WHERE is_active = 1
            '''
            params = []
            
            if search_term:
                query += ' AND (content LIKE ? OR description LIKE ?)'
                params.extend([f'%{search_term}%', f'%{search_term}%'])
            
            if prompt_name:
                query += ' AND name = ?'
                params.append(prompt_name)
            
            if date_range and len(date_range) == 2:
                query += ' AND created_at BETWEEN ? AND ?'
                params.extend([date_range[0], date_range[1]])
            
            query += ' ORDER BY created_at DESC'
            
            cursor.execute(query, params)
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    'id': row[0],
                    'name': row[1],
                    'version': row[2],
                    'description': row[3],
                    'created_at': row[4],
                    'tags': json.loads(row[5]) if row[5] else []
                })
            
            return results
    
    def get_stats(self):
        """Obtiene estadísticas generales"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Total de prompts únicos
            cursor.execute('SELECT COUNT(DISTINCT name) FROM prompts WHERE is_active = 1')
            total_prompts = cursor.fetchone()[0]
            
            # Total de versiones
            cursor.execute('SELECT COUNT(*) FROM prompts WHERE is_active = 1')
            total_versions = cursor.fetchone()[0]
            
            # Prompts con actividad reciente (últimos 30 días)
            cursor.execute('''
                SELECT COUNT(DISTINCT name) 
                FROM prompts 
                WHERE is_active = 1 AND created_at >= datetime('now', '-30 days')
            ''')
            active_prompts = cursor.fetchone()[0]
            
            return {
                'total_prompts': total_prompts,
                'total_versions': total_versions,
                'active_prompts': active_prompts
            }
    
    def get_recent_activity(self, limit=10):
        """Obtiene actividad reciente"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT name, version, description, created_at
                FROM prompts 
                WHERE is_active = 1
                ORDER BY created_at DESC 
                LIMIT ?
            ''', (limit,))
            
            return [
                {
                    'name': row[0],
                    'version': row[1],
                    'description': row[2],
                    'created_at': row[3]
                }
                for row in cursor.fetchall()
            ]
    
    def save_comparison(self, prompt_a_id, prompt_b_id, similarity_score):
        """Guarda el resultado de una comparación"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO comparisons (prompt_a_id, prompt_b_id, similarity_score)
                VALUES (?, ?, ?)
            ''', (prompt_a_id, prompt_b_id, similarity_score))
            conn.commit()
    
    def get_database_stats(self):
        """Obtiene estadísticas de la base de datos"""
        db_size = os.path.getsize(self.db_path) / (1024 * 1024)  # MB
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM prompts')
            total_records = cursor.fetchone()[0]
        
        return {
            'size_mb': db_size,
            'total_records': total_records,
            'last_cleanup': 'Nunca'  # Implementar tracking de limpieza
        }
    
    def cleanup_database(self):
        """Limpia registros antiguos o inactivos"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Eliminar comparaciones muy antiguas (más de 1 año)
            cursor.execute('''
                DELETE FROM comparisons 
                WHERE created_at < datetime('now', '-1 year')
            ''')
            
            deleted_comparisons = cursor.rowcount
            conn.commit()
            
            return deleted_comparisons
    
    def vacuum_database(self):
        """Comprime la base de datos"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('VACUUM')
    
    def create_backup(self):
        """Crea un backup de la base de datos"""
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = self.db_path.parent / f"backup_prompt_versions_{timestamp}.db"
        
        # Copiar archivo de base de datos
        import shutil
        shutil.copy2(self.db_path, backup_path)
        
        return str(backup_path)
    
    def get_detailed_stats(self):
        """Obtiene estadísticas detalladas para gráficos"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Actividad mensual
            cursor.execute('''
                SELECT strftime('%Y-%m', created_at) as month, COUNT(*) as count
                FROM prompts 
                WHERE is_active = 1 AND created_at >= datetime('now', '-12 months')
                GROUP BY month
                ORDER BY month
            ''')
            monthly_activity = [{'month': row[0], 'count': row[1]} for row in cursor.fetchall()]
            
            # Top prompts más versionados
            cursor.execute('''
                SELECT name, COUNT(*) as version_count
                FROM prompts 
                WHERE is_active = 1
                GROUP BY name
                ORDER BY version_count DESC
                LIMIT 10
            ''')
            top_versioned = [{'name': row[0], 'versions': row[1]} for row in cursor.fetchall()]
            
            # Uso de tags
            cursor.execute('''
                SELECT tags FROM prompts 
                WHERE is_active = 1 AND tags IS NOT NULL AND tags != ""
            ''')
            
            tag_counts = {}
            for row in cursor.fetchall():
                if row[0]:
                    tags = json.loads(row[0])
                    for tag in tags:
                        tag = tag.strip()
                        if tag:
                            tag_counts[tag] = tag_counts.get(tag, 0) + 1
            
            tag_usage = [{'tag': tag, 'count': count} for tag, count in tag_counts.items()]
            tag_usage.sort(key=lambda x: x['count'], reverse=True)
            
            return {
                'monthly_activity': monthly_activity,
                'top_versioned_prompts': top_versioned,
                'tag_usage': tag_usage[:10]  # Top 10 tags
            }
