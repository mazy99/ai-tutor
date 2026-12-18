"""Модуль маршрутизации ИИ-агента"""


from typing import Literal
from agent.state import AgentState

Route = Literal[
    "explain_theory", # Объяснение теоретического материала
    "analyze_solution", # Анализ решения студента
    "generate_hint", # Формирование адаптивной подсказки
    "socratic_question", # 	Формирование наводящего вопроса
    "clarify_task", # Уточнение условий задания
    "handle_other", # 	Обработка остальных сообщений
    "request_clarification" # уточнение запроса
]

CONFIDENCE_THRESHOLD = 0.7 # порог уверенности

def route_intent(state: AgentState) -> str:
    """
    Функция определяет следующий узел агента
    на основании намерения студента.
    """

    intent = state["intent"]
    confidence = state["intent_confidence"]

    if intent is None or confidence is None:
        return "request_clarification"

    if confidence < 0.7:
        return "request_clarification"

    routes = {
        "solution_attempt": "analyze_solution",
        "hint_request": "generate_hint",
        "direct_answer": "socratic_question",
        "theory": "explain_theory",
        "clarification": "clarify_task",
        "other": "handle_other"
    }

    return routes.get(
        intent,
        "request_clarification"
    )