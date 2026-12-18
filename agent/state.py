"""
В данном файле описывается структура состояния ИИ-агента.
Состояние используется для хранения и передачи информации
между узлами графа в процессе взаимодействия со студентом.
"""

from typing import TypedDict, Literal


# Намерение студента
Intent = Literal[
    "theory",
    "solution_attempt",
    "hint_request",
    "direct_answer",
    "clarification",
    "other"
]


# Статус решения или отдельного шага
SolutionStatus = Literal[
    "correct",
    "partially_correct",
    "incorrect",
    "insufficient_data"
]


# Статус выполнения отдельного критерия
CriterionStatus = Literal[
    "pending",       # Выполнение ещё не подтверждено
    "in_progress",   # Критерий выполнен частично
    "completed",     # Критерий выполнен
    "incorrect"      # Обнаружена ошибка
]

# Педагогическая стратегия взаимодействия
TeachingStrategy = Literal[
    "encourage",
    "socratic_question",
    "counterexample",
    "theory_reminder",
    "analogous_example",
    "guided_step",
    "clarification",
    "knowledge_check"
]

# Уровени понимания студента
UnderstandingStatus = Literal[
    "confirmed",
    "partial",
    "not_confirmed",
    "insufficient_data"
]

class Criterion(TypedDict):
    """
    Структура отдельного критерия выполнения
    учебного задания.
    """

    id: str
    description: str
    status: CriterionStatus
    evidence: str | None


class AgentState(TypedDict):
    """
    Структура состояния учебной сессии ИИ-агента.
    """

    # Идентификация студента и задания
    student_id: str
    task_id: str
    task_description: str

    # История взаимодействия
    messages: list[dict]
    student_message: str
    agent_response: str

    # Классификация намерения студента
    intent: Intent | None
    intent_confidence: float | None
    intent_reason: str | None

    # Анализ исходного задания
    task_goal: str
    task_requirements: list[str]
    task_constraints: list[str]
    required_knowledge: list[str]
    test_cases: list[str]
    recommendations: list[str]

    # Критерии выполнения задания
    evaluation_criteria: list[Criterion]
    completed_criteria: list[str]
    remaining_criteria: list[str]

    # Анализ решения студента
    current_solution: str
    step_status: SolutionStatus | None
    solution_status: SolutionStatus | None
    solution_confidence: float | None

    # Результаты анализа
    correct_aspects: list[str]
    errors: list[str]
    missing_aspects: list[str]
    knowledge_gaps: list[str]

    # Процесс обучения
    attempts: int
    progress: float
    hint_level: int
    hint_history: list[str]

    # Проверка понимания материала
    understanding_confirmed: bool

    # Педагогическое управление
    teaching_strategy: TeachingStrategy | None

    previous_progress: float
    progress_delta: float

    consecutive_errors: int
    consecutive_no_progress: int

    # Проверка понимания студента

    knowledge_check_question: str | None
    knowledge_check_expected_answer: str | None

    knowledge_check_attempts: int
    knowledge_check_active: bool

    understanding_status: UnderstandingStatus | None
    understanding_confidence: float | None
    understanding_feedback: str | None

    understanding_confirmed: bool

    # Завершение задания

    task_completed: bool


def create_initial_state(
    student_id: str,
    task_id: str,
    task_description: str
) -> AgentState:
    """
    Создаёт начальное состояние учебной сессии.
    """

    return {
        # Идентификация студента и задания
        "student_id": student_id,
        "task_id": task_id,
        "task_description": task_description,

        # История взаимодействия
        "messages": [],
        "student_message": "",
        "agent_response": "",

        # Классификация намерения
        "intent": None,
        "intent_confidence": None,
        "intent_reason": None,

        # Анализ исходного задания
        "task_goal": "",
        "task_requirements": [],
        "task_constraints": [],
        "required_knowledge": [],
        "test_cases": [],
        "recommendations": [],

        # Критерии выполнения
        "evaluation_criteria": [],
        "completed_criteria": [],
        "remaining_criteria": [],

        # Анализ решения
        "current_solution": "",
        "step_status": None,
        "solution_status": None,
        "solution_confidence": None,

        # Результаты анализа
        "correct_aspects": [],
        "errors": [],
        "missing_aspects": [],
        "knowledge_gaps": [],

        # Процесс обучения
        "attempts": 0,
        "progress": 0.0,
        "hint_level": 0,
        "hint_history": [],

        # Проверка понимания
        "understanding_confirmed": False,

        # Педагогическое управление
        "teaching_strategy": None,

        "previous_progress": 0.0,
        "progress_delta": 0.0,

        "consecutive_errors": 0,
        "consecutive_no_progress": 0,


        # Проверка понимания

        "knowledge_check_question": None,
        "knowledge_check_expected_answer": None,

        "knowledge_check_attempts": 0,
        "knowledge_check_active": False,

        "understanding_status": None,
        "understanding_confidence": None,
        "understanding_feedback": None,

        "understanding_confirmed": False,

        # Завершение задания

        "task_completed": False,
    }