"""
Módulo de técnicas de prompt engineering con templates
Proporciona técnicas avanzadas y templates para optimizar prompts
"""
import re
import json
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
from enum import Enum
import random
from loguru import logger


class PromptTechnique(Enum):
    """Técnicas de prompt engineering disponibles"""
    CHAIN_OF_THOUGHT = "chain_of_thought"
    FEW_SHOT = "few_shot"
    ZERO_SHOT = "zero_shot"
    ROLE_PROMPTING = "role_prompting"
    INSTRUCTION_FOLLOWING = "instruction_following"
    STEP_BY_STEP = "step_by_step"
    TREE_OF_THOUGHTS = "tree_of_thoughts"
    SELF_CONSISTENCY = "self_consistency"
    RETRIEVAL_AUGMENTED = "retrieval_augmented"
    PERSONA_BASED = "persona_based"


@dataclass
class PromptTemplate:
    """Template base para prompts"""
    name: str
    technique: PromptTechnique
    description: str
    template: str
    variables: List[str]
    examples: List[Dict[str, str]] = field(default_factory=list)
    best_practices: List[str] = field(default_factory=list)
    use_cases: List[str] = field(default_factory=list)
    effectiveness_score: float = 0.0


@dataclass
class PromptVariation:
    """Variación de un prompt para testing A/B"""
    original_prompt: str
    variation_prompt: str
    technique_applied: PromptTechnique
    variation_type: str
    description: str


class PromptTechniqueApplier(ABC):
    """Clase base para aplicadores de técnicas"""

    @abstractmethod
    def apply(self, prompt: str, context: Dict[str, Any] = None) -> str:
        """Aplica la técnica al prompt"""
        pass

    @abstractmethod
    def get_description(self) -> str:
        """Descripción de la técnica"""
        pass


class ChainOfThoughtApplier(PromptTechniqueApplier):
    """Aplica técnica Chain of Thought"""

    def apply(self, prompt: str, context: Dict[str, Any] = None) -> str:
        cot_instruction = """
Piensa paso a paso y muestra tu razonamiento:

1. Analiza la pregunta o problema
2. Identifica los pasos necesarios
3. Ejecuta cada paso explicando tu proceso
4. Llega a una conclusión basada en tu razonamiento

"""
        return cot_instruction + prompt + "\n\nRazonamiento paso a paso:"

    def get_description(self) -> str:
        return "Guía al modelo a razonar paso a paso, mostrando el proceso de pensamiento"


class FewShotApplier(PromptTechniqueApplier):
    """Aplica técnica Few-Shot Learning"""

    def apply(self, prompt: str, context: Dict[str, Any] = None) -> str:
        examples = context.get('examples', []) if context else []

        if not examples:
            return prompt

        few_shot_prompt = "Aquí tienes algunos ejemplos de cómo responder:\n\n"

        for i, example in enumerate(examples, 1):
            input_text = example.get('input', '')
            output_text = example.get('output', '')
            few_shot_prompt += f"Ejemplo {i}:\nEntrada: {input_text}\nSalida: {output_text}\n\n"

        few_shot_prompt += f"Ahora, basándote en estos ejemplos:\n{prompt}"
        return few_shot_prompt

    def get_description(self) -> str:
        return "Proporciona ejemplos específicos para guiar la respuesta del modelo"


class RolePromptingApplier(PromptTechniqueApplier):
    """Aplica técnica de Role Prompting"""

    def apply(self, prompt: str, context: Dict[str, Any] = None) -> str:
        role = context.get('role', 'experto') if context else 'experto'
        role_instruction = f"""
Eres un {role} altamente experimentado y conocedor. Tu objetivo es proporcionar respuestas precisas, útiles y profesionales basadas en tu experiencia y conocimiento especializado.

Características de tu rol:
- Expertise profunda en el área
- Comunicación clara y concisa
- Enfoque práctico y basado en evidencia
- Capacidad para explicar conceptos complejos de manera accesible

"""
        return role_instruction + prompt

    def get_description(self) -> str:
        return "Asigna un rol específico al modelo para mejorar la calidad de la respuesta"


class StepByStepApplier(PromptTechniqueApplier):
    """Aplica técnica Step-by-Step"""

    def apply(self, prompt: str, context: Dict[str, Any] = None) -> str:
        step_instruction = """
Por favor, aborda esta tarea de manera sistemática:

PASO 1: Comprende la solicitud
- Identifica qué se está pidiendo exactamente
- Determina los elementos clave a considerar

PASO 2: Planifica tu enfoque
- Outline los pasos necesarios
- Identifica cualquier información adicional requerida

PASO 3: Ejecuta la solución
- Implementa cada paso de manera ordenada
- Proporciona explicaciones claras

PASO 4: Verifica y refina
- Revisa tu respuesta
- Asegúrate de que aborda completamente la solicitud

"""
        return step_instruction + f"\nTarea: {prompt}"

    def get_description(self) -> str:
        return "Estructura la respuesta en pasos claros y organizados"


