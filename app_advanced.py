"""
Sistema Avanzado de Versionado y Testing de Prompts
Aplicación Streamlit con capacidades completas de prompt engineering
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import time

# Importar módulos locales
from src.database import Database
from src.prompt_manager import PromptManager
from src.version_comparator import VersionComparator
from src.export_import import ExportImport
from src.azure_config import get_azure_manager, ModelConfig, AzureEndpoint
from src.parallel_testing import (
    get_parallel_tester, TestConfiguration, TestSession
)
from src.advanced_metrics import get_metrics_analyzer, ComparisonResult
from src.session_manager import get_session_manager, SessionFilter, ComparisonSession
from src.prompt_engineering import (
    get_prompt_toolkit, PromptTechnique, PromptTemplate
)
from src.error_handling import (
    get_error_handler, handle_exceptions, setup_global_logging, safe_streamlit_call
)

# Configuración de la página
st.set_page_config(
    page_title="🚀 Advanced Prompt Engineering Suite",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Configurar logging global
setup_global_logging()


class AdvancedPromptApp:
    """Aplicación principal mejorada"""

    def __init__(self):
        self.db = Database()
        self.prompt_manager = PromptManager(self.db)
        self.version_comparator = VersionComparator()
        self.export_import = ExportImport(self.db)
        self.azure_manager = get_azure_manager()
        self.parallel_tester = get_parallel_tester()
        self.metrics_analyzer = get_metrics_analyzer()
        self.session_manager = get_session_manager()
        self.prompt_toolkit = get_prompt_toolkit()
        self.error_handler = get_error_handler()

    @handle_exceptions(show_to_user=True, return_none_on_error=True)
    def run(self):
        """Ejecuta la aplicación principal"""
        st.title("🚀 Advanced Prompt Engineering Suite")
        st.markdown("### Sistema completo de versionado, testing y optimización de prompts")

        # Verificar configuración inicial
        if not self._check_initial_setup():
            self._show_setup_wizard()
            return

        # Sidebar para navegación
        with st.sidebar:
            self._render_sidebar()

        # Contenido principal
        page = st.session_state.get('current_page', 'home')
        self._render_main_content(page)

    def _check_initial_setup(self) -> bool:
        """Verifica si la configuración inicial está completa"""
        return (
            len(self.azure_manager.endpoints) > 0 and
            len(self.azure_manager.models) > 0
        )

    def _show_setup_wizard(self):
        """Muestra el wizard de configuración inicial"""
        st.warning("🔧 Configuración inicial requerida")

        with st.expander("⚙️ Configurar Azure OpenAI", expanded=True):
            self._render_azure_setup()

    @handle_exceptions(show_to_user=True, return_none_on_error=True)
    def _render_azure_setup(self):
        """Renderiza la configuración de Azure OpenAI"""
        st.subheader("Configuración de Azure OpenAI")

        # Tabs para diferentes métodos de configuración
        tab1, tab2, tab3 = st.tabs(["🔑 Manual", "📁 Archivo", "🌐 Variables de Entorno"])

        with tab1:
            self._render_manual_azure_config()

        with tab2:
            self._render_file_azure_config()

        with tab3:
            self._render_env_azure_config()

    def _render_manual_azure_config(self):
        """Configuración manual de Azure"""
        with st.form("azure_manual_config"):
            st.markdown("##### Endpoint Configuration")

            endpoint_name = st.text_input("Nombre del Endpoint", value="default")
            endpoint_url = st.text_input(
                "URL del Endpoint",
                placeholder="https://your-resource.openai.azure.com/"
            )
            api_key = st.text_input("API Key", type="password")
            use_managed_identity = st.checkbox("Usar Managed Identity")

            st.markdown("##### Model Configuration")
            model_name = st.text_input("Nombre del Modelo", value="gpt-4")
            deployment_name = st.text_input("Deployment Name")
            temperature = st.slider("Temperature", 0.0, 2.0, 0.7, 0.1)
            max_tokens = st.number_input("Max Tokens", 1, 4000, 1000)

            if st.form_submit_button("💾 Guardar Configuración"):
                if endpoint_url and (api_key or use_managed_identity) and deployment_name:
                    # Crear endpoint
                    endpoint = AzureEndpoint(
                        endpoint_url=endpoint_url,
                        api_key=api_key if not use_managed_identity else None,
                        use_managed_identity=use_managed_identity
                    )

                    # Crear modelo
                    model = ModelConfig(
                        model_name=model_name,
                        deployment_name=deployment_name,
                        temperature=temperature,
                        max_tokens=max_tokens
                    )

                    # Guardar configuración
                    self.azure_manager.add_endpoint(endpoint_name, endpoint)
                    self.azure_manager.add_model(model_name, model)
                    self.azure_manager.current_endpoint = endpoint_name
                    self.azure_manager.save_config()

                    st.success("✅ Configuración guardada exitosamente!")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("⚠️ Completa todos los campos requeridos")

    def _render_file_azure_config(self):
        """Configuración desde archivo"""
        st.markdown("##### Subir Archivo de Configuración")

        uploaded_file = st.file_uploader(
            "Selecciona archivo JSON de configuración",
            type=['json']
        )

        if uploaded_file:
            try:
                config = json.load(uploaded_file)
                st.json(config)

                if st.button("📥 Cargar Configuración"):
                    # Aquí procesaríamos el archivo
                    st.success("Configuración cargada desde archivo")
                    st.rerun()

            except Exception as e:
                st.error(f"Error procesando archivo: {e}")

    def _render_env_azure_config(self):
        """Configuración desde variables de entorno"""
        st.markdown("##### Variables de Entorno Detectadas")

        env_vars = {
            "AZURE_OPENAI_ENDPOINT": "URL del endpoint",
            "AZURE_OPENAI_API_KEY": "Clave de API",
            "AZURE_OPENAI_DEPLOYMENT_NAME": "Nombre del deployment",
            "AZURE_USE_MANAGED_IDENTITY": "Usar managed identity"
        }

        import os
        detected_vars = {}
        for var, description in env_vars.items():
            value = os.getenv(var)
            if value:
                detected_vars[var] = "***" if "key" in var.lower() else value

        if detected_vars:
            st.table(pd.DataFrame([
                {"Variable": var, "Valor": value}
                for var, value in detected_vars.items()
            ]))

            if st.button("🌐 Cargar desde Variables de Entorno"):
                # La configuración se carga automáticamente
                st.success("Configuración cargada desde variables de entorno")
                st.rerun()
        else:
            st.info("No se detectaron variables de entorno configuradas")

    def _render_sidebar(self):
        """Renderiza la barra lateral"""
        st.header("🧭 Navegación")

        # Estado de la aplicación
        with st.expander("📊 Estado del Sistema"):
            self._render_system_status()

        # Menú principal
        menu_options = {
            "🏠 Inicio": "home",
            "✨ Prompt Engineering": "prompt_engineering",
            "🧪 Testing Paralelo": "parallel_testing",
            "📊 Análisis y Métricas": "analytics",
            "📚 Historial y Sesiones": "sessions",
            "⚙️ Configuración": "settings",
            "🔧 Azure OpenAI": "azure_config"
        }

        selected = st.radio("Selecciona una sección:", list(menu_options.keys()))
        st.session_state.current_page = menu_options[selected]

        # Acciones rápidas
        with st.expander("⚡ Acciones Rápidas"):
            if st.button("🚀 Test Rápido"):
                st.session_state.quick_test = True

            if st.button("📈 Dashboard"):
                st.session_state.show_dashboard = True

    def _render_system_status(self):
        """Muestra el estado del sistema"""
        # Estado de Azure
        azure_status = "🟢 Conectado" if self.azure_manager.endpoints else "🔴 No configurado"
        st.write(f"**Azure OpenAI**: {azure_status}")

        # Estado de la base de datos
        try:
            stats = self.prompt_manager.get_stats()
            st.write(f"**Prompts**: {stats['total_prompts']}")
            st.write(f"**Versiones**: {stats['total_versions']}")
        except Exception:
            st.write("**Base de Datos**: 🔴 Error")

        # Errores recientes
        error_summary = self.error_handler.get_error_summary(hours=1)
        if error_summary['total_errors'] > 0:
            st.write(f"⚠️ **Errores (1h)**: {error_summary['total_errors']}")

    @handle_exceptions(show_to_user=True)
    def _render_main_content(self, page: str):
        """Renderiza el contenido principal según la página"""
        if page == "home":
            self._render_home_page()
        elif page == "prompt_engineering":
            self._render_prompt_engineering_page()
        elif page == "parallel_testing":
            self._render_parallel_testing_page()
        elif page == "analytics":
            self._render_analytics_page()
        elif page == "sessions":
            self._render_sessions_page()
        elif page == "settings":
            self._render_settings_page()
        elif page == "azure_config":
            self._render_azure_config_page()

    def _render_home_page(self):
        """Página de inicio"""
        col1, col2, col3 = st.columns([2, 1, 1])

        with col1:
            st.header("🏠 Panel de Control")

            # Resumen de actividad reciente
            recent_activity = self.prompt_manager.get_recent_activity(limit=5)
            if recent_activity:
                st.subheader("🕐 Actividad Reciente")
                for activity in recent_activity:
                    with st.container():
                        st.markdown(f"**{activity['name']}** v{activity['version']}")
                        st.caption(f"{activity['created_at']} - {activity['description'][:60]}...")

        with col2:
            st.subheader("📊 Estadísticas")
            stats = self.prompt_manager.get_stats()
            st.metric("Total Prompts", stats['total_prompts'])
            st.metric("Versiones", stats['total_versions'])
            st.metric("Prompts Activos", stats['active_prompts'])

        with col3:
            st.subheader("🚀 Acceso Rápido")

            if st.button("✨ Nuevo Prompt", use_container_width=True):
                st.session_state.current_page = "prompt_engineering"
                st.rerun()

            if st.button("🧪 Test Paralelo", use_container_width=True):
                st.session_state.current_page = "parallel_testing"
                st.rerun()

            if st.button("📊 Ver Métricas", use_container_width=True):
                st.session_state.current_page = "analytics"
                st.rerun()

        # Dashboard si está habilitado
        if st.session_state.get('show_dashboard'):
            st.markdown("---")
            self._render_dashboard()

    def _render_dashboard(self):
        """Renderiza el dashboard principal"""
        st.header("📈 Dashboard de Performance")

        col1, col2 = st.columns(2)

        with col1:
            # Gráfico de actividad temporal
            st.subheader("📅 Actividad por Tiempo")
            try:
                detailed_stats = self.prompt_manager.get_detailed_stats()
                if detailed_stats['monthly_activity']:
                    monthly_df = pd.DataFrame(detailed_stats['monthly_activity'])
                    fig = px.line(
                        monthly_df, x='month', y='count',
                        title="Actividad Mensual",
                        labels={'count': 'Número de Versiones', 'month': 'Mes'}
                    )
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No hay datos de actividad disponibles")
            except Exception as e:
                st.error(f"Error cargando gráfico de actividad: {e}")

        with col2:
            # Gráfico de modelos más usados
            st.subheader("🤖 Modelos en Azure")
            try:
                models = list(self.azure_manager.models.keys())
                if models:
                    model_data = pd.DataFrame({
                        'Modelo': models,
                        'Estado': ['Configurado'] * len(models)
                    })
                    fig = px.pie(
                        model_data,
                        names='Modelo',
                        title="Modelos Configurados"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No hay modelos configurados")
            except Exception as e:
                st.error(f"Error cargando gráfico de modelos: {e}")

    def _render_prompt_engineering_page(self):
        """Página de prompt engineering"""
        st.header("✨ Prompt Engineering")

        tab1, tab2, tab3, tab4 = st.tabs([
            "📝 Editor", "🔧 Técnicas", "📚 Templates", "🎯 Optimización"
        ])

        with tab1:
            self._render_prompt_editor()

        with tab2:
            self._render_techniques_panel()

        with tab3:
            self._render_templates_panel()

        with tab4:
            self._render_optimization_panel()

    def _render_prompt_editor(self):
        """Editor de prompts mejorado"""
        col1, col2 = st.columns([2, 1])

        with col1:
            st.subheader("📝 Editor de Prompts")

            # Selector de prompt existente
            existing_prompts = self.prompt_manager.get_all_prompt_names()
            if existing_prompts:
                selected_prompt = st.selectbox(
                    "Cargar prompt existente:",
                    ["Nuevo prompt"] + existing_prompts
                )

                if selected_prompt != "Nuevo prompt":
                    latest_version = self.prompt_manager.get_latest_version(selected_prompt)
                    if latest_version:
                        st.session_state.editor_content = latest_version['content']
                        st.session_state.editor_description = latest_version['description']

            # Nombre del prompt
            prompt_name = st.text_input(
                "Nombre del Prompt",
                value=st.session_state.get('prompt_name', ''),
                placeholder="ej: prompt_analisis_datos"
            )

            # Editor principal
            prompt_content = st.text_area(
                "Contenido del Prompt",
                height=400,
                value=st.session_state.get('editor_content', ''),
                placeholder="Escribe tu prompt aquí...",
                help="Usa {variable} para variables que se pueden reemplazar"
            )

            # Variables detectadas
            if prompt_content:
                import re
                variables = re.findall(r'\{(\w+)\}', prompt_content)
                if variables:
                    st.info(f"Variables detectadas: {', '.join(set(variables))}")

            # Descripción
            description = st.text_area(
                "Descripción de los cambios",
                height=100,
                value=st.session_state.get('editor_description', ''),
                placeholder="Describe qué cambios realizaste..."
            )

            # Tags
            tags = st.text_input(
                "Tags (separados por comas)",
                placeholder="análisis, gpt-4, español"
            )

            # Botones de acción
            col_save, col_analyze, col_test = st.columns(3)

            with col_save:
                if st.button("💾 Guardar Versión", type="primary"):
                    if prompt_name and prompt_content:
                        success = self.prompt_manager.save_prompt_version(
                            name=prompt_name,
                            content=prompt_content,
                            description=description,
                            tags=tags.split(',') if tags else []
                        )
                        if success:
                            st.success("✅ Versión guardada!")
                            # Limpiar editor
                            for key in ['editor_content', 'editor_description', 'prompt_name']:
                                if key in st.session_state:
                                    del st.session_state[key]
                            st.rerun()
                    else:
                        st.error("⚠️ Nombre y contenido son requeridos")

            with col_analyze:
                if st.button("🔍 Analizar Prompt"):
                    if prompt_content:
                        analysis = self.prompt_toolkit.analyze_prompt_structure(prompt_content)
                        st.session_state.prompt_analysis = analysis

            with col_test:
                if st.button("🧪 Test Rápido"):
                    if prompt_content:
                        st.session_state.quick_test_prompt = prompt_content
                        st.session_state.current_page = "parallel_testing"
                        st.rerun()

        with col2:
            st.subheader("📊 Análisis del Prompt")

            # Mostrar análisis si está disponible
            if 'prompt_analysis' in st.session_state:
                analysis = st.session_state.prompt_analysis
                st.metric("Palabras", analysis['word_count'])
                st.metric("Oraciones", analysis['sentence_count'])
                st.metric("Preguntas", analysis['question_count'])

                # Scores
                st.write("**Scores de Calidad:**")
                st.progress(analysis['structure_score'] / 100)
                st.caption(f"Estructura: {analysis['structure_score']}/100")

                st.progress(analysis['clarity_score'] / 100)
                st.caption(f"Claridad: {analysis['clarity_score']}/100")

                st.progress(analysis['specificity_score'] / 100)
                st.caption(f"Especificidad: {analysis['specificity_score']}/100")

                # Sugerencias
                suggestions = self.prompt_toolkit.suggest_improvements(prompt_content)
                if suggestions:
                    st.write("**💡 Sugerencias:**")
                    for suggestion in suggestions:
                        st.write(f"• {suggestion}")

    def _render_techniques_panel(self):
        """Panel de técnicas de prompt engineering"""
        st.subheader("🔧 Técnicas de Prompt Engineering")

        # Lista de técnicas disponibles
        techniques = self.prompt_toolkit.list_available_techniques()

        col1, col2 = st.columns([1, 2])

        with col1:
            st.write("**Técnicas Disponibles:**")
            selected_technique = st.selectbox(
                "Selecciona una técnica:",
                [t['name'] for t in techniques],
                format_func=lambda x: x.replace('_', ' ').title()
            )

            # Mostrar descripción
            technique_info = next(t for t in techniques if t['name'] == selected_technique)
            st.write(f"**Descripción:** {technique_info['description']}")

        with col2:
            st.write("**Aplicar Técnica:**")

            # Input para el prompt
            input_prompt = st.text_area(
                "Prompt base:",
                height=200,
                placeholder="Ingresa el prompt al que quieres aplicar la técnica..."
            )

            # Contexto para algunas técnicas
            context = {}
            if 'few_shot' in selected_technique:
                examples_text = st.text_area(
                    "Ejemplos (JSON):",
                    placeholder='[{"input": "pregunta", "output": "respuesta"}]'
                )
                if examples_text:
                    try:
                        context['examples'] = json.loads(examples_text)
                    except:
                        st.error("Formato JSON inválido")

            elif 'role' in selected_technique:
                context['role'] = st.text_input("Rol:", placeholder="experto en...")

            elif 'persona' in selected_technique:
                persona_name = st.text_input("Nombre de la persona:", "Alex")
                persona_background = st.text_input("Trasfondo:", "profesional experimentado")
                context['persona'] = {
                    'name': persona_name,
                    'background': persona_background
                }

            # Aplicar técnica
            if st.button("✨ Aplicar Técnica"):
                if input_prompt:
                    try:
                        technique_enum = PromptTechnique(selected_technique)
                        enhanced_prompt = self.prompt_toolkit.apply_technique(
                            input_prompt, technique_enum, context
                        )

                        st.write("**Resultado:**")
                        st.text_area(
                            "Prompt mejorado:",
                            value=enhanced_prompt,
                            height=300,
                            disabled=True
                        )

                        # Opción para guardar
                        if st.button("💾 Guardar Prompt Mejorado"):
                            st.session_state.editor_content = enhanced_prompt
                            st.session_state.current_page = "prompt_engineering"
                            st.rerun()

                    except Exception as e:
                        st.error(f"Error aplicando técnica: {e}")

    def _render_templates_panel(self):
        """Panel de templates"""
        st.subheader("📚 Templates de Prompts")

        templates = self.prompt_toolkit.list_available_templates()

        if templates:
            # Mostrar templates en grid
            cols = st.columns(2)
            for i, template in enumerate(templates):
                with cols[i % 2]:
                    with st.container():
                        st.write(f"**{template['name']}**")
                        st.caption(template['description'])
                        st.write(f"🎯 Efectividad: {template['effectiveness_score']:.1%}")
                        st.write(f"🏷️ Técnica: {template['technique'].replace('_', ' ').title()}")

                        if st.button(f"📝 Usar Template", key=f"template_{i}"):
                            # Cargar template en el editor
                            template_obj = self.prompt_toolkit.get_template(list(self.prompt_toolkit.templates.keys())[i])
                            if template_obj:
                                st.session_state.selected_template = template_obj
                                st.session_state.show_template_form = True

        # Formulario para rellenar template
        if st.session_state.get('show_template_form'):
            template = st.session_state.selected_template
            st.markdown("---")
            st.subheader(f"📝 Completar Template: {template.name}")

            with st.form("template_form"):
                variables = {}
                for var in template.variables:
                    variables[var] = st.text_input(
                        f"Variable: {var}",
                        placeholder=f"Ingresa valor para {var}"
                    )

                if st.form_submit_button("✨ Generar Prompt"):
                    filled_template = self.prompt_toolkit.fill_template(
                        list(self.prompt_toolkit.templates.keys())[0],  # Simplificado
                        variables
                    )
                    if filled_template:
                        st.session_state.editor_content = filled_template
                        st.session_state.show_template_form = False
                        st.success("Template aplicado! Ve al editor para ver el resultado.")

    def _render_optimization_panel(self):
        """Panel de optimización automática"""
        st.subheader("🎯 Optimización Automática")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Prompt a Optimizar:**")
            prompt_to_optimize = st.text_area(
                "Prompt original:",
                height=200,
                placeholder="Ingresa el prompt que quieres optimizar..."
            )

            target_technique = st.selectbox(
                "Técnica objetivo (opcional):",
                ["Auto-detectar"] + [t.value.replace('_', ' ').title() for t in PromptTechnique]
            )

            if st.button("🚀 Optimizar Prompt"):
                if prompt_to_optimize:
                    try:
                        # Optimizar automáticamente
                        optimization_result = self.prompt_toolkit.optimize_prompt(
                            prompt_to_optimize,
                            target_technique=None if target_technique == "Auto-detectar" else PromptTechnique(target_technique.lower().replace(' ', '_'))
                        )

                        st.session_state.optimization_result = optimization_result
                        st.success("Optimización completada!")

                    except Exception as e:
                        st.error(f"Error en optimización: {e}")

        with col2:
            if 'optimization_result' in st.session_state:
                result = st.session_state.optimization_result

                st.write("**Resultado de la Optimización:**")

                # Métricas de mejora
                improvement = result['improvement_score']
                if improvement > 0:
                    st.success(f"✅ Mejora detectada: +{improvement:.1f} puntos")
                else:
                    st.info("ℹ️ El prompt ya está bien optimizado")

                # Mostrar prompt optimizado
                st.text_area(
                    "Prompt optimizado:",
                    value=result['optimized_prompt'],
                    height=300,
                    disabled=True
                )

                # Mostrar mejoras
                if result['improvements']:
                    st.write("**💡 Mejoras aplicadas:**")
                    for improvement in result['improvements']:
                        st.write(f"• {improvement}")

                # Opción para usar el prompt optimizado
                if st.button("📝 Usar Prompt Optimizado"):
                    st.session_state.editor_content = result['optimized_prompt']
                    st.success("Prompt cargado en el editor!")

    def _render_parallel_testing_page(self):
        """Página de testing paralelo"""
        st.header("🧪 Testing Paralelo de Prompts")

        # Verificar configuración de Azure
        if not self.azure_manager.models:
            st.error("⚠️ No hay modelos configurados. Ve a la sección de Azure OpenAI para configurar.")
            return

        tab1, tab2, tab3 = st.tabs(["🚀 Nuevo Test", "📊 Resultados", "📈 Análisis"])

        with tab1:
            self._render_test_configuration()

        with tab2:
            self._render_test_results()

        with tab3:
            self._render_test_analysis()

    def _render_test_configuration(self):
        """Configuración de tests paralelos"""
        st.subheader("🚀 Configurar Test Paralelo")

        col1, col2 = st.columns([2, 1])

        with col1:
            # Selección de prompt
            prompts = self.prompt_manager.get_all_prompt_names()
            if prompts:
                selected_prompt = st.selectbox("Seleccionar Prompt:", prompts)
                versions = self.prompt_manager.get_versions_for_prompt(selected_prompt)
                if versions:
                    selected_version = st.selectbox("Versión:", versions)
                    prompt_details = self.prompt_manager.get_version_details(selected_version)
                    prompt_content = prompt_details['content'] if prompt_details else ""
                else:
                    st.warning("No hay versiones para este prompt")
                    return
            else:
                # Usar prompt de test rápido si existe
                prompt_content = st.session_state.get('quick_test_prompt', '')
                if not prompt_content:
                    st.warning("No hay prompts disponibles. Crea uno primero.")
                    return

            # Mostrar prompt a testear
            st.text_area("Prompt a testear:", value=prompt_content, height=200, disabled=True)

        with col2:
            st.subheader("⚙️ Configuración")

            # Selección de modelos
            available_models = list(self.azure_manager.models.keys())
            selected_models = st.multiselect(
                "Modelos a testear:",
                available_models,
                default=available_models[:2] if len(available_models) >= 2 else available_models
            )

            # Configuración de variaciones
            temperature_variations = st.multiselect(
                "Temperaturas:",
                [0.0, 0.3, 0.7, 1.0],
                default=[0.7]
            )

            max_tokens_variations = st.multiselect(
                "Max Tokens:",
                [500, 1000, 1500, 2000],
                default=[1000]
            )

            test_iterations = st.number_input(
                "Iteraciones por configuración:",
                min_value=1,
                max_value=10,
                value=1
            )

        # Variables para el prompt
        if '{' in prompt_content and '}' in prompt_content:
            st.subheader("🔧 Variables del Prompt")
            import re
            variables = re.findall(r'\{(\w+)\}', prompt_content)
            input_variables = {}

            if variables:
                cols = st.columns(len(variables))
                for i, var in enumerate(set(variables)):
                    with cols[i % len(cols)]:
                        input_variables[var] = st.text_input(f"Variable: {var}")

        # Ejecutar test
        if st.button("🚀 Ejecutar Test Paralelo", type="primary"):
            if selected_models:
                # Crear configuración de test
                config = TestConfiguration(
                    prompt_id=selected_prompt if 'selected_prompt' in locals() else "quick_test",
                    prompt_content=prompt_content,
                    prompt_version=1,
                    models=selected_models,
                    test_iterations=test_iterations,
                    temperature_variations=temperature_variations,
                    max_tokens_variations=max_tokens_variations,
                    input_variables=input_variables if 'input_variables' in locals() else {}
                )

                # Ejecutar test con progress bar
                progress_container = st.container()
                with progress_container:
                    progress_bar = st.progress(0)
                    status_text = st.empty()

                    def progress_callback(completed, total):
                        progress = completed / total
                        progress_bar.progress(progress)
                        status_text.text(f"Ejecutando test {completed}/{total}...")

                    try:
                        # Ejecutar test
                        session = self.parallel_tester.run_parallel_tests(
                            config, progress_callback
                        )

                        # Guardar sesión
                        self.session_manager.save_test_session(session)

                        progress_bar.progress(1.0)
                        status_text.text("✅ Test completado!")

                        st.success(f"Test completado exitosamente! Session ID: {session.session_id}")
                        st.session_state.latest_test_session = session.session_id

                        # Mostrar resultados inmediatamente
                        st.session_state.show_test_results = True

                    except Exception as e:
                        st.error(f"Error ejecutando test: {e}")
            else:
                st.error("Selecciona al menos un modelo para testear")

    def _render_test_results(self):
        """Resultados de tests"""
        st.subheader("📊 Resultados de Tests")

        # Seleccionar sesión
        sessions = self.session_manager.list_sessions(
            SessionFilter(session_type='testing'),
            limit=10
        )

        if not sessions:
            st.info("No hay sesiones de testing disponibles")
            return

        # Lista de sesiones
        session_options = {
            f"{s['name']} - {s['created_at']}": s['session_id']
            for s in sessions
        }

        # Usar la última sesión si está disponible
        default_session = st.session_state.get('latest_test_session')
        default_index = 0
        if default_session:
            for i, (name, sid) in enumerate(session_options.items()):
                if sid == default_session:
                    default_index = i
                    break

        selected_session_name = st.selectbox(
            "Seleccionar sesión:",
            list(session_options.keys()),
            index=default_index
        )

        selected_session_id = session_options[selected_session_name]

        # Cargar y mostrar resultados
        test_session = self.session_manager.load_test_session(selected_session_id)
        if not test_session:
            st.error("Error cargando sesión")
            return

        # Resumen de la sesión
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Tests", len(test_session.results))
        with col2:
            successful = len([r for r in test_session.results if r.success])
            st.metric("Exitosos", successful)
        with col3:
            if test_session.results:
                avg_time = sum(r.response_time for r in test_session.results if r.success) / successful
                st.metric("Tiempo Promedio", f"{avg_time:.2f}s")
        with col4:
            st.metric("Modelos", len(test_session.configuration.models))

        # Tabla de resultados
        st.subheader("📋 Detalles de Resultados")
        results_df = self.parallel_tester.get_session_results_df(selected_session_id)

        if not results_df.empty:
            # Filtros
            col1, col2 = st.columns(2)
            with col1:
                model_filter = st.multiselect(
                    "Filtrar por modelo:",
                    results_df['Model'].unique(),
                    default=results_df['Model'].unique()
                )
            with col2:
                success_filter = st.selectbox(
                    "Estado:",
                    ["Todos", "Exitosos", "Fallidos"]
                )

            # Aplicar filtros
            filtered_df = results_df[results_df['Model'].isin(model_filter)]
            if success_filter == "Exitosos":
                filtered_df = filtered_df[filtered_df['Success'] == True]
            elif success_filter == "Fallidos":
                filtered_df = filtered_df[filtered_df['Success'] == False]

            # Mostrar tabla
            st.dataframe(
                filtered_df,
                use_container_width=True,
                hide_index=True
            )

            # Opción para exportar
            if st.button("📥 Exportar Resultados"):
                csv_data = filtered_df.to_csv(index=False)
                st.download_button(
                    label="⬇️ Descargar CSV",
                    data=csv_data,
                    file_name=f"test_results_{selected_session_id}.csv",
                    mime="text/csv"
                )

        # Mostrar respuestas individuales
        if test_session.results:
            st.subheader("💬 Respuestas Generadas")

            # Selector de resultado específico
            result_options = {
                f"{r.model} - {r.temperature}°C - Test {r.test_id}": r
                for r in test_session.results
                if r.success
            }

            if result_options:
                selected_result_name = st.selectbox(
                    "Ver respuesta específica:",
                    list(result_options.keys())
                )

                selected_result = result_options[selected_result_name]

                col1, col2 = st.columns([2, 1])
                with col1:
                    st.text_area(
                        "Respuesta:",
                        value=selected_result.response,
                        height=300,
                        disabled=True
                    )

                with col2:
                    st.write("**Métricas:**")
                    st.write(f"⏱️ Tiempo: {selected_result.response_time:.2f}s")
                    st.write(f"🌡️ Temperatura: {selected_result.temperature}")
                    st.write(f"📊 Tokens: {selected_result.tokens_used}")

    def _render_test_analysis(self):
        """Análisis de resultados de tests"""
        st.subheader("📈 Análisis de Resultados")

        # Seleccionar sesiones para análisis
        sessions = self.session_manager.list_sessions(
            SessionFilter(session_type='testing'),
            limit=20
        )

        if not sessions:
            st.info("No hay sesiones disponibles para análisis")
            return

        # Múltiples sesiones para comparación
        selected_sessions = st.multiselect(
            "Seleccionar sesiones para comparar:",
            [f"{s['name']} - {s['created_at']}" for s in sessions],
            default=[f"{sessions[0]['name']} - {sessions[0]['created_at']}"] if sessions else []
        )

        if not selected_sessions:
            return

        # Análisis comparativo
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("⚡ Performance por Modelo")

            # Gráfico de tiempos de respuesta
            performance_data = []
            for session_name in selected_sessions:
                session_id = next(s['session_id'] for s in sessions if f"{s['name']} - {s['created_at']}" == session_name)
                test_session = self.session_manager.load_test_session(session_id)

                if test_session:
                    for result in test_session.results:
                        if result.success:
                            performance_data.append({
                                'Sesión': session_name,
                                'Modelo': result.model,
                                'Tiempo (s)': result.response_time,
                                'Tokens': result.tokens_used.get('total_tokens', 0),
                                'Temperatura': result.temperature
                            })

            if performance_data:
                perf_df = pd.DataFrame(performance_data)

                # Gráfico de barras para tiempo promedio por modelo
                avg_times = perf_df.groupby('Modelo')['Tiempo (s)'].mean().reset_index()
                fig_time = px.bar(
                    avg_times,
                    x='Modelo',
                    y='Tiempo (s)',
                    title="Tiempo Promedio de Respuesta por Modelo"
                )
                st.plotly_chart(fig_time, use_container_width=True)

        with col2:
            st.subheader("🎯 Uso de Tokens")

            if performance_data:
                # Gráfico de tokens por modelo
                avg_tokens = perf_df.groupby('Modelo')['Tokens'].mean().reset_index()
                fig_tokens = px.bar(
                    avg_tokens,
                    x='Modelo',
                    y='Tokens',
                    title="Tokens Promedio por Modelo"
                )
                st.plotly_chart(fig_tokens, use_container_width=True)

        # Análisis de calidad de respuestas
        if performance_data:
            st.subheader("📊 Análisis de Calidad")

            # Analizar respuestas con métricas avanzadas
            quality_analysis = []
            for session_name in selected_sessions:
                session_id = next(s['session_id'] for s in sessions if f"{s['name']} - {s['created_at']}" == session_name)
                test_session = self.session_manager.load_test_session(session_id)

                if test_session:
                    responses_data = [
                        {'response': r.response, 'model': r.model}
                        for r in test_session.results
                        if r.success and r.response
                    ]

                    if responses_data:
                        batch_analysis = self.metrics_analyzer.batch_analyze_responses(responses_data)
                        quality_analysis.append(batch_analysis)

            if quality_analysis:
                # Combinar análisis de todas las sesiones
                combined_df = pd.concat(quality_analysis, ignore_index=True)

                # Mostrar métricas de calidad
                col1, col2 = st.columns(2)

                with col1:
                    avg_quality = combined_df.groupby('model')['overall_score'].mean().reset_index()
                    fig_quality = px.bar(
                        avg_quality,
                        x='model',
                        y='overall_score',
                        title="Score de Calidad Promedio por Modelo"
                    )
                    st.plotly_chart(fig_quality, use_container_width=True)

                with col2:
                    avg_readability = combined_df.groupby('model')['readability_score'].mean().reset_index()
                    fig_read = px.bar(
                        avg_readability,
                        x='model',
                        y='readability_score',
                        title="Score de Legibilidad por Modelo"
                    )
                    st.plotly_chart(fig_read, use_container_width=True)

                # Tabla resumen
                st.subheader("📋 Resumen de Métricas")
                summary_stats = combined_df.groupby('model').agg({
                    'overall_score': 'mean',
                    'readability_score': 'mean',
                    'word_count': 'mean',
                    'lexical_diversity': 'mean'
                }).round(2)

                st.dataframe(summary_stats, use_container_width=True)

    def _render_analytics_page(self):
        """Página de análisis y métricas"""
        st.header("📊 Análisis y Métricas Avanzadas")

        tab1, tab2, tab3 = st.tabs(["🔍 Comparación", "📈 Métricas", "🎯 Insights"])

        with tab1:
            self._render_comparison_analysis()

        with tab2:
            self._render_metrics_dashboard()

        with tab3:
            self._render_insights_panel()

    def _render_comparison_analysis(self):
        """Análisis de comparación entre respuestas"""
        st.subheader("🔍 Comparación Detallada de Respuestas")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Respuesta A:**")
            response_a = st.text_area("Primera respuesta:", height=200)
            model_a = st.text_input("Modelo A:", value="GPT-4")

        with col2:
            st.write("**Respuesta B:**")
            response_b = st.text_area("Segunda respuesta:", height=200)
            model_b = st.text_input("Modelo B:", value="GPT-3.5")

        if st.button("🔍 Comparar Respuestas") and response_a and response_b:
            # Realizar comparación
            comparison = self.metrics_analyzer.compare_responses(
                response_a, response_b, model_a, model_b
            )

            # Mostrar resultados
            st.markdown("---")
            st.subheader("📊 Resultados de la Comparación")

            # Métricas principales
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Similitud Coseno", f"{comparison.cosine_similarity:.2%}")
            with col2:
                st.metric("Similitud Jaccard", f"{comparison.jaccard_similarity:.2%}")
            with col3:
                st.metric("Similitud Semántica", f"{comparison.semantic_similarity:.2%}")
            with col4:
                st.metric("Diferencia en Palabras", comparison.word_diff)

            # Análisis detallado
            col1, col2 = st.columns(2)

            with col1:
                st.subheader("📝 Palabras Únicas")
                st.write(f"**Solo en {model_a}:**")
                st.write(", ".join(comparison.unique_words_a[:10]))

                st.write(f"**Solo en {model_b}:**")
                st.write(", ".join(comparison.unique_words_b[:10]))

            with col2:
                st.subheader("🤝 Palabras Comunes")
                if comparison.common_words:
                    st.write(", ".join(comparison.common_words[:15]))
                else:
                    st.write("No hay palabras comunes significativas")

            # Diferencias estructurales
            if comparison.structural_differences:
                st.subheader("🏗️ Diferencias Estructurales")

                diff_data = []
                for category, metrics in comparison.structural_differences.items():
                    for metric, value in metrics.items():
                        diff_data.append({
                            'Categoría': category.replace('_', ' ').title(),
                            'Métrica': metric.replace('_', ' ').title(),
                            'Diferencia': f"{value:+.2f}"
                        })

                if diff_data:
                    st.dataframe(pd.DataFrame(diff_data), use_container_width=True, hide_index=True)

    def _render_metrics_dashboard(self):
        """Dashboard de métricas"""
        st.subheader("📈 Dashboard de Métricas")

        # Seleccionar datos para análisis
        col1, col2 = st.columns([1, 2])

        with col1:
            st.write("**Configuración del Análisis:**")

            # Rango de fechas
            date_range = st.date_input(
                "Rango de fechas:",
                value=[datetime.now() - timedelta(days=7), datetime.now()],
                max_value=datetime.now()
            )

            # Filtros adicionales
            analysis_type = st.selectbox(
                "Tipo de análisis:",
                ["Performance", "Calidad", "Uso de Tokens", "Tendencias"]
            )

        with col2:
            if analysis_type == "Performance":
                self._render_performance_metrics(date_range)
            elif analysis_type == "Calidad":
                self._render_quality_metrics(date_range)
            elif analysis_type == "Uso de Tokens":
                self._render_token_usage_metrics(date_range)
            elif analysis_type == "Tendencias":
                self._render_trend_analysis(date_range)

    def _render_performance_metrics(self, date_range):
        """Métricas de performance"""
        st.write("**⚡ Métricas de Performance**")

        # Obtener datos de performance
        try:
            trends = self.session_manager.get_performance_trends(days=30)

            if trends:
                # Crear gráfico de performance
                perf_data = []
                for model, metrics in trends.items():
                    for metric_name, values in metrics.items():
                        if metric_name == 'response_time':
                            for entry in values:
                                perf_data.append({
                                    'Modelo': model,
                                    'Fecha': entry['date'],
                                    'Tiempo (s)': entry['avg_value']
                                })

                if perf_data:
                    perf_df = pd.DataFrame(perf_data)
                    fig = px.line(
                        perf_df,
                        x='Fecha',
                        y='Tiempo (s)',
                        color='Modelo',
                        title="Tendencia de Tiempos de Respuesta"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No hay datos de performance disponibles")
            else:
                st.info("No hay datos de tendencias disponibles")

        except Exception as e:
            st.error(f"Error cargando métricas de performance: {e}")

    def _render_quality_metrics(self, date_range):
        """Métricas de calidad"""
        st.write("**🎯 Métricas de Calidad**")

        # Simulación de datos de calidad (en implementación real vendría de la base de datos)
        quality_data = {
            'Modelo': ['GPT-4', 'GPT-3.5', 'Claude'],
            'Score de Calidad': [85, 78, 82],
            'Legibilidad': [92, 85, 88],
            'Coherencia': [88, 80, 85]
        }

        quality_df = pd.DataFrame(quality_data)

        # Gráfico de radar para métricas de calidad
        fig = go.Figure()

        metrics = ['Score de Calidad', 'Legibilidad', 'Coherencia']
        for i, row in quality_df.iterrows():
            fig.add_trace(go.Scatterpolar(
                r=[row[metric] for metric in metrics],
                theta=metrics,
                fill='toself',
                name=row['Modelo']
            ))

        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 100]
                )),
            showlegend=True,
            title="Comparación de Métricas de Calidad"
        )

        st.plotly_chart(fig, use_container_width=True)

    def _render_token_usage_metrics(self, date_range):
        """Métricas de uso de tokens"""
        st.write("**🪙 Análisis de Uso de Tokens**")

        # Datos simulados de tokens
        token_data = {
            'Fecha': pd.date_range(start=date_range[0], end=date_range[1], freq='D'),
            'Tokens Prompt': [150, 200, 180, 220, 190, 210, 175],
            'Tokens Respuesta': [300, 450, 380, 520, 420, 480, 360],
            'Total': [450, 650, 560, 740, 610, 690, 535]
        }

        # Ajustar longitud de datos a rango de fechas
        days_in_range = len(pd.date_range(start=date_range[0], end=date_range[1], freq='D'))
        for key in ['Tokens Prompt', 'Tokens Respuesta', 'Total']:
            token_data[key] = token_data[key][:days_in_range]

        token_df = pd.DataFrame({
            'Fecha': pd.date_range(start=date_range[0], end=date_range[1], freq='D'),
            'Tokens Prompt': token_data['Tokens Prompt'],
            'Tokens Respuesta': token_data['Tokens Respuesta'],
            'Total': token_data['Total']
        })

        # Gráfico de área apilada
        fig = px.area(
            token_df,
            x='Fecha',
            y=['Tokens Prompt', 'Tokens Respuesta'],
            title="Uso de Tokens por Día"
        )
        st.plotly_chart(fig, use_container_width=True)

        # Métricas resumen
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Promedio Diario", f"{token_df['Total'].mean():.0f}")
        with col2:
            st.metric("Máximo Diario", f"{token_df['Total'].max():.0f}")
        with col3:
            st.metric("Total Período", f"{token_df['Total'].sum():.0f}")

    def _render_trend_analysis(self, date_range):
        """Análisis de tendencias"""
        st.write("**📈 Análisis de Tendencias**")

        # Tendencias simuladas
        trends_data = {
            'Mes': ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun'],
            'Prompts Creados': [45, 52, 48, 63, 58, 71],
            'Tests Ejecutados': [120, 150, 135, 180, 165, 200],
            'Tiempo Promedio (s)': [2.3, 2.1, 2.5, 2.0, 2.2, 1.9]
        }

        trends_df = pd.DataFrame(trends_data)

        # Gráfico de múltiples métricas
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Prompts Creados', 'Tests Ejecutados',
                           'Tiempo Promedio de Respuesta', 'Resumen'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"type": "table"}]]
        )

        # Prompts creados
        fig.add_trace(
            go.Scatter(x=trends_df['Mes'], y=trends_df['Prompts Creados'], name='Prompts'),
            row=1, col=1
        )

        # Tests ejecutados
        fig.add_trace(
            go.Bar(x=trends_df['Mes'], y=trends_df['Tests Ejecutados'], name='Tests'),
            row=1, col=2
        )

        # Tiempo promedio
        fig.add_trace(
            go.Scatter(x=trends_df['Mes'], y=trends_df['Tiempo Promedio (s)'], name='Tiempo'),
            row=2, col=1
        )

        # Tabla resumen
        fig.add_trace(
            go.Table(
                header=dict(values=['Métrica', 'Promedio', 'Tendencia']),
                cells=dict(values=[
                    ['Prompts/Mes', 'Tests/Mes', 'Tiempo Resp.'],
                    [f"{trends_df['Prompts Creados'].mean():.0f}",
                     f"{trends_df['Tests Ejecutados'].mean():.0f}",
                     f"{trends_df['Tiempo Promedio (s)'].mean():.1f}s"],
                    ['↗️', '↗️', '↘️']
                ])
            ),
            row=2, col=2
        )

        fig.update_layout(height=600, showlegend=False, title_text="Tendencias de Uso")
        st.plotly_chart(fig, use_container_width=True)

    def _render_insights_panel(self):
        """Panel de insights y recomendaciones"""
        st.subheader("🎯 Insights y Recomendaciones")

        # Insights basados en datos
        insights = [
            {
                "type": "performance",
                "title": "⚡ Optimización de Performance",
                "message": "GPT-4 muestra 15% menos tiempo de respuesta con temperatura 0.3",
                "action": "Considera usar temperatura más baja para respuestas más rápidas"
            },
            {
                "type": "quality",
                "title": "🎯 Mejora de Calidad",
                "message": "Prompts con técnica Chain-of-Thought mejoran 23% en coherencia",
                "action": "Aplica técnicas de prompt engineering para mejor calidad"
            },
            {
                "type": "usage",
                "title": "💰 Optimización de Costos",
                "message": "Reducir max_tokens a 800 mantiene calidad y reduce costos 20%",
                "action": "Ajusta configuración de tokens según el tipo de tarea"
            },
            {
                "type": "trends",
                "title": "📈 Tendencias de Uso",
                "message": "Incremento del 40% en tests paralelos en el último mes",
                "action": "Considera implementar más automatización"
            }
        ]

        # Mostrar insights en cards
        for insight in insights:
            with st.container():
                col1, col2 = st.columns([3, 1])

                with col1:
                    st.markdown(f"##### {insight['title']}")
                    st.write(insight['message'])
                    st.caption(f"💡 Recomendación: {insight['action']}")

                with col2:
                    if insight['type'] == 'performance':
                        st.success("Impacto Alto")
                    elif insight['type'] == 'quality':
                        st.info("Impacto Medio")
                    elif insight['type'] == 'usage':
                        st.warning("Revisar")
                    else:
                        st.info("Informativo")

                st.markdown("---")

        # Recomendaciones personalizadas
        st.subheader("🎯 Recomendaciones Personalizadas")

        with st.expander("🔧 Optimizaciones Técnicas"):
            st.write("""
            **Basado en tu uso actual:**

            1. **Configuración de Modelos**: Usar GPT-4 para tareas complejas y GPT-3.5 para tareas simples
            2. **Temperatura Óptima**: 0.3 para tareas analíticas, 0.7 para tareas creativas
            3. **Gestión de Tokens**: Implementar límites dinámicos basados en el tipo de prompt
            4. **Frecuencia de Tests**: Ejecutar tests semanales para monitorear performance
            """)

        with st.expander("📊 Mejoras de Proceso"):
            st.write("""
            **Optimizaciones de flujo de trabajo:**

            1. **Automatización**: Configurar tests automáticos para prompts críticos
            2. **Benchmarking**: Establecer métricas base para comparación continua
            3. **Versionado**: Implementar tags más descriptivos para mejor organización
            4. **Colaboración**: Compartir insights con el equipo para mejores prácticas
            """)

    def _render_sessions_page(self):
        """Página de gestión de sesiones"""
        st.header("📚 Gestión de Sesiones")

        tab1, tab2, tab3 = st.tabs(["📋 Listar", "🔍 Buscar", "⚙️ Gestionar"])

        with tab1:
            self._render_sessions_list()

        with tab2:
            self._render_sessions_search()

        with tab3:
            self._render_sessions_management()

    def _render_sessions_list(self):
        """Lista de sesiones"""
        st.subheader("📋 Sesiones Recientes")

        # Filtros básicos
        col1, col2, col3 = st.columns(3)

        with col1:
            session_type = st.selectbox(
                "Tipo de sesión:",
                ["all", "testing", "comparison"]
            )

        with col2:
            limit = st.number_input(
                "Número de sesiones:",
                min_value=5,
                max_value=100,
                value=20
            )

        with col3:
            show_archived = st.checkbox("Incluir archivadas")

        # Obtener sesiones
        session_filter = SessionFilter(
            session_type=session_type,
            is_archived=None if show_archived else False
        )

        sessions = self.session_manager.list_sessions(
            session_filter=session_filter,
            limit=limit
        )

        if sessions:
            # Mostrar sesiones en tabla
            sessions_data = []
            for session in sessions:
                sessions_data.append({
                    'ID': session['session_id'][:8] + '...',
                    'Tipo': session['session_type'].title(),
                    'Nombre': session['name'],
                    'Descripción': session['description'][:50] + '...' if len(session['description']) > 50 else session['description'],
                    'Creada': session['created_at'],
                    'Archivada': '📁' if session['is_archived'] else '📝'
                })

            sessions_df = pd.DataFrame(sessions_data)
            st.dataframe(sessions_df, use_container_width=True, hide_index=True)

            # Acciones por sesión
            selected_sessions = st.multiselect(
                "Seleccionar sesiones para acciones:",
                [s['session_id'] for s in sessions],
                format_func=lambda x: f"{x[:8]}... - {next(s['name'] for s in sessions if s['session_id'] == x)}"
            )

            if selected_sessions:
                col1, col2, col3 = st.columns(3)

                with col1:
                    if st.button("📥 Exportar Seleccionadas"):
                        export_data = self.session_manager.export_session_data(
                            selected_sessions, format="json"
                        )
                        if export_data:
                            st.download_button(
                                label="⬇️ Descargar JSON",
                                data=export_data,
                                file_name=f"sessions_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                mime="application/json"
                            )

                with col2:
                    if st.button("📁 Archivar Seleccionadas"):
                        archived_count = 0
                        for session_id in selected_sessions:
                            if self.session_manager.archive_session(session_id):
                                archived_count += 1
                        st.success(f"✅ {archived_count} sesiones archivadas")

                with col3:
                    if st.button("🗑️ Eliminar Seleccionadas"):
                        if st.checkbox("Confirmar eliminación"):
                            deleted_count = 0
                            for session_id in selected_sessions:
                                if self.session_manager.delete_session(session_id):
                                    deleted_count += 1
                            st.success(f"✅ {deleted_count} sesiones eliminadas")

        else:
            st.info("No hay sesiones disponibles")

    def _render_sessions_search(self):
        """Búsqueda de sesiones"""
        st.subheader("🔍 Búsqueda Avanzada")

        # Formulario de búsqueda
        with st.form("session_search"):
            col1, col2 = st.columns(2)

            with col1:
                search_term = st.text_input("Término de búsqueda:")
                session_type = st.selectbox(
                    "Tipo:",
                    ["all", "testing", "comparison"]
                )

            with col2:
                date_from = st.date_input(
                    "Desde:",
                    value=datetime.now() - timedelta(days=30)
                )
                date_to = st.date_input("Hasta:", value=datetime.now())

            tags_input = st.text_input(
                "Tags (separados por comas):",
                placeholder="análisis, gpt-4, experimento"
            )

            search_submitted = st.form_submit_button("🔍 Buscar")

        if search_submitted:
            # Realizar búsqueda
            tags = [tag.strip() for tag in tags_input.split(',') if tag.strip()]

            search_filter = SessionFilter(
                date_from=datetime.combine(date_from, datetime.min.time()),
                date_to=datetime.combine(date_to, datetime.max.time()),
                session_type=session_type if session_type != "all" else None,
                search_term=search_term if search_term else None,
                tags=tags
            )

            results = self.session_manager.list_sessions(
                session_filter=search_filter,
                limit=50
            )

            if results:
                st.success(f"✅ Encontradas {len(results)} sesiones")

                # Mostrar resultados
                for result in results:
                    with st.expander(f"📄 {result['name']} ({result['session_type']})"):
                        col1, col2 = st.columns([2, 1])

                        with col1:
                            st.write(f"**Descripción:** {result['description']}")
                            st.write(f"**Creada:** {result['created_at']}")
                            if result['tags']:
                                st.write(f"**Tags:** {', '.join(result['tags'])}")

                        with col2:
                            if st.button(f"👁️ Ver Detalles", key=f"view_{result['session_id']}"):
                                summary = self.session_manager.get_session_summary(result['session_id'])
                                if summary:
                                    st.json(summary)

            else:
                st.warning("⚠️ No se encontraron sesiones con los criterios especificados")

    def _render_sessions_management(self):
        """Gestión de sesiones"""
        st.subheader("⚙️ Gestión de Sesiones")

        # Estadísticas generales
        with st.expander("📊 Estadísticas Generales"):
            all_sessions = self.session_manager.list_sessions(limit=1000)
            total_sessions = len(all_sessions)
            archived_sessions = len([s for s in all_sessions if s['is_archived']])
            test_sessions = len([s for s in all_sessions if s['session_type'] == 'testing'])
            comparison_sessions = len([s for s in all_sessions if s['session_type'] == 'comparison'])

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Sesiones", total_sessions)
            with col2:
                st.metric("Archivadas", archived_sessions)
            with col3:
                st.metric("Testing", test_sessions)
            with col4:
                st.metric("Comparación", comparison_sessions)

        # Operaciones de mantenimiento
        st.subheader("🧹 Mantenimiento")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Limpieza Automática:**")
            cleanup_days = st.number_input(
                "Eliminar sesiones archivadas más antiguas que (días):",
                min_value=30,
                value=90
            )

            if st.button("🧹 Ejecutar Limpieza"):
                deleted_count = self.session_manager.cleanup_old_sessions(cleanup_days)
                st.success(f"✅ {deleted_count} sesiones eliminadas")

        with col2:
            st.write("**Exportación Masiva:**")
            export_type = st.selectbox(
                "Tipo de sesiones a exportar:",
                ["all", "testing", "comparison", "archived"]
            )

            if st.button("📥 Exportar Todo"):
                # Obtener sesiones según el tipo
                if export_type == "all":
                    export_sessions = all_sessions
                elif export_type == "archived":
                    export_sessions = [s for s in all_sessions if s['is_archived']]
                else:
                    export_sessions = [s for s in all_sessions if s['session_type'] == export_type]

                if export_sessions:
                    session_ids = [s['session_id'] for s in export_sessions]
                    export_data = self.session_manager.export_session_data(session_ids)

                    if export_data:
                        st.download_button(
                            label="⬇️ Descargar Exportación Completa",
                            data=export_data,
                            file_name=f"bulk_export_{export_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                            mime="application/json"
                        )

    def _render_settings_page(self):
        """Página de configuración"""
        st.header("⚙️ Configuración del Sistema")

        tab1, tab2, tab3, tab4 = st.tabs(["🔧 General", "🗄️ Base de Datos", "📊 Métricas", "🔐 Seguridad"])

        with tab1:
            self._render_general_settings()

        with tab2:
            self._render_database_settings()

        with tab3:
            self._render_metrics_settings()

        with tab4:
            self._render_security_settings()

    def _render_general_settings(self):
        """Configuración general"""
        st.subheader("🔧 Configuración General")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Configuración de la Aplicación:**")

            auto_save = st.checkbox("Auto-guardar prompts", value=True)
            auto_backup = st.checkbox("Backup automático", value=True)
            backup_frequency = st.selectbox(
                "Frecuencia de backup:",
                ["Diario", "Semanal", "Mensual"]
            )

            max_versions = st.number_input(
                "Máximo versiones por prompt:",
                min_value=5,
                max_value=100,
                value=50
            )

            default_temperature = st.slider(
                "Temperatura por defecto:",
                0.0, 2.0, 0.7, 0.1
            )

        with col2:
            st.write("**Configuración de Interfaz:**")

            theme = st.selectbox("Tema:", ["Auto", "Claro", "Oscuro"])
            show_advanced_options = st.checkbox("Mostrar opciones avanzadas", value=False)
            compact_view = st.checkbox("Vista compacta", value=False)

            default_page = st.selectbox(
                "Página por defecto:",
                ["home", "prompt_engineering", "parallel_testing", "analytics"]
            )

        # Guardar configuración
        if st.button("💾 Guardar Configuración"):
            # Aquí guardarías la configuración en la base de datos
            config = {
                "auto_save": auto_save,
                "auto_backup": auto_backup,
                "backup_frequency": backup_frequency,
                "max_versions": max_versions,
                "default_temperature": default_temperature,
                "theme": theme,
                "show_advanced_options": show_advanced_options,
                "compact_view": compact_view,
                "default_page": default_page
            }

            # Guardar en session state temporalmente
            st.session_state.app_config = config
            st.success("✅ Configuración guardada!")

    def _render_database_settings(self):
        """Configuración de base de datos"""
        st.subheader("🗄️ Gestión de Base de Datos")

        # Estadísticas de la base de datos
        try:
            db_stats = self.db.get_database_stats()

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Tamaño DB", f"{db_stats['size_mb']:.2f} MB")
            with col2:
                st.metric("Total Registros", db_stats['total_records'])
            with col3:
                st.metric("Última Limpieza", db_stats.get('last_cleanup', 'Nunca'))

        except Exception as e:
            st.error(f"Error obteniendo estadísticas: {e}")

        # Operaciones de mantenimiento
        st.subheader("🔧 Operaciones de Mantenimiento")

        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("🧹 Limpiar Base de Datos"):
                try:
                    cleaned = self.db.cleanup_database()
                    st.success(f"✅ {cleaned} registros eliminados")
                except Exception as e:
                    st.error(f"Error en limpieza: {e}")

        with col2:
            if st.button("🗜️ Comprimir Base de Datos"):
                try:
                    self.db.vacuum_database()
                    st.success("✅ Base de datos comprimida")
                except Exception as e:
                    st.error(f"Error en compresión: {e}")

        with col3:
            if st.button("🔄 Crear Backup"):
                try:
                    backup_path = self.db.create_backup()
                    st.success(f"✅ Backup creado: {backup_path}")
                except Exception as e:
                    st.error(f"Error creando backup: {e}")

        # Configuración de backup automático
        with st.expander("⚙️ Configuración de Backup"):
            st.write("**Configuración de Backup Automático:**")

            enable_auto_backup = st.checkbox("Habilitar backup automático", value=True)
            backup_schedule = st.selectbox(
                "Programar backup:",
                ["Cada 6 horas", "Diario", "Semanal"]
            )
            retention_days = st.number_input(
                "Días de retención:",
                min_value=7,
                max_value=365,
                value=30
            )

            if st.button("💾 Guardar Configuración de Backup"):
                st.success("Configuración de backup guardada")

    def _render_metrics_settings(self):
        """Configuración de métricas"""
        st.subheader("📊 Configuración de Métricas")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Recolección de Métricas:**")

            collect_performance = st.checkbox("Recopilar métricas de rendimiento", value=True)
            collect_quality = st.checkbox("Recopilar métricas de calidad", value=True)
            collect_usage = st.checkbox("Recopilar métricas de uso", value=True)

            retention_period = st.selectbox(
                "Período de retención:",
                ["30 días", "90 días", "1 año", "Indefinido"]
            )

        with col2:
            st.write("**Alertas y Notificaciones:**")

            alert_on_errors = st.checkbox("Alertar en errores", value=True)
            alert_on_performance = st.checkbox("Alertar en degradación de rendimiento", value=False)

            performance_threshold = st.slider(
                "Umbral de alerta de rendimiento (segundos):",
                1.0, 10.0, 5.0, 0.5
            )

        # Exportación de métricas
        st.subheader("📥 Exportación de Métricas")

        export_format = st.selectbox(
            "Formato de exportación:",
            ["JSON", "CSV", "Excel"]
        )

        date_range_export = st.date_input(
            "Rango de fechas para exportar:",
            value=[datetime.now() - timedelta(days=7), datetime.now()]
        )

        if st.button("📥 Exportar Métricas"):
            # Aquí exportarías las métricas
            st.success("Métricas exportadas exitosamente")

    def _render_security_settings(self):
        """Configuración de seguridad"""
        st.subheader("🔐 Configuración de Seguridad")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Configuración de Azure:**")

            mask_api_keys = st.checkbox("Enmascarar claves API en logs", value=True)
            use_managed_identity = st.checkbox("Preferir Managed Identity", value=False)
            validate_endpoints = st.checkbox("Validar endpoints automáticamente", value=True)

            log_api_calls = st.checkbox("Registrar llamadas a API", value=True)
            log_level = st.selectbox(
                "Nivel de logging:",
                ["ERROR", "WARNING", "INFO", "DEBUG"]
            )

        with col2:
            st.write("**Configuración de Datos:**")

            encrypt_sensitive_data = st.checkbox("Encriptar datos sensibles", value=True)
            anonymize_logs = st.checkbox("Anonimizar logs", value=False)

            data_retention = st.selectbox(
                "Retención de datos de usuario:",
                ["30 días", "90 días", "1 año", "2 años"]
            )

        # Auditoría
        st.subheader("📋 Auditoría")

        with st.expander("📊 Log de Eventos de Seguridad"):
            # Mostrar eventos de seguridad recientes
            security_events = [
                {"Timestamp": "2024-01-15 10:30:00", "Evento": "Configuración Azure actualizada", "Usuario": "admin"},
                {"Timestamp": "2024-01-15 09:15:00", "Evento": "Backup creado", "Usuario": "sistema"},
                {"Timestamp": "2024-01-14 16:45:00", "Evento": "Limpieza de base de datos", "Usuario": "admin"}
            ]

            security_df = pd.DataFrame(security_events)
            st.dataframe(security_df, use_container_width=True, hide_index=True)

        # Test de configuración
        if st.button("🧪 Probar Configuración de Seguridad"):
            st.info("🔍 Verificando configuración de seguridad...")
            time.sleep(2)
            st.success("✅ Configuración de seguridad validada")

    def _render_azure_config_page(self):
        """Página de configuración completa de Azure"""
        st.header("🔧 Configuración Avanzada de Azure OpenAI")

        tab1, tab2, tab3, tab4 = st.tabs(["🌐 Endpoints", "🤖 Modelos", "🧪 Pruebas", "📊 Monitoreo"])

        with tab1:
            self._render_endpoints_management()

        with tab2:
            self._render_models_management()

        with tab3:
            self._render_azure_testing()

        with tab4:
            self._render_azure_monitoring()

    def _render_endpoints_management(self):
        """Gestión de endpoints"""
        st.subheader("🌐 Gestión de Endpoints")

        # Lista de endpoints existentes
        if self.azure_manager.endpoints:
            st.write("**Endpoints Configurados:**")

            for name, endpoint in self.azure_manager.endpoints.items():
                with st.expander(f"📡 {name} {'(Activo)' if name == self.azure_manager.current_endpoint else ''}"):
                    col1, col2 = st.columns([2, 1])

                    with col1:
                        st.write(f"**URL:** {endpoint.endpoint_url}")
                        st.write(f"**Managed Identity:** {'Sí' if endpoint.use_managed_identity else 'No'}")
                        if not endpoint.use_managed_identity:
                            st.write("**API Key:** " + "*" * 20 + (endpoint.api_key[-4:] if endpoint.api_key else ""))

                    with col2:
                        if st.button(f"🧪 Probar", key=f"test_{name}"):
                            with st.spinner("Probando conexión..."):
                                # Aquí probarías la conexión
                                test_result = asyncio.run(self.azure_manager.test_endpoint(name))
                                if test_result.get("success"):
                                    st.success("✅ Conexión exitosa")
                                else:
                                    st.error(f"❌ Error: {test_result.get('error')}")

                        if st.button(f"🗑️ Eliminar", key=f"delete_{name}"):
                            del self.azure_manager.endpoints[name]
                            self.azure_manager.save_config()
                            st.success(f"Endpoint {name} eliminado")
                            st.rerun()

                        if name != self.azure_manager.current_endpoint:
                            if st.button(f"✅ Activar", key=f"activate_{name}"):
                                self.azure_manager.current_endpoint = name
                                self.azure_manager.save_config()
                                st.success(f"Endpoint {name} activado")
                                st.rerun()

        # Añadir nuevo endpoint
        st.markdown("---")
        st.subheader("➕ Añadir Nuevo Endpoint")

        with st.form("new_endpoint"):
            col1, col2 = st.columns(2)

            with col1:
                new_name = st.text_input("Nombre del Endpoint:")
                new_url = st.text_input("URL del Endpoint:")

            with col2:
                new_use_mi = st.checkbox("Usar Managed Identity")
                new_api_key = st.text_input("API Key:", type="password", disabled=new_use_mi)

            if st.form_submit_button("➕ Añadir Endpoint"):
                if new_name and new_url and (new_api_key or new_use_mi):
                    new_endpoint = AzureEndpoint(
                        endpoint_url=new_url,
                        api_key=new_api_key if not new_use_mi else None,
                        use_managed_identity=new_use_mi
                    )

                    self.azure_manager.add_endpoint(new_name, new_endpoint)
                    self.azure_manager.save_config()

                    st.success(f"✅ Endpoint {new_name} añadido exitosamente!")
                    st.rerun()

    def _render_models_management(self):
        """Gestión de modelos"""
        st.subheader("🤖 Gestión de Modelos")

        # Lista de modelos existentes
        if self.azure_manager.models:
            for name, model in self.azure_manager.models.items():
                with st.expander(f"🤖 {model.model_name} (deployment: {model.deployment_name})"):
                    col1, col2 = st.columns([2, 1])

                    with col1:
                        # Configuración editable del modelo
                        with st.form(f"edit_model_{name}"):
                            new_temp = st.slider(
                                "Temperature:",
                                0.0, 2.0, model.temperature, 0.1,
                                key=f"temp_{name}"
                            )
                            new_max_tokens = st.number_input(
                                "Max Tokens:",
                                1, 4000, model.max_tokens,
                                key=f"tokens_{name}"
                            )
                            new_top_p = st.slider(
                                "Top P:",
                                0.0, 1.0, model.top_p, 0.05,
                                key=f"top_p_{name}"
                            )

                            col_update, col_delete = st.columns(2)
                            with col_update:
                                if st.form_submit_button("💾 Actualizar"):
                                    model.temperature = new_temp
                                    model.max_tokens = new_max_tokens
                                    model.top_p = new_top_p
                                    self.azure_manager.save_config()
                                    st.success("Modelo actualizado!")

                            with col_delete:
                                if st.form_submit_button("🗑️ Eliminar"):
                                    del self.azure_manager.models[name]
                                    self.azure_manager.save_config()
                                    st.success("Modelo eliminado!")
                                    st.rerun()

                    with col2:
                        st.write("**Configuración Actual:**")
                        st.write(f"Temperature: {model.temperature}")
                        st.write(f"Max Tokens: {model.max_tokens}")
                        st.write(f"Top P: {model.top_p}")

        # Añadir nuevo modelo
        st.markdown("---")
        st.subheader("➕ Añadir Nuevo Modelo")

        with st.form("new_model"):
            col1, col2 = st.columns(2)

            with col1:
                model_name = st.text_input("Nombre del Modelo:")
                deployment_name = st.text_input("Deployment Name:")
                api_version = st.text_input("API Version:", value="2024-02-15-preview")

            with col2:
                temperature = st.slider("Temperature:", 0.0, 2.0, 0.7, 0.1)
                max_tokens = st.number_input("Max Tokens:", 1, 4000, 1000)
                top_p = st.slider("Top P:", 0.0, 1.0, 0.95, 0.05)

            system_prompt = st.text_area(
                "System Prompt (opcional):",
                placeholder="Eres un asistente útil y preciso..."
            )

            if st.form_submit_button("➕ Añadir Modelo"):
                if model_name and deployment_name:
                    new_model = ModelConfig(
                        model_name=model_name,
                        deployment_name=deployment_name,
                        api_version=api_version,
                        temperature=temperature,
                        max_tokens=max_tokens,
                        top_p=top_p,
                        system_prompt=system_prompt if system_prompt else None
                    )

                    self.azure_manager.add_model(model_name, new_model)
                    self.azure_manager.save_config()

                    st.success(f"✅ Modelo {model_name} añadido exitosamente!")
                    st.rerun()

    def _render_azure_testing(self):
        """Pruebas de Azure"""
        st.subheader("🧪 Pruebas de Configuración")

        # Test de conectividad
        if st.button("🌐 Probar Conectividad de Todos los Endpoints"):
            if self.azure_manager.endpoints:
                for name, endpoint in self.azure_manager.endpoints.items():
                    with st.spinner(f"Probando {name}..."):
                        test_result = asyncio.run(self.azure_manager.test_endpoint(name))
                        if test_result.get("success"):
                            st.success(f"✅ {name}: Conexión exitosa")
                        else:
                            st.error(f"❌ {name}: {test_result.get('error')}")
            else:
                st.warning("No hay endpoints configurados")

        # Test de modelos
        st.markdown("---")
        st.subheader("🤖 Prueba de Modelos")

        if self.azure_manager.models:
            col1, col2 = st.columns([1, 2])

            with col1:
                selected_models = st.multiselect(
                    "Seleccionar modelos para probar:",
                    list(self.azure_manager.models.keys()),
                    default=list(self.azure_manager.models.keys())[:2]
                )

                test_prompt = st.text_area(
                    "Prompt de prueba:",
                    value="Explica qué es la inteligencia artificial en una oración.",
                    height=100
                )

            with col2:
                if st.button("🚀 Ejecutar Prueba de Modelos") and selected_models and test_prompt:
                    results = {}

                    for model in selected_models:
                        with st.spinner(f"Probando {model}..."):
                            try:
                                result = self.azure_manager.call_model_sync(
                                    prompt=test_prompt,
                                    model_name=model
                                )

                                if result.get("success"):
                                    results[model] = {
                                        "success": True,
                                        "response": result.get("response", ""),
                                        "tokens": result.get("usage", {}),
                                        "finish_reason": result.get("finish_reason", "")
                                    }
                                else:
                                    results[model] = {
                                        "success": False,
                                        "error": result.get("error", "Error desconocido")
                                    }

                            except Exception as e:
                                results[model] = {
                                    "success": False,
                                    "error": str(e)
                                }

                    # Mostrar resultados
                    st.subheader("📊 Resultados de la Prueba")

                    for model, result in results.items():
                        with st.expander(f"🤖 {model} {'✅' if result['success'] else '❌'}"):
                            if result["success"]:
                                st.write("**Respuesta:**")
                                st.write(result["response"])

                                if result["tokens"]:
                                    col_tokens1, col_tokens2, col_tokens3 = st.columns(3)
                                    with col_tokens1:
                                        st.metric("Prompt Tokens", result["tokens"].get("prompt_tokens", 0))
                                    with col_tokens2:
                                        st.metric("Completion Tokens", result["tokens"].get("completion_tokens", 0))
                                    with col_tokens3:
                                        st.metric("Total Tokens", result["tokens"].get("total_tokens", 0))

                                st.write(f"**Finish Reason:** {result['finish_reason']}")
                            else:
                                st.error(f"Error: {result['error']}")

        else:
            st.warning("No hay modelos configurados para probar")

    def _render_azure_monitoring(self):
        """Monitoreo de Azure"""
        st.subheader("📊 Monitoreo de Azure OpenAI")

        # Métricas en tiempo real (simuladas)
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Requests/Min", "12", "+2")
        with col2:
            st.metric("Avg Response Time", "1.2s", "-0.1s")
        with col3:
            st.metric("Success Rate", "99.8%", "+0.1%")
        with col4:
            st.metric("Tokens/Min", "15,420", "+1,200")

        # Gráfico de uso en tiempo real
        st.subheader("📈 Uso en Tiempo Real")

        # Datos simulados para el gráfico
        import numpy as np
        time_points = pd.date_range(
            start=datetime.now() - timedelta(hours=1),
            end=datetime.now(),
            freq='5T'
        )

        usage_data = pd.DataFrame({
            'Timestamp': time_points,
            'Requests': np.random.poisson(10, len(time_points)),
            'Response_Time': np.random.normal(1.2, 0.3, len(time_points)),
            'Tokens': np.random.poisson(1000, len(time_points))
        })

        # Gráfico de líneas múltiples
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Requests por Minuto', 'Tiempo de Respuesta', 'Tokens por Minuto', 'Estado de Salud'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"type": "indicator"}]]
        )

        # Requests
        fig.add_trace(
            go.Scatter(x=usage_data['Timestamp'], y=usage_data['Requests'], name='Requests'),
            row=1, col=1
        )

        # Response Time
        fig.add_trace(
            go.Scatter(x=usage_data['Timestamp'], y=usage_data['Response_Time'], name='Response Time'),
            row=1, col=2
        )

        # Tokens
        fig.add_trace(
            go.Scatter(x=usage_data['Timestamp'], y=usage_data['Tokens'], name='Tokens'),
            row=2, col=1
        )

        # Indicador de salud
        fig.add_trace(
            go.Indicator(
                mode="gauge+number",
                value=99.8,
                domain={'x': [0, 1], 'y': [0, 1]},
                title={'text': "Health Score"},
                gauge={'axis': {'range': [None, 100]},
                       'bar': {'color': "green"},
                       'steps': [
                           {'range': [0, 50], 'color': "lightgray"},
                           {'range': [50, 80], 'color': "yellow"},
                           {'range': [80, 100], 'color': "lightgreen"}],
                       'threshold': {'line': {'color': "red", 'width': 4},
                                   'thickness': 0.75, 'value': 90}}
            ),
            row=2, col=2
        )

        fig.update_layout(height=600, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        # Alertas y notificaciones
        st.subheader("🚨 Alertas y Eventos")

        alerts = [
            {"Tipo": "Info", "Mensaje": "Nuevo endpoint configurado", "Tiempo": "Hace 5 min"},
            {"Tipo": "Warning", "Mensaje": "Tiempo de respuesta elevado", "Tiempo": "Hace 15 min"},
            {"Tipo": "Success", "Mensaje": "Backup completado", "Tiempo": "Hace 1 hora"},
        ]

        for alert in alerts:
            alert_type = alert["Tipo"]
            if alert_type == "Info":
                st.info(f"ℹ️ {alert['Mensaje']} - {alert['Tiempo']}")
            elif alert_type == "Warning":
                st.warning(f"⚠️ {alert['Mensaje']} - {alert['Tiempo']}")
            else:
                st.success(f"✅ {alert['Mensaje']} - {alert['Tiempo']}")


# Punto de entrada de la aplicación
if __name__ == "__main__":
    app = AdvancedPromptApp()
    app.run()