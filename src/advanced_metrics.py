"""
Módulo de comparación de resultados con métricas avanzadas
Proporciona análisis detallados para comparar responses de modelos de IA
"""
import re
import json
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass, field
from datetime import datetime
import pandas as pd
import numpy as np
from collections import Counter
import difflib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import textstat
import nltk
from loguru import logger

# Descargar recursos de NLTK si es necesario
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords', quiet=True)

from nltk.corpus import stopwords
from nltk.tokenize import sent_tokenize, word_tokenize


@dataclass
class ResponseMetrics:
    """Métricas calculadas para una respuesta individual"""
    # Métricas básicas
    char_count: int
    word_count: int
    sentence_count: int
    paragraph_count: int
    avg_sentence_length: float
    avg_word_length: float

    # Métricas de legibilidad
    flesch_reading_ease: float
    flesch_kincaid_grade: float
    automated_readability_index: float
    coleman_liau_index: float

    # Métricas de complejidad
    lexical_diversity: float  # Unique words / Total words
    syllable_count: int
    complex_words: int  # Words with 3+ syllables

    # Métricas de estructura
    question_count: int
    exclamation_count: int
    uppercase_words: int
    number_count: int

    # Métricas semánticas
    sentiment_score: Optional[float] = None
    topic_keywords: List[str] = field(default_factory=list)
    named_entities: List[str] = field(default_factory=list)


@dataclass
class ComparisonResult:
    """Resultado de comparación entre dos respuestas"""
    response_a: str
    response_b: str
    model_a: str
    model_b: str

    # Similitudes
    cosine_similarity: float
    jaccard_similarity: float
    levenshtein_similarity: float
    semantic_similarity: float

    # Diferencias
    char_diff: int
    word_diff: int
    sentence_diff: int
    readability_diff: float

    # Análisis detallado
    common_words: List[str]
    unique_words_a: List[str]
    unique_words_b: List[str]
    structural_differences: Dict[str, Any]

    # Evaluación cualitativa
    quality_scores: Dict[str, float]

    timestamp: datetime = field(default_factory=datetime.now)


