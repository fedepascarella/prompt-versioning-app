#!/usr/bin/env python3
"""
Script de instalación de dependencias con manejo de errores
Instala las dependencias necesarias de forma segura
"""
import subprocess
import sys
import importlib.util

def install_package(package):
    """Instala un paquete individual"""
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error instalando {package}: {e}")
        return False

def check_package(package_name, import_name=None):
    """Verifica si un paquete está instalado"""
    if import_name is None:
        import_name = package_name

    try:
        importlib.import_module(import_name)
        return True
    except ImportError:
        return False

def main():
    """Instala las dependencias principales"""
    print("🚀 Instalando dependencias del Advanced Prompt Engineering Suite")
    print("=" * 60)

    # Dependencias principales (sin versiones específicas para evitar conflictos)
    essential_packages = [
        ('streamlit', 'streamlit'),
        ('openai', 'openai'),
        ('pandas', 'pandas'),
        ('numpy', 'numpy'),
        ('plotly', 'plotly'),
        ('python-dotenv', 'dotenv'),
        ('loguru', 'loguru'),
        ('scikit-learn', 'sklearn'),
        ('textstat', 'textstat'),
        ('nltk', 'nltk'),
        ('aiohttp', 'aiohttp'),
        ('httpx', 'httpx'),
    ]

    # Dependencias opcionales
    optional_packages = [
        ('azure-identity', 'azure.identity'),
        ('altair', 'altair'),
        ('pytest', 'pytest'),
        ('black', 'black'),
        ('flake8', 'flake8'),
        ('mypy', 'mypy'),
    ]

    print("📦 Instalando dependencias esenciales...")
    failed_essential = []

    for package, import_name in essential_packages:
        if check_package(package, import_name):
            print(f"✅ {package} ya está instalado")
        else:
            print(f"📥 Instalando {package}...")
            if install_package(package):
                print(f"✅ {package} instalado exitosamente")
            else:
                failed_essential.append(package)

    print("\n📦 Instalando dependencias opcionales...")
    failed_optional = []

    for package, import_name in optional_packages:
        if check_package(package, import_name):
            print(f"✅ {package} ya está instalado")
        else:
            print(f"📥 Instalando {package}...")
            if install_package(package):
                print(f"✅ {package} instalado exitosamente")
            else:
                failed_optional.append(package)
                print(f"⚠️  {package} no se pudo instalar (opcional)")

    # Verificar módulos estándar
    print("\n🔍 Verificando módulos estándar de Python...")
    standard_modules = [
        'sqlite3', 'asyncio', 'difflib', 'datetime', 'hashlib',
        'json', 'pathlib', 'zipfile', 'io', 're', 'csv', 'typing', 'html'
    ]

    for module in standard_modules:
        if check_package(module):
            print(f"✅ {module} disponible")
        else:
            print(f"⚠️  {module} no disponible")

    # Resumen
    print("\n" + "=" * 60)
    print("📋 RESUMEN DE INSTALACIÓN")
    print("=" * 60)

    if not failed_essential:
        print("✅ Todas las dependencias esenciales instaladas correctamente")
    else:
        print(f"❌ Dependencias esenciales fallidas: {', '.join(failed_essential)}")

    if failed_optional:
        print(f"⚠️  Dependencias opcionales fallidas: {', '.join(failed_optional)}")
    else:
        print("✅ Todas las dependencias opcionales instaladas")

    print("\n💡 PRÓXIMOS PASOS:")

    if not failed_essential:
        print("1. ✅ Ejecutar: python start_advanced.py")
        print("2. ✅ O ejecutar: streamlit run app_advanced.py")
    else:
        print("1. ❌ Resolver dependencias fallidas antes de continuar")
        print("2. 💡 Intentar instalación manual:")
        for package in failed_essential:
            print(f"   pip install {package}")

    print("\n🌐 La aplicación estará disponible en: http://localhost:8501")

if __name__ == "__main__":
    main()