class TreeOfThoughtsApplier(PromptTechniqueApplier):
    """Aplica técnica Tree of Thoughts"""

    def apply(self, prompt: str, context: Dict[str, Any] = None) -> str:
        tot_instruction = """
Explora múltiples líneas de razonamiento para esta tarea:

🌳 ÁRBOL DE PENSAMIENTOS:

Rama 1: Enfoque directo
- ¿Cuál sería la respuesta más directa?
- ¿Qué evidencia la apoya?

Rama 2: Enfoque alternativo
- ¿Hay otra manera de ver esto?
- ¿Qué perspectiva diferente podría aplicarse?

Rama 3: Enfoque crítico
- ¿Qué limitaciones o problemas podrían existir?
- ¿Qué contrargumentos son válidos?

Síntesis:
- Evalúa cada rama
- Integra los mejores elementos
- Proporciona una respuesta bien fundamentada

"""
        return tot_instruction + f"\nPregunta/Tarea: {prompt}"

    def get_description(self) -> str:
        return "Explora múltiples líneas de razonamiento antes de llegar a una conclusión"


class SelfConsistencyApplier(PromptTechniqueApplier):
    """Aplica técnica Self-Consistency"""

    def apply(self, prompt: str, context: Dict[str, Any] = None) -> str:
        consistency_instruction = """
Genera múltiples respuestas y evalúa su consistencia:

RESPUESTA 1:
[Proporciona tu primera respuesta completa]

RESPUESTA 2:
[Aborda la misma pregunta desde un ángulo ligeramente diferente]

RESPUESTA 3:
[Una tercera perspectiva sobre la misma cuestión]

EVALUACIÓN DE CONSISTENCIA:
- ¿Qué elementos son consistentes entre las respuestas?
- ¿Dónde hay diferencias y por qué?
- ¿Cuál es la respuesta más confiable y completa?

RESPUESTA FINAL:
[Síntesis basada en la evaluación]

"""
        return consistency_instruction + f"\nPregunta: {prompt}"

    def get_description(self) -> str:
        return "Genera múltiples respuestas y evalúa su consistencia para mayor confiabilidad"


class PersonaBasedApplier(PromptTechniqueApplier):
    """Aplica técnica basada en Persona"""

    def apply(self, prompt: str, context: Dict[str, Any] = None) -> str:
        persona = context.get('persona', {}) if context else {}

        name = persona.get('name', 'Alex')
        background = persona.get('background', 'profesional experimentado')
        traits = persona.get('traits', ['analítico', 'detallista', 'comunicativo'])
        expertise = persona.get('expertise', ['resolución de problemas'])

        persona_instruction = f"""
🎭 PERFIL DE PERSONA:

Nombre: {name}
Trasfondo: {background}
Características clave: {', '.join(traits)}
Áreas de expertise: {', '.join(expertise)}

Como {name}, un {background} con experiencia en {', '.join(expertise)}, responde de manera que refleje tus características de ser {', '.join(traits)}.

Tu estilo de comunicación debe ser:
- Coherente con tu personalidad
- Basado en tu experiencia
- Auténtico a tu forma de pensar

"""
        return persona_instruction + f"\nSituación a abordar: {prompt}"

    def get_description(self) -> str:
        return "Crea una persona específica para que el modelo adopte su perspectiva y estilo"


