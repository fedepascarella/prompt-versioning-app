"""
Sistema de testing paralelo de prompts con múltiples modelos
Permite ejecutar y comparar prompts en diferentes modelos de IA simultáneamente
"""
import asyncio
import time
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import json
import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from loguru import logger
import pandas as pd
import streamlit as st

from .azure_config import AzureOpenAIManager, get_azure_manager


@dataclass
class TestConfiguration:
    """Configuración para una prueba de prompt"""
    prompt_id: str
    prompt_content: str
    prompt_version: int
    models: List[str]
    test_iterations: int = 1
    temperature_variations: List[float] = field(default_factory=lambda: [0.7])
    max_tokens_variations: List[int] = field(default_factory=lambda: [1000])
    input_variables: Dict[str, str] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TestResult:
    """Resultado de una prueba individual"""
    test_id: str
    prompt_id: str
    prompt_content: str
    model: str
    response: str
    response_time: float
    tokens_used: Dict[str, int]
    temperature: float
    max_tokens: int
    timestamp: datetime
    success: bool
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "test_id": self.test_id,
            "prompt_id": self.prompt_id,
            "prompt_content": self.prompt_content,
            "model": self.model,
            "response": self.response,
            "response_time": self.response_time,
            "tokens_used": self.tokens_used,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "timestamp": self.timestamp.isoformat(),
            "success": self.success,
            "error_message": self.error_message,
            "metadata": self.metadata
        }


@dataclass
class TestSession:
    """Sesión de testing con múltiples resultados"""
    session_id: str
    configuration: TestConfiguration
    results: List[TestResult]
    start_time: datetime
    end_time: Optional[datetime] = None
    status: str = "pending"  # pending, running, completed, failed
    summary: Dict[str, Any] = field(default_factory=dict)


