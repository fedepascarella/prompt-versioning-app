"""
Sistema de gestión de sesiones y historial persistente
Maneja sesiones de comparación y testing con almacenamiento persistente
"""
import json
import sqlite3
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from pathlib import Path
import hashlib
import pickle
import gzip
from loguru import logger

from .parallel_testing import TestSession, TestResult, TestConfiguration
from .advanced_metrics import ComparisonResult, ResponseMetrics


@dataclass
class ComparisonSession:
    """Sesión de comparación entre modelos"""
    session_id: str
    name: str
    description: str
    prompt_versions: List[str]  # IDs de versiones de prompts
    models_tested: List[str]
    comparison_results: List[Dict[str, Any]]  # Resultados serializados
    metrics_summary: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    is_archived: bool = False


@dataclass
class SessionFilter:
    """Filtros para búsqueda de sesiones"""
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    session_type: Optional[str] = None  # 'testing', 'comparison', 'all'
    models: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    search_term: Optional[str] = None
    is_archived: Optional[bool] = None


class SessionManager:
    """Gestor principal de sesiones"""

    def __init__(self, db_path: str = "data/sessions.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
        self._setup_logging()

    def _setup_logging(self):
        """Configura el sistema de logging"""
        logger.add(
            "logs/session_manager_{time}.log",
            rotation="1 day",
            retention="30 days",
            level="DEBUG",
            format="{time} | {level} | {message}"
        )

    def _init_database(self):
        """Inicializa la base de datos de sesiones"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Tabla principal de sesiones
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    session_type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP,
                    updated_at TIMESTAMP,
                    tags TEXT,
                    metadata TEXT,
                    is_archived BOOLEAN DEFAULT 0,
                    data_blob BLOB
                )
            ''')

            # Tabla de resultados de testing
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS test_sessions (
                    session_id TEXT PRIMARY KEY,
                    prompt_id TEXT,
                    prompt_version INTEGER,
                    models_tested TEXT,
                    total_tests INTEGER,
                    successful_tests INTEGER,
                    average_response_time REAL,
                    summary_data TEXT,
                    FOREIGN KEY (session_id) REFERENCES sessions (session_id) ON DELETE CASCADE
                )
            ''')

            # Tabla de resultados de comparación
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS comparison_sessions (
                    session_id TEXT PRIMARY KEY,
                    prompt_versions TEXT,
                    models_compared TEXT,
                    comparison_count INTEGER,
                    average_similarity REAL,
                    best_model TEXT,
                    summary_data TEXT,
                    FOREIGN KEY (session_id) REFERENCES sessions (session_id) ON DELETE CASCADE
                )
            ''')

            # Tabla de métricas de rendimiento
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    model TEXT,
                    metric_name TEXT,
                    metric_value REAL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (session_id) REFERENCES sessions (session_id) ON DELETE CASCADE
                )
            ''')

            # Índices para optimización
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_type ON sessions(session_type)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_created_at ON sessions(created_at)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_archived ON sessions(is_archived)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_performance_model ON performance_metrics(model)')

            conn.commit()

    def save_test_session(self, test_session: TestSession) -> bool:
        """Guarda una sesión de testing"""
        try:
            session_data = {
                'session_type': 'testing',
                'configuration': asdict(test_session.configuration),
                'results': [asdict(result) for result in test_session.results],
                'summary': test_session.summary,
                'start_time': test_session.start_time.isoformat(),
                'end_time': test_session.end_time.isoformat() if test_session.end_time else None,
                'status': test_session.status
            }

            # Comprimir datos para eficiencia
            compressed_data = gzip.compress(pickle.dumps(session_data))

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Insertar sesión principal
                cursor.execute('''
                    INSERT OR REPLACE INTO sessions (
                        session_id, session_type, name, description, created_at, updated_at,
                        tags, metadata, data_blob
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    test_session.session_id,
                    'testing',
                    f"Test Session - {test_session.configuration.prompt_id}",
                    f"Testing with {len(test_session.configuration.models)} models",
                    test_session.start_time,
                    datetime.now(),
                    json.dumps(test_session.configuration.tags),
                    json.dumps(test_session.configuration.metadata),
                    compressed_data
                ))

                # Insertar detalles específicos de testing
                cursor.execute('''
                    INSERT OR REPLACE INTO test_sessions (
                        session_id, prompt_id, prompt_version, models_tested,
                        total_tests, successful_tests, average_response_time, summary_data
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    test_session.session_id,
                    test_session.configuration.prompt_id,
                    test_session.configuration.prompt_version,
                    json.dumps(test_session.configuration.models),
                    len(test_session.results),
                    len([r for r in test_session.results if r.success]),
                    test_session.summary.get('total_duration', 0) / len(test_session.results) if test_session.results else 0,
                    json.dumps(test_session.summary)
                ))

                # Guardar métricas de rendimiento
                for result in test_session.results:
                    if result.success:
                        cursor.execute('''
                            INSERT INTO performance_metrics (
                                session_id, model, metric_name, metric_value
                            ) VALUES (?, ?, ?, ?)
                        ''', (test_session.session_id, result.model, 'response_time', result.response_time))

                        if result.tokens_used:
                            for metric, value in result.tokens_used.items():
                                cursor.execute('''
                                    INSERT INTO performance_metrics (
                                        session_id, model, metric_name, metric_value
                                    ) VALUES (?, ?, ?, ?)
                                ''', (test_session.session_id, result.model, metric, value))

                conn.commit()

            logger.info(f"Sesión de testing guardada: {test_session.session_id}")
            return True

        except Exception as e:
            logger.error(f"Error guardando sesión de testing: {e}")
            return False

    def save_comparison_session(self, comparison_session: ComparisonSession) -> bool:
        """Guarda una sesión de comparación"""
        try:
            session_data = {
                'session_type': 'comparison',
                'prompt_versions': comparison_session.prompt_versions,
                'models_tested': comparison_session.models_tested,
                'comparison_results': comparison_session.comparison_results,
                'metrics_summary': comparison_session.metrics_summary
            }

            # Comprimir datos
            compressed_data = gzip.compress(pickle.dumps(session_data))

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Insertar sesión principal
                cursor.execute('''
                    INSERT OR REPLACE INTO sessions (
                        session_id, session_type, name, description, created_at, updated_at,
                        tags, metadata, data_blob, is_archived
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    comparison_session.session_id,
                    'comparison',
                    comparison_session.name,
                    comparison_session.description,
                    comparison_session.created_at,
                    comparison_session.updated_at,
                    json.dumps(comparison_session.tags),
                    json.dumps(comparison_session.metadata),
                    compressed_data,
                    comparison_session.is_archived
                ))

                # Insertar detalles específicos de comparación
                avg_similarity = 0
                if comparison_session.comparison_results:
                    similarities = [r.get('cosine_similarity', 0) for r in comparison_session.comparison_results]
                    avg_similarity = sum(similarities) / len(similarities)

                cursor.execute('''
                    INSERT OR REPLACE INTO comparison_sessions (
                        session_id, prompt_versions, models_compared,
                        comparison_count, average_similarity, summary_data
                    ) VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    comparison_session.session_id,
                    json.dumps(comparison_session.prompt_versions),
                    json.dumps(comparison_session.models_tested),
                    len(comparison_session.comparison_results),
                    avg_similarity,
                    json.dumps(comparison_session.metrics_summary)
                ))

                conn.commit()

            logger.info(f"Sesión de comparación guardada: {comparison_session.session_id}")
            return True

        except Exception as e:
            logger.error(f"Error guardando sesión de comparación: {e}")
            return False

    def load_test_session(self, session_id: str) -> Optional[TestSession]:
        """Carga una sesión de testing"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT data_blob FROM sessions
                    WHERE session_id = ? AND session_type = 'testing'
                ''', (session_id,))

                row = cursor.fetchone()
                if not row:
                    return None

                # Descomprimir y deserializar datos
                session_data = pickle.loads(gzip.decompress(row[0]))

                # Reconstruir objetos
                config = TestConfiguration(**session_data['configuration'])
                results = [TestResult(**result_data) for result_data in session_data['results']]

                session = TestSession(
                    session_id=session_id,
                    configuration=config,
                    results=results,
                    start_time=datetime.fromisoformat(session_data['start_time']),
                    end_time=datetime.fromisoformat(session_data['end_time']) if session_data['end_time'] else None,
                    status=session_data['status'],
                    summary=session_data['summary']
                )

                return session

        except Exception as e:
            logger.error(f"Error cargando sesión de testing: {e}")
            return None

    def load_comparison_session(self, session_id: str) -> Optional[ComparisonSession]:
        """Carga una sesión de comparación"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT s.*, cs.summary_data
                    FROM sessions s
                    JOIN comparison_sessions cs ON s.session_id = cs.session_id
                    WHERE s.session_id = ? AND s.session_type = 'comparison'
                ''', (session_id,))

                row = cursor.fetchone()
                if not row:
                    return None

                # Descomprimir datos
                session_data = pickle.loads(gzip.decompress(row[9]))  # data_blob

                session = ComparisonSession(
                    session_id=row[0],
                    name=row[2],
                    description=row[3],
                    prompt_versions=session_data['prompt_versions'],
                    models_tested=session_data['models_tested'],
                    comparison_results=session_data['comparison_results'],
                    metrics_summary=session_data['metrics_summary'],
                    created_at=datetime.fromisoformat(row[4]),
                    updated_at=datetime.fromisoformat(row[5]),
                    tags=json.loads(row[6]) if row[6] else [],
                    metadata=json.loads(row[7]) if row[7] else {},
                    is_archived=bool(row[8])
                )

                return session

        except Exception as e:
            logger.error(f"Error cargando sesión de comparación: {e}")
            return None

    def list_sessions(
        self,
        session_filter: Optional[SessionFilter] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Lista sesiones con filtros opcionales"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                query = '''
                    SELECT session_id, session_type, name, description,
                           created_at, updated_at, tags, is_archived
                    FROM sessions
                    WHERE 1=1
                '''
                params = []

                if session_filter:
                    if session_filter.date_from:
                        query += ' AND created_at >= ?'
                        params.append(session_filter.date_from)

                    if session_filter.date_to:
                        query += ' AND created_at <= ?'
                        params.append(session_filter.date_to)

                    if session_filter.session_type and session_filter.session_type != 'all':
                        query += ' AND session_type = ?'
                        params.append(session_filter.session_type)

                    if session_filter.search_term:
                        query += ' AND (name LIKE ? OR description LIKE ?)'
                        search_pattern = f'%{session_filter.search_term}%'
                        params.extend([search_pattern, search_pattern])

                    if session_filter.is_archived is not None:
                        query += ' AND is_archived = ?'
                        params.append(session_filter.is_archived)

                query += ' ORDER BY created_at DESC LIMIT ? OFFSET ?'
                params.extend([limit, offset])

                cursor.execute(query, params)

                sessions = []
                for row in cursor.fetchall():
                    session = {
                        'session_id': row[0],
                        'session_type': row[1],
                        'name': row[2],
                        'description': row[3],
                        'created_at': row[4],
                        'updated_at': row[5],
                        'tags': json.loads(row[6]) if row[6] else [],
                        'is_archived': bool(row[7])
                    }
                    sessions.append(session)

                return sessions

        except Exception as e:
            logger.error(f"Error listando sesiones: {e}")
            return []

    def get_session_summary(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Obtiene resumen de una sesión"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Obtener información básica
                cursor.execute('''
                    SELECT session_type, name, description, created_at, updated_at
                    FROM sessions WHERE session_id = ?
                ''', (session_id,))

                session_info = cursor.fetchone()
                if not session_info:
                    return None

                summary = {
                    'session_id': session_id,
                    'session_type': session_info[0],
                    'name': session_info[1],
                    'description': session_info[2],
                    'created_at': session_info[3],
                    'updated_at': session_info[4]
                }

                # Obtener información específica según el tipo
                if session_info[0] == 'testing':
                    cursor.execute('''
                        SELECT models_tested, total_tests, successful_tests,
                               average_response_time
                        FROM test_sessions WHERE session_id = ?
                    ''', (session_id,))

                    test_info = cursor.fetchone()
                    if test_info:
                        summary.update({
                            'models_tested': json.loads(test_info[0]),
                            'total_tests': test_info[1],
                            'successful_tests': test_info[2],
                            'success_rate': test_info[2] / test_info[1] if test_info[1] > 0 else 0,
                            'average_response_time': test_info[3]
                        })

                elif session_info[0] == 'comparison':
                    cursor.execute('''
                        SELECT models_compared, comparison_count, average_similarity
                        FROM comparison_sessions WHERE session_id = ?
                    ''', (session_id,))

                    comp_info = cursor.fetchone()
                    if comp_info:
                        summary.update({
                            'models_compared': json.loads(comp_info[0]),
                            'comparison_count': comp_info[1],
                            'average_similarity': comp_info[2]
                        })

                return summary

        except Exception as e:
            logger.error(f"Error obteniendo resumen de sesión: {e}")
            return None

    def delete_session(self, session_id: str) -> bool:
        """Elimina una sesión completamente"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM sessions WHERE session_id = ?', (session_id,))
                conn.commit()

                logger.info(f"Sesión eliminada: {session_id}")
                return True

        except Exception as e:
            logger.error(f"Error eliminando sesión: {e}")
            return False

    def archive_session(self, session_id: str) -> bool:
        """Archiva una sesión"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE sessions SET is_archived = 1, updated_at = ?
                    WHERE session_id = ?
                ''', (datetime.now(), session_id))
                conn.commit()

                logger.info(f"Sesión archivada: {session_id}")
                return True

        except Exception as e:
            logger.error(f"Error archivando sesión: {e}")
            return False

    def get_performance_trends(
        self,
        model: Optional[str] = None,
        days: int = 30
    ) -> Dict[str, Any]:
        """Obtiene tendencias de rendimiento"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                date_threshold = datetime.now() - timedelta(days=days)

                query = '''
                    SELECT pm.model, pm.metric_name,
                           AVG(pm.metric_value) as avg_value,
                           COUNT(*) as count,
                           DATE(pm.timestamp) as date
                    FROM performance_metrics pm
                    JOIN sessions s ON pm.session_id = s.session_id
                    WHERE s.created_at >= ?
                '''
                params = [date_threshold]

                if model:
                    query += ' AND pm.model = ?'
                    params.append(model)

                query += ' GROUP BY pm.model, pm.metric_name, DATE(pm.timestamp)'
                query += ' ORDER BY date DESC'

                cursor.execute(query, params)

                trends = {}
                for row in cursor.fetchall():
                    model_name = row[0]
                    metric_name = row[1]
                    avg_value = row[2]
                    count = row[3]
                    date = row[4]

                    if model_name not in trends:
                        trends[model_name] = {}

                    if metric_name not in trends[model_name]:
                        trends[model_name][metric_name] = []

                    trends[model_name][metric_name].append({
                        'date': date,
                        'avg_value': avg_value,
                        'count': count
                    })

                return trends

        except Exception as e:
            logger.error(f"Error obteniendo tendencias: {e}")
            return {}

    def cleanup_old_sessions(self, days: int = 90) -> int:
        """Limpia sesiones antiguas"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)

            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Eliminar sesiones archivadas muy antiguas
                cursor.execute('''
                    DELETE FROM sessions
                    WHERE is_archived = 1 AND created_at < ?
                ''', (cutoff_date,))

                deleted_count = cursor.rowcount
                conn.commit()

                logger.info(f"Sesiones archivadas eliminadas: {deleted_count}")
                return deleted_count

        except Exception as e:
            logger.error(f"Error limpiando sesiones antiguas: {e}")
            return 0

    def export_session_data(
        self,
        session_ids: List[str],
        format: str = "json"
    ) -> Optional[str]:
        """Exporta datos de sesiones"""
        try:
            export_data = []

            for session_id in session_ids:
                summary = self.get_session_summary(session_id)
                if summary:
                    if summary['session_type'] == 'testing':
                        session = self.load_test_session(session_id)
                        if session:
                            export_data.append({
                                'summary': summary,
                                'data': asdict(session)
                            })
                    elif summary['session_type'] == 'comparison':
                        session = self.load_comparison_session(session_id)
                        if session:
                            export_data.append({
                                'summary': summary,
                                'data': asdict(session)
                            })

            if format == "json":
                return json.dumps(export_data, indent=2, default=str)

            return None

        except Exception as e:
            logger.error(f"Error exportando datos: {e}")
            return None


def get_session_manager() -> SessionManager:
    """Obtiene o crea el gestor de sesiones para Streamlit"""
    import streamlit as st
    if 'session_manager' not in st.session_state:
        st.session_state.session_manager = SessionManager()
    return st.session_state.session_manager