class PromptEngineeringToolkit:
    """Toolkit principal de prompt engineering"""

    def __init__(self):
        self.appliers = {
            PromptTechnique.CHAIN_OF_THOUGHT: ChainOfThoughtApplier(),
            PromptTechnique.FEW_SHOT: FewShotApplier(),
            PromptTechnique.ROLE_PROMPTING: RolePromptingApplier(),
            PromptTechnique.STEP_BY_STEP: StepByStepApplier(),
            PromptTechnique.TREE_OF_THOUGHTS: TreeOfThoughtsApplier(),
            PromptTechnique.SELF_CONSISTENCY: SelfConsistencyApplier(),
            PromptTechnique.PERSONA_BASED: PersonaBasedApplier(),
        }

        self.templates = self._load_templates()
        self._setup_logging()

    def _setup_logging(self):
        """Configura el sistema de logging"""
        logger.add(
            "logs/prompt_engineering_{time}.log",
            rotation="1 day",
            retention="30 days",
            level="DEBUG",
            format="{time} | {level} | {message}"
        )

    def _load_templates(self) -> Dict[str, PromptTemplate]:
        """Carga templates predefinidos"""
        templates = {}

        # Template Chain of Thought
        templates["analysis_cot"] = PromptTemplate(
            name="Análisis Chain of Thought",
            technique=PromptTechnique.CHAIN_OF_THOUGHT,
            description="Para análisis complejos que requieren razonamiento paso a paso",
            template="""Analiza el siguiente {topic} paso a paso:

1. Contexto y comprensión inicial
2. Factores clave a considerar
3. Análisis detallado
4. Conclusiones y recomendaciones

{content}""",
            variables=["topic", "content"],
            use_cases=["Análisis de datos", "Resolución de problemas", "Toma de decisiones"],
            effectiveness_score=0.85
        )

        # Template Few-Shot
        templates["classification_few_shot"] = PromptTemplate(
            name="Clasificación Few-Shot",
            technique=PromptTechnique.FEW_SHOT,
            description="Para tareas de clasificación con ejemplos",
            template="""Clasifica los siguientes elementos basándote en estos ejemplos:

{examples}

Ahora clasifica: {new_item}

Categoría:""",
            variables=["examples", "new_item"],
            use_cases=["Clasificación de texto", "Categorización", "Etiquetado"],
            effectiveness_score=0.80
        )

        # Template Role-Based
        templates["expert_consultation"] = PromptTemplate(
            name="Consulta de Experto",
            technique=PromptTechnique.ROLE_PROMPTING,
            description="Para obtener perspectivas expertas especializadas",
            template="""Como {expert_role} con {years_experience} años de experiencia en {domain}, proporciona tu análisis experto sobre:

{question}

Considera:
- Mejores prácticas en el campo
- Tendencias actuales
- Posibles riesgos o desafíos
- Recomendaciones específicas""",
            variables=["expert_role", "years_experience", "domain", "question"],
            use_cases=["Consultoría", "Análisis técnico", "Recomendaciones profesionales"],
            effectiveness_score=0.88
        )

        # Template Creative Writing
        templates["creative_persona"] = PromptTemplate(
            name="Escritura Creativa con Persona",
            technique=PromptTechnique.PERSONA_BASED,
            description="Para escritura creativa con personalidad específica",
            template="""Escribe como {character_name}, un {character_description} que {character_traits}.

Tema: {topic}
Estilo: {writing_style}
Audiencia: {target_audience}

Mantén la consistencia del personaje a lo largo del texto.""",
            variables=["character_name", "character_description", "character_traits", "topic", "writing_style", "target_audience"],
            use_cases=["Escritura creativa", "Marketing de contenidos", "Storytelling"],
            effectiveness_score=0.75
        )

        return templates

    def apply_technique(
        self,
        prompt: str,
        technique: PromptTechnique,
        context: Dict[str, Any] = None
    ) -> str:
        """Aplica una técnica específica a un prompt"""
        if technique not in self.appliers:
            logger.warning(f"Técnica no disponible: {technique}")
            return prompt

        try:
            applier = self.appliers[technique]
            enhanced_prompt = applier.apply(prompt, context or {})
            logger.info(f"Técnica {technique.value} aplicada exitosamente")
            return enhanced_prompt

        except Exception as e:
            logger.error(f"Error aplicando técnica {technique.value}: {e}")
            return prompt

    def get_template(self, template_name: str) -> Optional[PromptTemplate]:
        """Obtiene un template por nombre"""
        return self.templates.get(template_name)

    def fill_template(
        self,
        template_name: str,
        variables: Dict[str, str]
    ) -> Optional[str]:
        """Rellena un template con variables"""
        template = self.get_template(template_name)
        if not template:
            return None

        try:
            filled_template = template.template
            for var, value in variables.items():
                placeholder = f"{{{var}}}"
                filled_template = filled_template.replace(placeholder, value)

            return filled_template

        except Exception as e:
            logger.error(f"Error rellenando template: {e}")
            return None

    def generate_prompt_variations(
        self,
        original_prompt: str,
        techniques: List[PromptTechnique] = None,
        context: Dict[str, Any] = None
    ) -> List[PromptVariation]:
        """Genera variaciones de un prompt usando diferentes técnicas"""
        if techniques is None:
            techniques = list(self.appliers.keys())

        variations = []

        for technique in techniques:
            try:
                varied_prompt = self.apply_technique(original_prompt, technique, context)

                if varied_prompt != original_prompt:
                    variation = PromptVariation(
                        original_prompt=original_prompt,
                        variation_prompt=varied_prompt,
                        technique_applied=technique,
                        variation_type="technique_application",
                        description=self.appliers[technique].get_description()
                    )
                    variations.append(variation)

            except Exception as e:
                logger.error(f"Error generando variación con {technique.value}: {e}")

        return variations

    def analyze_prompt_structure(self, prompt: str) -> Dict[str, Any]:
        """Analiza la estructura de un prompt"""
        analysis = {
            "word_count": len(prompt.split()),
            "sentence_count": len(re.split(r'[.!?]+', prompt)),
            "question_count": prompt.count('?'),
            "instruction_keywords": [],
            "structure_score": 0,
            "clarity_score": 0,
            "specificity_score": 0
        }

        # Palabras clave de instrucción
        instruction_words = [
            'analiza', 'explica', 'describe', 'compara', 'evalúa', 'lista',
            'identifica', 'resume', 'clasifica', 'genera', 'crea', 'diseña'
        ]

        for word in instruction_words:
            if word.lower() in prompt.lower():
                analysis["instruction_keywords"].append(word)

        # Scores básicos (simplificados)
        analysis["structure_score"] = min(len(analysis["instruction_keywords"]) * 20, 100)
        analysis["clarity_score"] = max(0, 100 - analysis["word_count"] // 10)  # Penaliza prompts muy largos
        analysis["specificity_score"] = min(analysis["word_count"] // 5, 100)  # Premia cierta longitud

        return analysis

    def suggest_improvements(self, prompt: str) -> List[str]:
        """Sugiere mejoras para un prompt"""
        analysis = self.analyze_prompt_structure(prompt)
        suggestions = []

        if analysis["word_count"] < 10:
            suggestions.append("Considera añadir más contexto y detalles específicos")

        if analysis["word_count"] > 200:
            suggestions.append("El prompt es muy largo; considera dividirlo en partes más pequeñas")

        if not analysis["instruction_keywords"]:
            suggestions.append("Añade verbos de acción claros (analiza, explica, compara, etc.)")

        if analysis["question_count"] == 0 and analysis["word_count"] > 20:
            suggestions.append("Considera formular preguntas específicas para guiar la respuesta")

        if analysis["structure_score"] < 40:
            suggestions.append("Mejora la estructura usando técnicas como Chain of Thought o Step-by-Step")

        if analysis["specificity_score"] < 30:
            suggestions.append("Añade más detalles específicos sobre lo que esperas en la respuesta")

        return suggestions

    def optimize_prompt(
        self,
        prompt: str,
        target_technique: Optional[PromptTechnique] = None,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Optimiza un prompt automáticamente"""
        original_analysis = self.analyze_prompt_structure(prompt)
        suggestions = self.suggest_improvements(prompt)

        optimized_prompt = prompt

        # Aplicar técnica si se especifica
        if target_technique:
            optimized_prompt = self.apply_technique(prompt, target_technique, context)

        # Si no hay técnica específica, usar la más apropiada
        elif original_analysis["structure_score"] < 50:
            optimized_prompt = self.apply_technique(prompt, PromptTechnique.STEP_BY_STEP, context)

        optimized_analysis = self.analyze_prompt_structure(optimized_prompt)

        return {
            "original_prompt": prompt,
            "optimized_prompt": optimized_prompt,
            "original_analysis": original_analysis,
            "optimized_analysis": optimized_analysis,
            "improvements": suggestions,
            "technique_applied": target_technique.value if target_technique else "auto_selected",
            "improvement_score": (
                sum(optimized_analysis[key] for key in ["structure_score", "clarity_score", "specificity_score"]) -
                sum(original_analysis[key] for key in ["structure_score", "clarity_score", "specificity_score"])
            ) / 3
        }

    def list_available_techniques(self) -> List[Dict[str, str]]:
        """Lista todas las técnicas disponibles"""
        return [
            {
                "name": technique.value,
                "description": applier.get_description()
            }
            for technique, applier in self.appliers.items()
        ]

    def list_available_templates(self) -> List[Dict[str, Any]]:
        """Lista todos los templates disponibles"""
        return [
            {
                "name": template.name,
                "technique": template.technique.value,
                "description": template.description,
                "variables": template.variables,
                "use_cases": template.use_cases,
                "effectiveness_score": template.effectiveness_score
            }
            for template in self.templates.values()
        ]


def get_prompt_toolkit() -> PromptEngineeringToolkit:
    """Obtiene o crea el toolkit para Streamlit"""
    import streamlit as st
    if 'prompt_toolkit' not in st.session_state:
        st.session_state.prompt_toolkit = PromptEngineeringToolkit()
    return st.session_state.prompt_toolkit