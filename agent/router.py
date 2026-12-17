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

def route_intent(state: AgentState) -> Route:

    """
    Функция определяет следующий узел графа на основании намерения
    """

    intent = state["intent"]
    confidence = state["intent_confidence"]

    if intent is None or confidence is None:
        return  "request_clarification"

    if confidence < CONFIDENCE_THRESHOLD:
        return  "request_clarification"

    match intent:

        case "theory":
            return "explain_theory"

        case "solution_attempt":
            return "analyze_solution"
        
        case "hint_request":
            return "generate_hint"

        case "direct_answer":
            return "socratic_question"

        case "clarification":
            return "clarify_task"

        case "other":
            return "handle_other"

        case _:
            return "request_clarification"