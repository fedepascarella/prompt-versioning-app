"""
Módulo de configuración de Azure OpenAI con soporte para Azure Foundry
Gestiona las credenciales y configuraciones de múltiples modelos
"""
import os
import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from pathlib import Path
import asyncio
import aiohttp
from openai import AzureOpenAI, AsyncAzureOpenAI
from azure.identity import DefaultAzureCredential
from loguru import logger
from dotenv import load_dotenv
import streamlit as st

# Cargar variables de entorno
load_dotenv()

@dataclass
class ModelConfig:
    """Configuración de un modelo específico"""
    model_name: str
    deployment_name: str
    api_version: str = "2024-02-15-preview"
    temperature: float = 0.7
    max_tokens: int = 1000
    top_p: float = 0.95
    frequency_penalty: float = 0
    presence_penalty: float = 0
    stop_sequences: List[str] = field(default_factory=list)
    system_prompt: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model": self.deployment_name,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "top_p": self.top_p,
            "frequency_penalty": self.frequency_penalty,
            "presence_penalty": self.presence_penalty,
            "stop": self.stop_sequences if self.stop_sequences else None
        }

@dataclass
class AzureEndpoint:
    """Configuración de endpoint de Azure"""
    endpoint_url: str
    api_key: Optional[str] = None
    use_managed_identity: bool = False
    resource_group: Optional[str] = None
    subscription_id: Optional[str] = None

    def get_client(self, is_async: bool = False) -> Any:
        """Obtiene el cliente de Azure OpenAI"""
        try:
            if self.use_managed_identity:
                credential = DefaultAzureCredential()
                if is_async:
                    return AsyncAzureOpenAI(
                        azure_endpoint=self.endpoint_url,
                        azure_ad_token_provider=credential.get_token,
                        api_version="2024-02-15-preview"
                    )
                else:
                    return AzureOpenAI(
                        azure_endpoint=self.endpoint_url,
                        azure_ad_token_provider=credential.get_token,
                        api_version="2024-02-15-preview"
                    )
            else:
                if is_async:
                    return AsyncAzureOpenAI(
                        azure_endpoint=self.endpoint_url,
                        api_key=self.api_key,
                        api_version="2024-02-15-preview"
                    )
                else:
                    return AzureOpenAI(
                        azure_endpoint=self.endpoint_url,
                        api_key=self.api_key,
                        api_version="2024-02-15-preview"
                    )
        except Exception as e:
            logger.error(f"Error creando cliente Azure OpenAI: {e}")
            raise

