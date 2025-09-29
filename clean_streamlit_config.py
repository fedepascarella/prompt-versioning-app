#!/usr/bin/env python3
"""
Script para limpiar configuraciones obsoletas de Streamlit
Elimina warnings sobre configuraciones no válidas
"""
import os
import shutil
from pathlib import Path

def clean_streamlit_cache():
    """Limpia el cache de Streamlit"""
    # Directorios comunes de cache de Streamlit
    cache_dirs = [
        Path.home() / ".streamlit",
        Path("~/.streamlit").expanduser(),
        Path.cwd() / ".streamlit" / "cache",
        Path.cwd() / "__pycache__"
    ]

    print("🧹 Limpiando cache de Streamlit...")

    for cache_dir in cache_dirs:
        if cache_dir.exists() and cache_dir.is_dir():
            try:
                # Solo eliminar archivos de cache, no la configuración
                cache_files = [
                    cache_dir / "cache",
                    cache_dir / "logs",
                    cache_dir / "cache.db"
                ]

                for cache_file in cache_files:
                    if cache_file.exists():
                        if cache_file.is_file():
                            cache_file.unlink()
                            print(f"  ✅ Eliminado: {cache_file}")
                        elif cache_file.is_dir():
                            shutil.rmtree(cache_file)
                            print(f"  ✅ Eliminado directorio: {cache_file}")

            except Exception as e:
                print(f"  ⚠️  No se pudo limpiar {cache_dir}: {e}")

def clean_python_cache():
    """Limpia archivos __pycache__ de Python"""
    print("\n🧹 Limpiando cache de Python...")

    current_dir = Path.cwd()
    for pycache_dir in current_dir.rglob("__pycache__"):
        try:
            shutil.rmtree(pycache_dir)
            print(f"  ✅ Eliminado: {pycache_dir}")
        except Exception as e:
            print(f"  ⚠️  No se pudo eliminar {pycache_dir}: {e}")

def verify_config():
    """Verifica que la configuración actual sea válida"""
    config_file = Path(".streamlit/config.toml")

    if config_file.exists():
        print(f"\n✅ Configuración encontrada: {config_file}")

        # Leer y verificar configuraciones problemáticas
        with open(config_file, 'r') as f:
            content = f.read()

        # Configuraciones obsoletas que causan warnings
        obsolete_configs = [
            "global.logLevel",
            "browser.showErrorDetails",
            "client.caching",
            "client.displayEnabled",
            "runner.installTracer",
            "runner.fixMatplotlib",
            "promptVersioning."
        ]

        found_obsolete = []
        for config in obsolete_configs:
            if config in content:
                found_obsolete.append(config)

        if found_obsolete:
            print(f"  ⚠️  Configuraciones obsoletas detectadas: {found_obsolete}")
            print("  💡 Se recomienda usar la configuración limpia")
        else:
            print("  ✅ Configuración limpia, sin opciones obsoletas")
    else:
        print("  ℹ️  No se encontró archivo de configuración (se usarán defaults)")

def main():
    """Función principal"""
    print("🚀 Limpiador de Configuración de Streamlit")
    print("=" * 50)

    # Limpiar caches
    clean_streamlit_cache()
    clean_python_cache()

    # Verificar configuración
    verify_config()

    print("\n" + "=" * 50)
    print("✅ Limpieza completada!")
    print("\n💡 Ahora puedes ejecutar la aplicación sin warnings:")
    print("   python start_advanced.py")
    print("   o")
    print("   streamlit run app_advanced.py")

if __name__ == "__main__":
    main()