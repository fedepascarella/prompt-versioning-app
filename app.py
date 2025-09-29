import streamlit as st
import json
import datetime
import hashlib
import pandas as pd
from pathlib import Path
import difflib
import sqlite3
import os

# Configuración de la página
st.set_page_config(
    page_title="Prompt Versioning System",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Importar módulos locales
from src.database import Database
from src.prompt_manager import PromptManager
from src.version_comparator import VersionComparator
from src.export_import import ExportImport

class PromptVersioningApp:
    def __init__(self):
        self.db = Database()
        self.prompt_manager = PromptManager(self.db)
        self.version_comparator = VersionComparator()
        self.export_import = ExportImport(self.db)
        
    def run(self):
        st.title("🔄 Prompt Versioning System")
        st.markdown("### Gestiona y versiona tus prompts de manera profesional")
        
        # Sidebar para navegación
        with st.sidebar:
            st.header("📋 Navegación")
            page = st.radio(
                "Selecciona una opción:",
                ["📝 Crear/Editar Prompts", "📊 Ver Historial", "🔍 Comparar Versiones", 
                 "📁 Exportar/Importar", "⚙️ Configuración"]
            )
        
        # Rutas de la aplicación
        if page == "📝 Crear/Editar Prompts":
            self.create_edit_prompts()
        elif page == "📊 Ver Historial":
            self.view_history()
        elif page == "🔍 Comparar Versiones":
            self.compare_versions()
        elif page == "📁 Exportar/Importar":
            self.export_import_page()
        elif page == "⚙️ Configuración":
            self.settings_page()
    
    def create_edit_prompts(self):
        st.header("📝 Crear/Editar Prompts")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # Formulario para crear/editar prompt
            prompt_name = st.text_input("Nombre del Prompt", placeholder="Ej: prompt_chatbot_asistente")
            
            # Seleccionar prompt existente o crear nuevo
            existing_prompts = self.prompt_manager.get_all_prompt_names()
            if existing_prompts:
                selected_prompt = st.selectbox(
                    "O selecciona un prompt existente:",
                    ["Nuevo prompt"] + existing_prompts
                )
                if selected_prompt != "Nuevo prompt":
                    prompt_name = selected_prompt
                    latest_version = self.prompt_manager.get_latest_version(prompt_name)
                    if latest_version:
                        st.session_state.prompt_content = latest_version['content']
                        st.session_state.prompt_description = latest_version['description']
            
            prompt_content = st.text_area(
                "Contenido del Prompt",
                height=300,
                value=st.session_state.get('prompt_content', ''),
                placeholder="Escribe aquí tu prompt..."
            )
            
            description = st.text_area(
                "Descripción de los cambios",
                height=100,
                value=st.session_state.get('prompt_description', ''),
                placeholder="Describe qué cambios realizaste en esta versión..."
            )
            
            tags = st.text_input(
                "Tags (separados por comas)",
                placeholder="chatbot, asistente, español"
            )
            
            col_save, col_clear = st.columns(2)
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
                            st.success("✅ Versión guardada exitosamente!")
                            st.session_state.prompt_content = ""
                            st.session_state.prompt_description = ""
                            st.rerun()
                        else:
                            st.error("❌ Error al guardar la versión")
                    else:
                        st.error("⚠️ Nombre y contenido son requeridos")
            
            with col_clear:
                if st.button("🗑️ Limpiar"):
                    st.session_state.prompt_content = ""
                    st.session_state.prompt_description = ""
                    st.rerun()
        
        with col2:
            st.subheader("📊 Estadísticas")
            stats = self.prompt_manager.get_stats()
            st.metric("Total Prompts", stats['total_prompts'])
            st.metric("Total Versiones", stats['total_versions'])
            st.metric("Prompts Activos", stats['active_prompts'])
            
            # Mostrar prompts recientes
            st.subheader("🕐 Actividad Reciente")
            recent = self.prompt_manager.get_recent_activity(limit=5)
            for item in recent:
                with st.container():
                    st.markdown(f"**{item['name']}** v{item['version']}")
                    st.caption(f"{item['created_at']} - {item['description'][:50]}...")
    
    def view_history(self):
        st.header("📊 Historial de Versiones")
        
        # Filtros
        col1, col2, col3 = st.columns(3)
        with col1:
            prompt_names = self.prompt_manager.get_all_prompt_names()
            selected_prompt = st.selectbox("Filtrar por Prompt:", ["Todos"] + prompt_names)
        
        with col2:
            date_range = st.date_input("Rango de fechas:", value=[])
        
        with col3:
            search_term = st.text_input("Buscar en contenido:")
        
        # Obtener historial
        history = self.prompt_manager.get_history(
            prompt_name=selected_prompt if selected_prompt != "Todos" else None,
            search_term=search_term,
            date_range=date_range
        )
        
        if history:
            # Mostrar en tabla
            df = pd.DataFrame(history)
            df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%d %H:%M')
            
            # Agregar columnas de acción
            selected_versions = []
            for idx, row in df.iterrows():
                col1, col2, col3, col4, col5, col6 = st.columns([1, 2, 1, 3, 2, 1])
                
                with col1:
                    if st.checkbox("", key=f"select_{row['id']}"):
                        selected_versions.append(row['id'])
                
                with col2:
                    st.write(f"**{row['name']}**")
                
                with col3:
                    st.write(f"v{row['version']}")
                
                with col4:
                    st.write(row['description'][:80] + "..." if len(row['description']) > 80 else row['description'])
                
                with col5:
                    st.write(row['created_at'])
                
                with col6:
                    if st.button("👁️", key=f"view_{row['id']}", help="Ver detalles"):
                        st.session_state.selected_version_id = row['id']
            
            # Acciones para versiones seleccionadas
            if selected_versions:
                st.markdown("---")
                col1, col2, col3 = st.columns(3)
                with col1:
                    if st.button("🔍 Comparar Seleccionadas"):
                        if len(selected_versions) == 2:
                            st.session_state.compare_versions = selected_versions
                            st.success("Versiones seleccionadas para comparación")
                        else:
                            st.error("Selecciona exactamente 2 versiones para comparar")
                
                with col2:
                    if st.button("📁 Exportar Seleccionadas"):
                        export_data = self.export_import.export_versions(selected_versions)
                        st.download_button(
                            label="⬇️ Descargar JSON",
                            data=export_data,
                            file_name=f"prompt_versions_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                            mime="application/json"
                        )
        else:
            st.info("No se encontraron versiones con los filtros aplicados")
        
        # Mostrar detalles de versión seleccionada
        if hasattr(st.session_state, 'selected_version_id'):
            version_details = self.prompt_manager.get_version_details(st.session_state.selected_version_id)
            if version_details:
                st.markdown("---")
                st.subheader(f"📄 Detalles: {version_details['name']} v{version_details['version']}")
                
                col1, col2 = st.columns([2, 1])
                with col1:
                    st.markdown("**Contenido:**")
                    st.code(version_details['content'], language="text")
                
                with col2:
                    st.markdown("**Metadatos:**")
                    st.write(f"**Versión:** {version_details['version']}")
                    st.write(f"**Creado:** {version_details['created_at']}")
                    st.write(f"**Hash:** {version_details['content_hash'][:10]}...")
                    if version_details['tags']:
                        st.write(f"**Tags:** {', '.join(version_details['tags'])}")
                    st.markdown("**Descripción:**")
                    st.write(version_details['description'])
    
    def compare_versions(self):
        st.header("🔍 Comparar Versiones")
        
        prompt_names = self.prompt_manager.get_all_prompt_names()
        if not prompt_names:
            st.warning("No hay prompts disponibles para comparar")
            return
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Versión A")
            prompt_a = st.selectbox("Selecciona prompt:", prompt_names, key="prompt_a")
            versions_a = self.prompt_manager.get_versions_for_prompt(prompt_a)
            version_a = st.selectbox("Selecciona versión:", versions_a, key="version_a")
            
        with col2:
            st.subheader("Versión B")
            prompt_b = st.selectbox("Selecciona prompt:", prompt_names, key="prompt_b")
            versions_b = self.prompt_manager.get_versions_for_prompt(prompt_b)
            version_b = st.selectbox("Selecciona versión:", versions_b, key="version_b")
        
        if st.button("🔍 Comparar", type="primary"):
            if version_a and version_b:
                comparison = self.version_comparator.compare_versions(version_a, version_b)
                
                st.markdown("---")
                st.subheader("📊 Resultado de la Comparación")
                
                # Métricas de comparación
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Similitud", f"{comparison['similarity']:.1%}")
                with col2:
                    st.metric("Líneas añadidas", comparison['lines_added'])
                with col3:
                    st.metric("Líneas eliminadas", comparison['lines_removed'])
                with col4:
                    st.metric("Líneas modificadas", comparison['lines_modified'])
                
                # Comparación lado a lado
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown(f"**{comparison['version_a_info']['name']} v{comparison['version_a_info']['version']}**")
                    st.code(comparison['version_a_info']['content'], language="text")
                
                with col2:
                    st.markdown(f"**{comparison['version_b_info']['name']} v{comparison['version_b_info']['version']}**")
                    st.code(comparison['version_b_info']['content'], language="text")
                
                # Diff detallado
                st.subheader("🔧 Diferencias Detalladas")
                if comparison['diff_html']:
                    st.markdown(comparison['diff_html'], unsafe_allow_html=True)
                else:
                    st.info("Las versiones son idénticas")
    
    def export_import_page(self):
        st.header("📁 Exportar/Importar")
        
        tab1, tab2 = st.tabs(["📤 Exportar", "📥 Importar"])
        
        with tab1:
            st.subheader("Exportar Prompts")
            
            # Opciones de exportación
            prompt_names = self.prompt_manager.get_all_prompt_names()
            selected_prompts = st.multiselect("Selecciona prompts a exportar:", prompt_names)
            
            export_format = st.selectbox("Formato de exportación:", ["JSON", "CSV", "TXT"])
            include_metadata = st.checkbox("Incluir metadatos", value=True)
            
            if st.button("📤 Exportar"):
                if selected_prompts:
                    export_data = self.export_import.export_prompts(
                        selected_prompts, 
                        format=export_format.lower(),
                        include_metadata=include_metadata
                    )
                    
                    filename = f"prompts_export_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.{export_format.lower()}"
                    
                    st.download_button(
                        label=f"⬇️ Descargar {export_format}",
                        data=export_data,
                        file_name=filename,
                        mime=f"application/{export_format.lower()}"
                    )
                else:
                    st.error("Selecciona al menos un prompt para exportar")
        
        with tab2:
            st.subheader("Importar Prompts")
            
            uploaded_file = st.file_uploader(
                "Selecciona archivo para importar",
                type=['json', 'csv', 'txt']
            )
            
            if uploaded_file:
                try:
                    import_data = uploaded_file.read()
                    file_type = uploaded_file.name.split('.')[-1].lower()
                    
                    # Preview de los datos
                    preview = self.export_import.preview_import(import_data, file_type)
                    
                    st.subheader("👀 Vista Previa")
                    st.json(preview)
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        overwrite_existing = st.checkbox("Sobrescribir prompts existentes")
                    with col2:
                        create_backup = st.checkbox("Crear backup antes de importar", value=True)
                    
                    if st.button("📥 Importar", type="primary"):
                        success = self.export_import.import_prompts(
                            import_data,
                            file_type,
                            overwrite_existing=overwrite_existing,
                            create_backup=create_backup
                        )
                        
                        if success:
                            st.success("✅ Importación completada exitosamente!")
                            st.rerun()
                        else:
                            st.error("❌ Error durante la importación")
                
                except Exception as e:
                    st.error(f"Error al procesar el archivo: {str(e)}")
    
    def settings_page(self):
        st.header("⚙️ Configuración")
        
        tab1, tab2, tab3 = st.tabs(["🔧 General", "🗄️ Base de Datos", "📊 Estadísticas"])
        
        with tab1:
            st.subheader("Configuración General")
            
            # Configuraciones de la aplicación
            auto_backup = st.checkbox("Backup automático", value=True)
            backup_frequency = st.selectbox("Frecuencia de backup:", ["Diario", "Semanal", "Mensual"])
            
            max_versions = st.number_input("Máximo de versiones por prompt:", min_value=5, value=50)
            
            # Configuración de visualización
            st.subheader("Visualización")
            theme = st.selectbox("Tema:", ["Claro", "Oscuro", "Auto"])
            show_line_numbers = st.checkbox("Mostrar números de línea", value=True)
            
            if st.button("💾 Guardar Configuración"):
                # Aquí guardarías la configuración
                st.success("Configuración guardada!")
        
        with tab2:
            st.subheader("Gestión de Base de Datos")
            
            db_stats = self.db.get_database_stats()
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Tamaño DB", f"{db_stats['size_mb']:.2f} MB")
            with col2:
                st.metric("Total Registros", db_stats['total_records'])
            with col3:
                st.metric("Última Limpieza", db_stats['last_cleanup'])
            
            # Operaciones de mantenimiento
            st.subheader("Mantenimiento")
            
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("🧹 Limpiar DB"):
                    cleaned = self.db.cleanup_database()
                    st.success(f"Limpieza completada. {cleaned} registros eliminados.")
            
            with col2:
                if st.button("🗜️ Comprimir DB"):
                    self.db.vacuum_database()
                    st.success("Base de datos comprimida.")
            
            with col3:
                if st.button("🔄 Crear Backup"):
                    backup_path = self.db.create_backup()
                    st.success(f"Backup creado: {backup_path}")
        
        with tab3:
            st.subheader("📊 Estadísticas Detalladas")
            
            # Gráficos y estadísticas
            stats = self.prompt_manager.get_detailed_stats()
            
            # Gráfico de actividad por mes
            if stats['monthly_activity']:
                monthly_df = pd.DataFrame(stats['monthly_activity'])
                st.line_chart(monthly_df.set_index('month'))
            
            # Top prompts más versionados
            if stats['top_versioned_prompts']:
                st.subheader("🏆 Prompts Más Versionados")
                top_df = pd.DataFrame(stats['top_versioned_prompts'])
                st.bar_chart(top_df.set_index('name'))
            
            # Estadísticas de tags
            if stats['tag_usage']:
                st.subheader("🏷️ Uso de Tags")
                tag_df = pd.DataFrame(stats['tag_usage'])
                st.bar_chart(tag_df.set_index('tag'))

# Ejecutar la aplicación
if __name__ == "__main__":
    app = PromptVersioningApp()
    app.run()