class AdvancedMetricsAnalyzer:
    """Analizador avanzado de métricas para respuestas de IA"""

    def __init__(self):
        self.stop_words = set(stopwords.words('english') + stopwords.words('spanish'))
        self._setup_logging()

    def _setup_logging(self):
        """Configura el sistema de logging"""
        logger.add(
            "logs/metrics_analysis_{time}.log",
            rotation="1 day",
            retention="30 days",
            level="DEBUG",
            format="{time} | {level} | {message}"
        )

    def calculate_response_metrics(self, text: str) -> ResponseMetrics:
        """Calcula métricas comprehensivas para una respuesta"""
        try:
            # Limpieza básica del texto
            clean_text = self._clean_text(text)

            # Tokenización
            sentences = sent_tokenize(clean_text)
            words = word_tokenize(clean_text.lower())
            words_filtered = [w for w in words if w.isalpha() and w not in self.stop_words]

            # Métricas básicas
            char_count = len(text)
            word_count = len(words_filtered)
            sentence_count = len(sentences)
            paragraph_count = len([p for p in text.split('\n\n') if p.strip()])

            # Métricas promedio
            avg_sentence_length = word_count / sentence_count if sentence_count > 0 else 0
            avg_word_length = sum(len(word) for word in words_filtered) / word_count if word_count > 0 else 0

            # Métricas de legibilidad
            flesch_ease = textstat.flesch_reading_ease(text)
            flesch_grade = textstat.flesch_kincaid_grade(text)
            ari = textstat.automated_readability_index(text)
            coleman_liau = textstat.coleman_liau_index(text)

            # Métricas de complejidad
            unique_words = set(words_filtered)
            lexical_diversity = len(unique_words) / word_count if word_count > 0 else 0
            syllable_count = textstat.syllable_count(text)
            complex_words = len([w for w in words_filtered if textstat.syllable_count(w) >= 3])

            # Métricas de estructura
            question_count = text.count('?')
            exclamation_count = text.count('!')
            uppercase_words = len([w for w in words if w.isupper() and len(w) > 1])
            number_count = len(re.findall(r'\d+', text))

            # Extraer keywords principales
            topic_keywords = self._extract_keywords(text, top_k=10)

            return ResponseMetrics(
                char_count=char_count,
                word_count=word_count,
                sentence_count=sentence_count,
                paragraph_count=paragraph_count,
                avg_sentence_length=avg_sentence_length,
                avg_word_length=avg_word_length,
                flesch_reading_ease=flesch_ease,
                flesch_kincaid_grade=flesch_grade,
                automated_readability_index=ari,
                coleman_liau_index=coleman_liau,
                lexical_diversity=lexical_diversity,
                syllable_count=syllable_count,
                complex_words=complex_words,
                question_count=question_count,
                exclamation_count=exclamation_count,
                uppercase_words=uppercase_words,
                number_count=number_count,
                topic_keywords=topic_keywords
            )

        except Exception as e:
            logger.error(f"Error calculando métricas: {e}")
            # Retornar métricas por defecto en caso de error
            return ResponseMetrics(
                char_count=0, word_count=0, sentence_count=0, paragraph_count=0,
                avg_sentence_length=0, avg_word_length=0, flesch_reading_ease=0,
                flesch_kincaid_grade=0, automated_readability_index=0, coleman_liau_index=0,
                lexical_diversity=0, syllable_count=0, complex_words=0,
                question_count=0, exclamation_count=0, uppercase_words=0, number_count=0
            )

    def compare_responses(
        self,
        response_a: str,
        response_b: str,
        model_a: str = "Model A",
        model_b: str = "Model B"
    ) -> ComparisonResult:
        """Compara dos respuestas de forma comprehensiva"""
        try:
            # Calcular métricas individuales
            metrics_a = self.calculate_response_metrics(response_a)
            metrics_b = self.calculate_response_metrics(response_b)

            # Similitudes
            cosine_sim = self._calculate_cosine_similarity(response_a, response_b)
            jaccard_sim = self._calculate_jaccard_similarity(response_a, response_b)
            levenshtein_sim = self._calculate_levenshtein_similarity(response_a, response_b)
            semantic_sim = self._calculate_semantic_similarity(response_a, response_b)

            # Diferencias absolutas
            char_diff = abs(metrics_a.char_count - metrics_b.char_count)
            word_diff = abs(metrics_a.word_count - metrics_b.word_count)
            sentence_diff = abs(metrics_a.sentence_count - metrics_b.sentence_count)
            readability_diff = abs(metrics_a.flesch_reading_ease - metrics_b.flesch_reading_ease)

            # Análisis de palabras
            words_a = set(word_tokenize(response_a.lower()))
            words_b = set(word_tokenize(response_b.lower()))

            common_words = list(words_a.intersection(words_b))
            unique_words_a = list(words_a - words_b)
            unique_words_b = list(words_b - words_a)

            # Diferencias estructurales
            structural_differences = {
                "readability_difference": {
                    "flesch_ease": metrics_a.flesch_reading_ease - metrics_b.flesch_reading_ease,
                    "flesch_grade": metrics_a.flesch_kincaid_grade - metrics_b.flesch_kincaid_grade,
                    "ari": metrics_a.automated_readability_index - metrics_b.automated_readability_index
                },
                "complexity_difference": {
                    "lexical_diversity": metrics_a.lexical_diversity - metrics_b.lexical_diversity,
                    "avg_sentence_length": metrics_a.avg_sentence_length - metrics_b.avg_sentence_length,
                    "complex_words": metrics_a.complex_words - metrics_b.complex_words
                },
                "structure_difference": {
                    "questions": metrics_a.question_count - metrics_b.question_count,
                    "exclamations": metrics_a.exclamation_count - metrics_b.exclamation_count,
                    "paragraphs": metrics_a.paragraph_count - metrics_b.paragraph_count
                }
            }

            # Scores de calidad
            quality_scores = self._calculate_quality_scores(metrics_a, metrics_b)

            return ComparisonResult(
                response_a=response_a,
                response_b=response_b,
                model_a=model_a,
                model_b=model_b,
                cosine_similarity=cosine_sim,
                jaccard_similarity=jaccard_sim,
                levenshtein_similarity=levenshtein_sim,
                semantic_similarity=semantic_sim,
                char_diff=char_diff,
                word_diff=word_diff,
                sentence_diff=sentence_diff,
                readability_diff=readability_diff,
                common_words=common_words[:20],  # Top 20
                unique_words_a=unique_words_a[:20],
                unique_words_b=unique_words_b[:20],
                structural_differences=structural_differences,
                quality_scores=quality_scores
            )

        except Exception as e:
            logger.error(f"Error comparando respuestas: {e}")
            return ComparisonResult(
                response_a=response_a, response_b=response_b,
                model_a=model_a, model_b=model_b,
                cosine_similarity=0, jaccard_similarity=0,
                levenshtein_similarity=0, semantic_similarity=0,
                char_diff=0, word_diff=0, sentence_diff=0, readability_diff=0,
                common_words=[], unique_words_a=[], unique_words_b=[],
                structural_differences={}, quality_scores={}
            )

    def _clean_text(self, text: str) -> str:
        """Limpia el texto para análisis"""
        # Eliminar caracteres de control y normalizar espacios
        text = re.sub(r'\s+', ' ', text.strip())
        # Eliminar caracteres especiales pero mantener puntuación básica
        text = re.sub(r'[^\w\s\.\!\?\,\;\:]', '', text)
        return text

    def _extract_keywords(self, text: str, top_k: int = 10) -> List[str]:
        """Extrae keywords principales usando TF-IDF"""
        try:
            # Tokenizar y filtrar palabras
            words = word_tokenize(text.lower())
            filtered_words = [w for w in words if w.isalpha() and w not in self.stop_words and len(w) > 2]

            if not filtered_words:
                return []

            # Contar frecuencias
            word_freq = Counter(filtered_words)

            # Retornar las palabras más frecuentes
            return [word for word, freq in word_freq.most_common(top_k)]

        except Exception as e:
            logger.error(f"Error extrayendo keywords: {e}")
            return []

    def _calculate_cosine_similarity(self, text1: str, text2: str) -> float:
        """Calcula similitud coseno entre dos textos"""
        try:
            vectorizer = TfidfVectorizer(stop_words='english')
            tfidf_matrix = vectorizer.fit_transform([text1, text2])
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(similarity)
        except Exception as e:
            logger.error(f"Error calculando similitud coseno: {e}")
            return 0.0

    def _calculate_jaccard_similarity(self, text1: str, text2: str) -> float:
        """Calcula similitud de Jaccard entre dos textos"""
        try:
            words1 = set(word_tokenize(text1.lower()))
            words2 = set(word_tokenize(text2.lower()))

            intersection = words1.intersection(words2)
            union = words1.union(words2)

            return len(intersection) / len(union) if len(union) > 0 else 0.0
        except Exception as e:
            logger.error(f"Error calculando similitud Jaccard: {e}")
            return 0.0

    def _calculate_levenshtein_similarity(self, text1: str, text2: str) -> float:
        """Calcula similitud basada en distancia de Levenshtein"""
        try:
            matcher = difflib.SequenceMatcher(None, text1, text2)
            return matcher.ratio()
        except Exception as e:
            logger.error(f"Error calculando similitud Levenshtein: {e}")
            return 0.0

    def _calculate_semantic_similarity(self, text1: str, text2: str) -> float:
        """Calcula similitud semántica (versión simplificada basada en keywords)"""
        try:
            keywords1 = set(self._extract_keywords(text1))
            keywords2 = set(self._extract_keywords(text2))

            if not keywords1 or not keywords2:
                return 0.0

            intersection = keywords1.intersection(keywords2)
            union = keywords1.union(keywords2)

            return len(intersection) / len(union) if len(union) > 0 else 0.0
        except Exception as e:
            logger.error(f"Error calculando similitud semántica: {e}")
            return 0.0

    def _calculate_quality_scores(
        self,
        metrics_a: ResponseMetrics,
        metrics_b: ResponseMetrics
    ) -> Dict[str, float]:
        """Calcula scores de calidad comparativos"""
        try:
            scores = {}

            # Score de legibilidad (más alto = más legible)
            readability_a = (metrics_a.flesch_reading_ease + (100 - metrics_a.flesch_kincaid_grade)) / 2
            readability_b = (metrics_b.flesch_reading_ease + (100 - metrics_b.flesch_kincaid_grade)) / 2
            scores["readability_advantage"] = readability_a - readability_b

            # Score de diversidad léxica
            scores["lexical_diversity_advantage"] = metrics_a.lexical_diversity - metrics_b.lexical_diversity

            # Score de estructura (balance entre preguntas y exclamaciones)
            structure_a = min(metrics_a.question_count + metrics_a.exclamation_count, 5) / 5
            structure_b = min(metrics_b.question_count + metrics_b.exclamation_count, 5) / 5
            scores["structure_advantage"] = structure_a - structure_b

            # Score de completitud (basado en longitud y estructura)
            completeness_a = min(metrics_a.word_count / 100, 1) * min(metrics_a.sentence_count / 5, 1)
            completeness_b = min(metrics_b.word_count / 100, 1) * min(metrics_b.sentence_count / 5, 1)
            scores["completeness_advantage"] = completeness_a - completeness_b

            return scores

        except Exception as e:
            logger.error(f"Error calculando scores de calidad: {e}")
            return {}

    def analyze_response_quality(self, text: str) -> Dict[str, Any]:
        """Analiza la calidad general de una respuesta"""
        try:
            metrics = self.calculate_response_metrics(text)

            # Normalizar scores (0-100)
            quality_analysis = {
                "readability_score": min(max(metrics.flesch_reading_ease, 0), 100),
                "complexity_score": min(metrics.lexical_diversity * 100, 100),
                "structure_score": min((metrics.sentence_count * 10), 100),
                "length_score": min((metrics.word_count / 10), 100),
                "engagement_score": min((metrics.question_count + metrics.exclamation_count) * 20, 100)
            }

            # Score general
            overall_score = sum(quality_analysis.values()) / len(quality_analysis)
            quality_analysis["overall_score"] = overall_score

            # Categorización
            if overall_score >= 80:
                quality_analysis["quality_level"] = "Excelente"
            elif overall_score >= 60:
                quality_analysis["quality_level"] = "Buena"
            elif overall_score >= 40:
                quality_analysis["quality_level"] = "Regular"
            else:
                quality_analysis["quality_level"] = "Necesita mejora"

            return quality_analysis

        except Exception as e:
            logger.error(f"Error analizando calidad: {e}")
            return {"error": str(e)}

    def generate_improvement_suggestions(self, metrics: ResponseMetrics) -> List[str]:
        """Genera sugerencias de mejora basadas en las métricas"""
        suggestions = []

        try:
            # Sugerencias de legibilidad
            if metrics.flesch_reading_ease < 30:
                suggestions.append("Considera usar oraciones más cortas y palabras más simples para mejorar la legibilidad")

            # Sugerencias de diversidad léxica
            if metrics.lexical_diversity < 0.3:
                suggestions.append("Aumenta la variedad de vocabulario para hacer el texto más interesante")

            # Sugerencias de estructura
            if metrics.avg_sentence_length > 25:
                suggestions.append("Las oraciones son muy largas, considera dividirlas para mejor comprensión")

            if metrics.paragraph_count == 1 and metrics.sentence_count > 5:
                suggestions.append("Divide el contenido en múltiples párrafos para mejor organización")

            # Sugerencias de engagement
            if metrics.question_count == 0 and metrics.word_count > 50:
                suggestions.append("Considera agregar preguntas retóricas para aumentar el engagement")

            # Sugerencias de completitud
            if metrics.word_count < 20:
                suggestions.append("La respuesta podría beneficiarse de más detalle y elaboración")

            return suggestions

        except Exception as e:
            logger.error(f"Error generando sugerencias: {e}")
            return ["Error generando sugerencias"]

    def batch_analyze_responses(
        self,
        responses: List[Dict[str, str]]
    ) -> pd.DataFrame:
        """Analiza múltiples respuestas en lote"""
        try:
            results = []

            for i, response_data in enumerate(responses):
                response_text = response_data.get('response', '')
                model = response_data.get('model', f'Model_{i}')

                metrics = self.calculate_response_metrics(response_text)
                quality = self.analyze_response_quality(response_text)

                result = {
                    'model': model,
                    'char_count': metrics.char_count,
                    'word_count': metrics.word_count,
                    'sentence_count': metrics.sentence_count,
                    'readability_score': quality.get('readability_score', 0),
                    'complexity_score': quality.get('complexity_score', 0),
                    'overall_score': quality.get('overall_score', 0),
                    'quality_level': quality.get('quality_level', 'Unknown'),
                    'lexical_diversity': metrics.lexical_diversity,
                    'avg_sentence_length': metrics.avg_sentence_length
                }

                results.append(result)

            return pd.DataFrame(results)

        except Exception as e:
            logger.error(f"Error en análisis por lotes: {e}")
            return pd.DataFrame()


def get_metrics_analyzer() -> AdvancedMetricsAnalyzer:
    """Obtiene o crea el analizador de métricas para Streamlit"""
    import streamlit as st
    if 'metrics_analyzer' not in st.session_state:
        st.session_state.metrics_analyzer = AdvancedMetricsAnalyzer()
    return st.session_state.metrics_analyzer