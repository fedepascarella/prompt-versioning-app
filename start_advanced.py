#!/usr/bin/env python3
"""
Script de inicio para la aplicación avanzada de prompt engineering
Configuración automática del entorno y verificaciones previas
"""
import sys
import os
import subprocess
import importlib
from pathlib import Path

def check_python_version():
    """Verifica la versión de Python"""
    if sys.version_info < (3, 8):
        print("❌ Error: Python 3.8 o superior es requerido")
        print(f"   Versión actual: {sys.version}")
        sys.exit(1)
    else:
        print(f"✅ Python {sys.version.split()[0]} - OK")

def check_dependencies():
    """Verifica las dependencias requeridas"""
    # Mapeo de paquetes a nombres de importación
    packages_map = {
        'streamlit': 'streamlit',
        'pandas': 'pandas',
        'plotly': 'plotly',
        'openai': 'openai',
        'loguru': 'loguru',
        'scikit-learn': 'sklearn',
        'textstat': 'textstat',
        'nltk': 'nltk',
        'python-dotenv': 'dotenv',
        'aiohttp': 'aiohttp',
        'httpx': 'httpx'
    }

    missing_packages = []

    for package, import_name in packages_map.items():
        try:
            importlib.import_module(import_name)
            print(f"✅ {package} - OK")
        except ImportError:
            missing_packages.append(package)
            print(f"❌ {package} - FALTANTE")

    if missing_packages:
        print(f"\n⚠️  Paquetes faltantes: {', '.join(missing_packages)}")
        print("💡 Opciones de instalación:")
        print("   1. pip install -r requirements_minimal.txt")
        print("   2. python install_dependencies.py")
        print("   3. Instalación manual de cada paquete")

        install = input("\n¿Usar instalador automático? (y/N): ").lower().strip()
        if install == 'y':
            print("📦 Ejecutando instalador automático...")
            try:
                subprocess.check_call([sys.executable, 'install_dependencies.py'])
                print("✅ Instalación completada")

                # Verificar nuevamente
                print("\n🔍 Re-verificando dependencias...")
                return check_dependencies()

            except subprocess.CalledProcessError:
                print("❌ Error en instalación automática")
                print("💡 Intenta instalación manual:")
                for package in missing_packages:
                    print(f"   pip install {package}")
                sys.exit(1)
        else:
            print("\n💡 Para continuar, instala las dependencias manualmente:")
            for package in missing_packages:
                print(f"   pip install {package}")
            sys.exit(1)

def setup_directories():
    """Crea directorios necesarios"""
    directories = ['data', 'logs', 'config', 'data/backups']

    for directory in directories:
        path = Path(directory)
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
            print(f"📁 Creado directorio: {directory}")
        else:
            print(f"✅ Directorio existe: {directory}")

def check_configuration():
    """Verifica configuración básica"""
    config_files = [
        ('.env', False),
        ('config/azure_config.json', False),
    ]

    config_found = False

    for config_file, required in config_files:
        if Path(config_file).exists():
            print(f"✅ Configuración encontrada: {config_file}")
            config_found = True
        else:
            print(f"⚠️  Configuración no encontrada: {config_file}")

    if not config_found:
        print("\n💡 No se encontró configuración de Azure OpenAI.")
        print("   Puedes configurar usando:")
        print("   1. Variables de entorno (.env)")
        print("   2. Archivo de configuración (config/azure_config.json)")
        print("   3. La interfaz web de la aplicación")

def download_nltk_data():
    """Descarga datos necesarios de NLTK"""
    try:
        import nltk
        print("📚 Descargando datos de NLTK...")

        # Descargar en modo silencioso
        import ssl
        try:
            _create_unverified_https_context = ssl._create_unverified_context
        except AttributeError:
            pass
        else:
            ssl._create_default_https_context = _create_unverified_https_context

        nltk.download('punkt', quiet=True)
        nltk.download('stopwords', quiet=True)
        print("✅ Datos de NLTK descargados")

    except Exception as e:
        print(f"⚠️  Error descargando datos de NLTK: {e}")
        print("   La aplicación funcionará pero con funcionalidad limitada")

def clean_streamlit_warnings():
    """Limpia warnings de Streamlit eliminando cache"""
    try:
        import shutil
        cache_dirs = [
            Path.cwd() / "__pycache__"
        ]

        for cache_dir in cache_dirs:
            if cache_dir.exists():
                shutil.rmtree(cache_dir)

        print("✅ Cache de Python limpiado")

    except Exception as e:
        print(f"⚠️  Error limpiando cache: {e}")

def main():
    """Función principal"""
    print("🚀 Advanced Prompt Engineering Suite")
    print("=" * 50)

    # Verificaciones
    print("\n🔍 Verificando sistema...")
    check_python_version()
    check_dependencies()

    print("\n📁 Configurando directorios...")
    setup_directories()

    print("\n⚙️  Verificando configuración...")
    check_configuration()

    print("\n🧹 Limpiando cache para evitar warnings...")
    clean_streamlit_warnings()

    print("\n📚 Configurando recursos adicionales...")
    download_nltk_data()

    print("\n" + "=" * 50)
    print("✅ Sistema listo para usar!")
    print("\n🌐 Iniciando aplicación web...")
    print("📍 La aplicación se abrirá en: http://localhost:8501")
    print("💡 Presiona Ctrl+C para detener la aplicación")
    print("=" * 50)

    # Iniciar Streamlit
    try:
        os.system("streamlit run app_advanced.py")
    except KeyboardInterrupt:
        print("\n👋 Aplicación detenida por el usuario")
    except Exception as e:
        print(f"\n❌ Error iniciando la aplicación: {e}")
        print("💡 Intenta ejecutar manualmente: streamlit run app_advanced.py")

if __name__ == "__main__":
    main()