class AzureOpenAIManager:
    """Gestor principal de Azure OpenAI"""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = Path(config_path) if config_path else Path("config/azure_config.json")
        self.endpoints: Dict[str, AzureEndpoint] = {}
        self.models: Dict[str, ModelConfig] = {}
        self.current_endpoint: Optional[str] = None
        self._load_config()
        self._setup_logging()

    def _setup_logging(self):
        """Configura el sistema de logging"""
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)

        logger.add(
            "logs/azure_openai_{time}.log",
            rotation="1 day",
            retention="30 days",
            level="DEBUG",
            format="{time} | {level} | {message}"
        )

    def _load_config(self):
        """Carga la configuración desde archivo o variables de entorno"""
        try:
            # Intentar cargar desde archivo
            if self.config_path.exists():
                with open(self.config_path, 'r') as f:
                    config = json.load(f)
                    self._parse_config(config)
                    logger.info(f"Configuración cargada desde {self.config_path}")

            # Cargar desde variables de entorno si están disponibles
            self._load_from_env()

        except Exception as e:
            logger.error(f"Error cargando configuración: {e}")
            self._create_default_config()

    def _load_from_env(self):
        """Carga configuración desde variables de entorno"""
        # Endpoint principal
        if endpoint_url := os.getenv("AZURE_OPENAI_ENDPOINT"):
            api_key = os.getenv("AZURE_OPENAI_API_KEY")
            use_managed_identity = os.getenv("AZURE_USE_MANAGED_IDENTITY", "false").lower() == "true"

            self.endpoints["default"] = AzureEndpoint(
                endpoint_url=endpoint_url,
                api_key=api_key,
                use_managed_identity=use_managed_identity
            )

            # Modelos predeterminados
            if deployment_name := os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"):
                self.models["default"] = ModelConfig(
                    model_name="default",
                    deployment_name=deployment_name,
                    api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
                )

            logger.info("Configuración cargada desde variables de entorno")

    def _parse_config(self, config: Dict[str, Any]):
        """Parsea la configuración del archivo JSON"""
        # Parsear endpoints
        for endpoint_name, endpoint_config in config.get("endpoints", {}).items():
            self.endpoints[endpoint_name] = AzureEndpoint(**endpoint_config)

        # Parsear modelos
        for model_name, model_config in config.get("models", {}).items():
            self.models[model_name] = ModelConfig(**model_config)

        # Establecer endpoint predeterminado
        self.current_endpoint = config.get("default_endpoint", list(self.endpoints.keys())[0] if self.endpoints else None)

    def _create_default_config(self):
        """Crea una configuración por defecto"""
        default_config = {
            "endpoints": {
                "default": {
                    "endpoint_url": "https://your-resource.openai.azure.com/",
                    "api_key": "your-api-key-here",
                    "use_managed_identity": False
                }
            },
            "models": {
                "gpt-4": {
                    "model_name": "gpt-4",
                    "deployment_name": "gpt-4-deployment",
                    "temperature": 0.7,
                    "max_tokens": 1000
                },
                "gpt-35-turbo": {
                    "model_name": "gpt-35-turbo",
                    "deployment_name": "gpt-35-turbo-deployment",
                    "temperature": 0.7,
                    "max_tokens": 1000
                }
            },
            "default_endpoint": "default"
        }

        # Crear directorio si no existe
        self.config_path.parent.mkdir(parents=True, exist_ok=True)

        # Guardar configuración por defecto
        with open(self.config_path, 'w') as f:
            json.dump(default_config, f, indent=2)

        logger.info(f"Configuración por defecto creada en {self.config_path}")

    def add_endpoint(self, name: str, endpoint: AzureEndpoint):
        """Añade un nuevo endpoint"""
        self.endpoints[name] = endpoint
        logger.info(f"Endpoint '{name}' añadido")

    def add_model(self, name: str, model: ModelConfig):
        """Añade una nueva configuración de modelo"""
        self.models[name] = model
        logger.info(f"Modelo '{name}' añadido")

    def get_endpoint(self, name: Optional[str] = None) -> Optional[AzureEndpoint]:
        """Obtiene un endpoint por nombre"""
        endpoint_name = name or self.current_endpoint
        return self.endpoints.get(endpoint_name) if endpoint_name else None

    def get_model(self, name: str) -> Optional[ModelConfig]:
        """Obtiene una configuración de modelo"""
        return self.models.get(name)

    def list_endpoints(self) -> List[str]:
        """Lista todos los endpoints disponibles"""
        return list(self.endpoints.keys())

    def list_models(self) -> List[str]:
        """Lista todos los modelos disponibles"""
        return list(self.models.keys())

    async def test_endpoint(self, endpoint_name: Optional[str] = None) -> Dict[str, Any]:
        """Prueba la conexión con un endpoint"""
        endpoint = self.get_endpoint(endpoint_name)
        if not endpoint:
            return {"success": False, "error": "Endpoint no encontrado"}

        try:
            client = endpoint.get_client(is_async=True)

            # Prueba simple con un mensaje corto
            response = await client.chat.completions.create(
                model=list(self.models.values())[0].deployment_name if self.models else "gpt-35-turbo",
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=5
            )

            return {
                "success": True,
                "endpoint": endpoint_name or self.current_endpoint,
                "response": response.choices[0].message.content
            }

        except Exception as e:
            logger.error(f"Error probando endpoint: {e}")
            return {"success": False, "error": str(e)}

    async def call_model_async(
        self,
        prompt: str,
        model_name: str,
        endpoint_name: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Llama a un modelo de forma asíncrona"""
        endpoint = self.get_endpoint(endpoint_name)
        model = self.get_model(model_name)

        if not endpoint or not model:
            logger.error(f"Endpoint o modelo no encontrado: {endpoint_name}, {model_name}")
            return {"error": "Endpoint o modelo no configurado"}

        try:
            client = endpoint.get_client(is_async=True)

            # Preparar mensajes
            messages = []
            if model.system_prompt:
                messages.append({"role": "system", "content": model.system_prompt})
            messages.append({"role": "user", "content": prompt})

            # Combinar configuración del modelo con kwargs
            params = model.to_dict()
            params.update(kwargs)

            # Realizar llamada
            response = await client.chat.completions.create(
                messages=messages,
                **params
            )

            return {
                "success": True,
                "model": model_name,
                "response": response.choices[0].message.content,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                "finish_reason": response.choices[0].finish_reason
            }

        except Exception as e:
            logger.error(f"Error llamando al modelo {model_name}: {e}")
            return {"success": False, "error": str(e), "model": model_name}

    def call_model_sync(
        self,
        prompt: str,
        model_name: str,
        endpoint_name: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Versión síncrona de call_model"""
        return asyncio.run(self.call_model_async(prompt, model_name, endpoint_name, **kwargs))

    async def call_multiple_models_async(
        self,
        prompt: str,
        model_names: List[str],
        endpoint_name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Llama a múltiples modelos en paralelo"""
        tasks = [
            self.call_model_async(prompt, model_name, endpoint_name)
            for model_name in model_names
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Procesar resultados y excepciones
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    "success": False,
                    "model": model_names[i],
                    "error": str(result)
                })
            else:
                processed_results.append(result)

        return processed_results

    def save_config(self):
        """Guarda la configuración actual"""
        config = {
            "endpoints": {
                name: {
                    "endpoint_url": ep.endpoint_url,
                    "api_key": ep.api_key if not ep.use_managed_identity else None,
                    "use_managed_identity": ep.use_managed_identity
                }
                for name, ep in self.endpoints.items()
            },
            "models": {
                name: {
                    "model_name": model.model_name,
                    "deployment_name": model.deployment_name,
                    "api_version": model.api_version,
                    "temperature": model.temperature,
                    "max_tokens": model.max_tokens,
                    "top_p": model.top_p,
                    "frequency_penalty": model.frequency_penalty,
                    "presence_penalty": model.presence_penalty,
                    "stop_sequences": model.stop_sequences,
                    "system_prompt": model.system_prompt
                }
                for name, model in self.models.items()
            },
            "default_endpoint": self.current_endpoint
        }

        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w') as f:
            json.dump(config, f, indent=2)

        logger.info(f"Configuración guardada en {self.config_path}")

def get_azure_manager() -> AzureOpenAIManager:
    """Obtiene o crea el manager de Azure OpenAI para Streamlit"""
    if 'azure_manager' not in st.session_state:
        st.session_state.azure_manager = AzureOpenAIManager()
    return st.session_state.azure_manager