class ParallelPromptTester:
    """Sistema principal de testing paralelo"""

    def __init__(self, azure_manager: Optional[AzureOpenAIManager] = None):
        self.azure_manager = azure_manager or get_azure_manager()
        self.test_sessions: Dict[str, TestSession] = {}
        self.current_session: Optional[TestSession] = None
        self._setup_logging()

    def _setup_logging(self):
        """Configura el sistema de logging"""
        logger.add(
            "logs/parallel_testing_{time}.log",
            rotation="1 day",
            retention="30 days",
            level="DEBUG",
            format="{time} | {level} | {message}"
        )

    def create_test_session(self, config: TestConfiguration) -> TestSession:
        """Crea una nueva sesión de testing"""
        session_id = self._generate_session_id()
        session = TestSession(
            session_id=session_id,
            configuration=config,
            results=[],
            start_time=datetime.now()
        )
        self.test_sessions[session_id] = session
        self.current_session = session
        logger.info(f"Sesión de testing creada: {session_id}")
        return session

    def _generate_session_id(self) -> str:
        """Genera un ID único para la sesión"""
        timestamp = datetime.now().isoformat()
        hash_input = f"{timestamp}{len(self.test_sessions)}".encode()
        return hashlib.sha256(hash_input).hexdigest()[:12]

    def _generate_test_id(self, session_id: str, index: int) -> str:
        """Genera un ID único para cada test"""
        return f"{session_id}_{index:04d}"

    async def run_single_test_async(
        self,
        prompt: str,
        model: str,
        temperature: float,
        max_tokens: int,
        test_id: str,
        prompt_id: str
    ) -> TestResult:
        """Ejecuta un test individual de forma asíncrona"""
        start_time = time.time()

        try:
            # Realizar llamada al modelo
            result = await self.azure_manager.call_model_async(
                prompt=prompt,
                model_name=model,
                temperature=temperature,
                max_tokens=max_tokens
            )

            response_time = time.time() - start_time

            if result.get("success"):
                return TestResult(
                    test_id=test_id,
                    prompt_id=prompt_id,
                    prompt_content=prompt,
                    model=model,
                    response=result.get("response", ""),
                    response_time=response_time,
                    tokens_used=result.get("usage", {}),
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timestamp=datetime.now(),
                    success=True,
                    metadata={"finish_reason": result.get("finish_reason")}
                )
            else:
                return TestResult(
                    test_id=test_id,
                    prompt_id=prompt_id,
                    prompt_content=prompt,
                    model=model,
                    response="",
                    response_time=response_time,
                    tokens_used={},
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timestamp=datetime.now(),
                    success=False,
                    error_message=result.get("error", "Error desconocido")
                )

        except Exception as e:
            logger.error(f"Error en test {test_id}: {e}")
            return TestResult(
                test_id=test_id,
                prompt_id=prompt_id,
                prompt_content=prompt,
                model=model,
                response="",
                response_time=time.time() - start_time,
                tokens_used={},
                temperature=temperature,
                max_tokens=max_tokens,
                timestamp=datetime.now(),
                success=False,
                error_message=str(e)
            )

    async def run_parallel_tests_async(
        self,
        session: TestSession,
        progress_callback: Optional[callable] = None
    ) -> TestSession:
        """Ejecuta todos los tests de una sesión en paralelo"""
        config = session.configuration
        session.status = "running"

        # Preparar todas las combinaciones de tests
        test_tasks = []
        test_index = 0

        for model in config.models:
            for temperature in config.temperature_variations:
                for max_tokens in config.max_tokens_variations:
                    for iteration in range(config.test_iterations):
                        # Procesar variables en el prompt si existen
                        prompt_content = self._process_prompt_variables(
                            config.prompt_content,
                            config.input_variables
                        )

                        test_id = self._generate_test_id(session.session_id, test_index)
                        test_index += 1

                        task = self.run_single_test_async(
                            prompt=prompt_content,
                            model=model,
                            temperature=temperature,
                            max_tokens=max_tokens,
                            test_id=test_id,
                            prompt_id=config.prompt_id
                        )
                        test_tasks.append(task)

        logger.info(f"Ejecutando {len(test_tasks)} tests en paralelo")

        # Ejecutar todos los tests en paralelo
        completed = 0
        for future in asyncio.as_completed(test_tasks):
            result = await future
            session.results.append(result)
            completed += 1

            if progress_callback:
                progress_callback(completed, len(test_tasks))

            logger.debug(f"Test completado: {result.test_id} - Modelo: {result.model}")

        # Actualizar estado de la sesión
        session.end_time = datetime.now()
        session.status = "completed"
        session.summary = self._generate_session_summary(session)

        logger.info(f"Sesión {session.session_id} completada con {len(session.results)} resultados")

        return session

    def run_parallel_tests(
        self,
        config: TestConfiguration,
        progress_callback: Optional[callable] = None
    ) -> TestSession:
        """Versión síncrona del testing paralelo"""
        session = self.create_test_session(config)
        return asyncio.run(self.run_parallel_tests_async(session, progress_callback))

    def _process_prompt_variables(
        self,
        prompt: str,
        variables: Dict[str, str]
    ) -> str:
        """Procesa variables en el prompt"""
        processed_prompt = prompt
        for key, value in variables.items():
            placeholder = f"{{{key}}}"
            processed_prompt = processed_prompt.replace(placeholder, value)
        return processed_prompt

    def _generate_session_summary(self, session: TestSession) -> Dict[str, Any]:
        """Genera un resumen de la sesión de testing"""
        results = session.results
        successful_results = [r for r in results if r.success]
        failed_results = [r for r in results if not r.success]

        # Calcular métricas por modelo
        model_metrics = {}
        for model in session.configuration.models:
            model_results = [r for r in successful_results if r.model == model]
            if model_results:
                model_metrics[model] = {
                    "count": len(model_results),
                    "avg_response_time": sum(r.response_time for r in model_results) / len(model_results),
                    "avg_tokens": {
                        "prompt": sum(r.tokens_used.get("prompt_tokens", 0) for r in model_results) / len(model_results),
                        "completion": sum(r.tokens_used.get("completion_tokens", 0) for r in model_results) / len(model_results),
                        "total": sum(r.tokens_used.get("total_tokens", 0) for r in model_results) / len(model_results)
                    },
                    "success_rate": len(model_results) / len([r for r in results if r.model == model])
                }

        return {
            "total_tests": len(results),
            "successful_tests": len(successful_results),
            "failed_tests": len(failed_results),
            "success_rate": len(successful_results) / len(results) if results else 0,
            "total_duration": (session.end_time - session.start_time).total_seconds() if session.end_time else 0,
            "models_tested": len(session.configuration.models),
            "temperature_variations": len(session.configuration.temperature_variations),
            "model_metrics": model_metrics,
            "errors": [{"model": r.model, "error": r.error_message} for r in failed_results]
        }

    def get_session_results_df(self, session_id: str) -> pd.DataFrame:
        """Convierte los resultados de una sesión a DataFrame"""
        session = self.test_sessions.get(session_id)
        if not session:
            return pd.DataFrame()

        results_data = []
        for result in session.results:
            results_data.append({
                "Test ID": result.test_id,
                "Model": result.model,
                "Temperature": result.temperature,
                "Max Tokens": result.max_tokens,
                "Response Time (s)": result.response_time,
                "Prompt Tokens": result.tokens_used.get("prompt_tokens", 0),
                "Completion Tokens": result.tokens_used.get("completion_tokens", 0),
                "Total Tokens": result.tokens_used.get("total_tokens", 0),
                "Success": result.success,
                "Error": result.error_message,
                "Response Length": len(result.response) if result.response else 0,
                "Timestamp": result.timestamp
            })

        return pd.DataFrame(results_data)

    def compare_model_responses(
        self,
        session_id: str,
        metric: str = "response_time"
    ) -> Dict[str, Any]:
        """Compara respuestas entre modelos"""
        session = self.test_sessions.get(session_id)
        if not session:
            return {}

        comparison = {}
        for model in session.configuration.models:
            model_results = [r for r in session.results if r.model == model and r.success]

            if model_results:
                if metric == "response_time":
                    values = [r.response_time for r in model_results]
                elif metric == "tokens":
                    values = [r.tokens_used.get("total_tokens", 0) for r in model_results]
                elif metric == "response_length":
                    values = [len(r.response) for r in model_results]
                else:
                    values = []

                if values:
                    comparison[model] = {
                        "min": min(values),
                        "max": max(values),
                        "avg": sum(values) / len(values),
                        "median": sorted(values)[len(values) // 2],
                        "count": len(values)
                    }

        return comparison

    def export_session_results(
        self,
        session_id: str,
        format: str = "json"
    ) -> Optional[str]:
        """Exporta los resultados de una sesión"""
        session = self.test_sessions.get(session_id)
        if not session:
            return None

        if format == "json":
            export_data = {
                "session_id": session.session_id,
                "configuration": {
                    "prompt_id": session.configuration.prompt_id,
                    "models": session.configuration.models,
                    "test_iterations": session.configuration.test_iterations,
                    "temperature_variations": session.configuration.temperature_variations,
                    "max_tokens_variations": session.configuration.max_tokens_variations
                },
                "summary": session.summary,
                "results": [r.to_dict() for r in session.results],
                "start_time": session.start_time.isoformat(),
                "end_time": session.end_time.isoformat() if session.end_time else None
            }
            return json.dumps(export_data, indent=2)

        elif format == "csv":
            df = self.get_session_results_df(session_id)
            return df.to_csv(index=False)

        return None

    def get_response_variations(
        self,
        session_id: str,
        model: str
    ) -> List[str]:
        """Obtiene todas las variaciones de respuesta de un modelo"""
        session = self.test_sessions.get(session_id)
        if not session:
            return []

        responses = [
            r.response
            for r in session.results
            if r.model == model and r.success and r.response
        ]

        # Eliminar duplicados manteniendo el orden
        seen = set()
        unique_responses = []
        for response in responses:
            if response not in seen:
                seen.add(response)
                unique_responses.append(response)

        return unique_responses

    def calculate_consistency_score(
        self,
        session_id: str,
        model: str
    ) -> float:
        """Calcula el score de consistencia de un modelo"""
        responses = self.get_response_variations(session_id, model)

        if len(responses) <= 1:
            return 1.0

        # Calcular similitud promedio entre respuestas
        from difflib import SequenceMatcher

        similarities = []
        for i in range(len(responses)):
            for j in range(i + 1, len(responses)):
                ratio = SequenceMatcher(None, responses[i], responses[j]).ratio()
                similarities.append(ratio)

        return sum(similarities) / len(similarities) if similarities else 0.0


def get_parallel_tester() -> ParallelPromptTester:
    """Obtiene o crea el tester paralelo para Streamlit"""
    if 'parallel_tester' not in st.session_state:
        st.session_state.parallel_tester = ParallelPromptTester()
    return st.session_state.parallel_tester