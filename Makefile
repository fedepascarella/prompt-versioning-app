# Makefile para el Prompt Versioning System
# Para usar en Windows, puedes instalar Make o usar los comandos directamente

# Variables
PYTHON = python
PIP = pip
STREAMLIT = streamlit
PYTEST = pytest

# Colores para output
GREEN = \033[0;32m
RED = \033[0;31m
BLUE = \033[0;34m
NC = \033[0m # No Color

.PHONY: help install run test clean lint format check-deps backup

# Target por defecto
help:
	@echo "$(BLUE)Prompt Versioning System - Comandos disponibles:$(NC)"
	@echo ""
	@echo "$(GREEN)Configuración:$(NC)"
	@echo "  install     - Instalar dependencias"
	@echo "  check-deps  - Verificar dependencias"
	@echo ""
	@echo "$(GREEN)Ejecución:$(NC)"
	@echo "  run         - Ejecutar la aplicación Streamlit"
	@echo "  start       - Alias para run"
	@echo ""
	@echo "$(GREEN)Testing:$(NC)"
	@echo "  test        - Ejecutar todos los tests"
	@echo "  test-unit   - Ejecutar solo tests unitarios"
	@echo "  test-cov    - Ejecutar tests con coverage"
	@echo "  test-html   - Generar reporte HTML de coverage"
	@echo ""
	@echo "$(GREEN)Calidad de código:$(NC)"
	@echo "  lint        - Ejecutar linting con flake8"
	@echo "  format      - Formatear código con black"
	@echo "  type-check  - Verificar tipos con mypy"
	@echo ""
	@echo "$(GREEN)Mantenimiento:$(NC)"
	@echo "  clean       - Limpiar archivos temporales"
	@echo "  backup      - Crear backup de la base de datos"
	@echo "  reset-db    - Resetear base de datos (¡CUIDADO!)"

# Instalación de dependencias
install:
	@echo "$(BLUE)Instalando dependencias...$(NC)"
	$(PIP) install -r requirements.txt
	@echo "$(GREEN)✓ Dependencias instaladas$(NC)"

# Verificar dependencias
check-deps:
	@echo "$(BLUE)Verificando dependencias...$(NC)"
	@$(PYTHON) -c "import streamlit, pandas, sqlite3; print('✓ Dependencias principales OK')"
	@echo "$(GREEN)✓ Verificación completa$(NC)"

# Ejecutar aplicación
run:
	@echo "$(BLUE)Iniciando Prompt Versioning System...$(NC)"
	@echo "$(GREEN)URL: http://localhost:8501$(NC)"
	@echo "$(GREEN)Para detener: Ctrl+C$(NC)"
	@mkdir -p data
	$(STREAMLIT) run app.py

start: run

# Tests
test:
	@echo "$(BLUE)Ejecutando tests...$(NC)"
	$(PYTEST) tests/ -v

test-unit:
	@echo "$(BLUE)Ejecutando tests unitarios...$(NC)"
	$(PYTEST) tests/ -v -m "not integration"

test-cov:
	@echo "$(BLUE)Ejecutando tests con coverage...$(NC)"
	$(PYTEST) --cov=src tests/ -v

test-html:
	@echo "$(BLUE)Generando reporte HTML de coverage...$(NC)"
	$(PYTEST) --cov=src --cov-report=html tests/
	@echo "$(GREEN)✓ Reporte generado en htmlcov/index.html$(NC)"

# Calidad de código
lint:
	@echo "$(BLUE)Ejecutando linting...$(NC)"
	flake8 src/ app.py --max-line-length=88 --extend-ignore=E203,W503

format:
	@echo "$(BLUE)Formateando código...$(NC)"
	black src/ app.py --line-length=88
	@echo "$(GREEN)✓ Código formateado$(NC)"

type-check:
	@echo "$(BLUE)Verificando tipos...$(NC)"
	mypy src/ --ignore-missing-imports

# Limpieza
clean:
	@echo "$(BLUE)Limpiando archivos temporales...$(NC)"
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage
	rm -rf build/
	rm -rf dist/
	@echo "$(GREEN)✓ Limpieza completa$(NC)"

# Backup de base de datos
backup:
	@echo "$(BLUE)Creando backup de base de datos...$(NC)"
	@mkdir -p backups
	@if [ -f data/prompt_versions.db ]; then \
		cp data/prompt_versions.db backups/backup_$$(date +%Y%m%d_%H%M%S).db; \
		echo "$(GREEN)✓ Backup creado en backups/$(NC)"; \
	else \
		echo "$(RED)✗ No se encontró base de datos$(NC)"; \
	fi

# Reset de base de datos (PELIGROSO)
reset-db:
	@echo "$(RED)⚠️  ADVERTENCIA: Esto eliminará TODOS los datos!$(NC)"
	@echo "Presiona Ctrl+C para cancelar, Enter para continuar..."
	@read confirm
	@rm -f data/prompt_versions.db
	@echo "$(GREEN)✓ Base de datos reseteada$(NC)"

# Crear distribución
dist:
	@echo "$(BLUE)Creando distribución...$(NC)"
	@mkdir -p dist
	@tar -czf dist/prompt-versioning-system-$$(date +%Y%m%d).tar.gz \
		--exclude='.git' \
		--exclude='__pycache__' \
		--exclude='*.pyc' \
		--exclude='data/*.db' \
		--exclude='htmlcov' \
		--exclude='.pytest_cache' \
		.
	@echo "$(GREEN)✓ Distribución creada en dist/$(NC)"

# Inicialización de desarrollo
dev-setup: install
	@echo "$(BLUE)Configurando entorno de desarrollo...$(NC)"
	$(PIP) install black flake8 mypy pytest pytest-cov
	@mkdir -p data
	@mkdir -p backups
	@echo "$(GREEN)✓ Entorno de desarrollo configurado$(NC)"

# Verificación completa
check-all: lint type-check test
	@echo "$(GREEN)✓ Verificación completa exitosa$(NC)"

# Información del sistema
info:
	@echo "$(BLUE)Información del sistema:$(NC)"
	@echo "Python: $$(python --version)"
	@echo "Pip: $$(pip --version)"
	@echo "Streamlit: $$(streamlit version 2>/dev/null || echo 'No instalado')"
	@echo "Pytest: $$(pytest --version 2>/dev/null || echo 'No instalado')"
	@if [ -f data/prompt_versions.db ]; then \
		echo "Base de datos: $(GREEN)Existe$(NC)"; \
	else \
		echo "Base de datos: $(RED)No existe$(NC)"; \
	fi
