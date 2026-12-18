"""
Модуль отвечающий за педагогическое управление ИИ агентом. Определяет динамику выполенния задания, уровень необходимой помощи и стратегию по взаимодействию со студентом
"""

from agent.state import AgentState, TeachingStrategy


MAX_HINT_LEVEL = 5
MIN_HINT_LEVEL = 0

def update_learning_metrics( state: AgentState) -> dict:
    """
    Метод обновляет показатели динамики обучения
    после анализа очередной попытки студента.
    """

    progress = state["progress"]
    previous_progress = state["previous_progress"]

    step_status = state["step_status"]

    consecutive_errors = state["consecutive_errors"]

    consecutive_no_progress = state[
        "consecutive_no_progress"
    ]

    # Изменение прогресса
    progress_delta = round(
        progress - previous_progress,
        2
    )

    # Подсчёт последовательных ошибок
    if step_status == "incorrect":

        consecutive_errors += 1

    elif step_status == "partially_correct":

        if state["errors"]:
            consecutive_errors += 1
        else:
            consecutive_errors = 0

    elif step_status == "correct":

        consecutive_errors = 0

    # Подсчёт попыток без роста прогресса
    if progress_delta > 0:

        consecutive_no_progress = 0

    elif step_status in (
        "incorrect",
        "partially_correct"
    ):

        consecutive_no_progress += 1

    elif step_status == "correct":

        consecutive_no_progress = 0

    return {
        "previous_progress": progress,
        "progress_delta": progress_delta,

        "consecutive_errors": consecutive_errors,

        "consecutive_no_progress": (
            consecutive_no_progress
        )
    }


def determine_hint_level( state: AgentState) -> int:
    """
    Метод определяет необходимый уровень помощи
    на основании динамики обучения.
    """

    hint_level = state["hint_level"]

    errors = state["consecutive_errors"]

    no_progress = state["consecutive_no_progress"]

    step_status = state["step_status"]

    # Задание выполнено
    if state["solution_status"] == "correct":
        return MIN_HINT_LEVEL

    # Правильный самостоятельный шаг
    if step_status == "correct":

        return max(
            MIN_HINT_LEVEL,
            hint_level - 1
        )

    # Недостаточно информации для оценки
    if step_status in (None, "insufficient_data"):
        return hint_level

    # Определение степени затруднения
    difficulty = max(errors, no_progress)

    # Первая ошибка или незавершённое действие
    if difficulty <= 1:
        target_level = 1

    elif difficulty == 2:
        target_level = 2

    elif difficulty == 3:
        target_level = 3

    elif difficulty == 4:
        target_level = 4

    else:
        target_level = 5

    return min(target_level, MAX_HINT_LEVEL)


def select_teaching_strategy( state: AgentState) -> TeachingStrategy:
    """
    Метод выбирает педагогическую стратегию
    взаимодействия со студентом.
    """

    step_status = state["step_status"]
    solution_status = state["solution_status"]
    hint_level = state["hint_level"]

    # Проверка понимания завершённого решения
    if solution_status == "correct":
        return "knowledge_check"

    # Запрос дополнительной информации
    if step_status in (None, "insufficient_data"):
        return "clarification"

    # Подтверждение правильного действия
    if step_status == "correct":
        return "encourage"

    # Выбор стратегии помощи
    strategies: dict[int, TeachingStrategy] = {
        0: "socratic_question",
        1: "socratic_question",
        2: "counterexample",
        3: "theory_reminder",
        4: "analogous_example",
        5: "guided_step"
    }

    return strategies.get(
        hint_level,
        "socratic_question"
    )

def determine_pedagogy( state: AgentState) -> dict:
    """
    Метод формирует обновление педагогического
    состояния агента.
    """

    # Создание поверхностной копии состояния
    updated_state = state.copy()

    # Обновление показателей обучения
    metrics = update_learning_metrics(state)

    updated_state.update(metrics)

    # Определение уровня помощи
    hint_level = determine_hint_level(
        updated_state
    )

    updated_state["hint_level"] = hint_level

    # Выбор педагогической стратегии
    strategy = select_teaching_strategy(
        updated_state
    )

    return {
        **metrics,
        "hint_level": hint_level,
        "teaching_strategy": strategy
    }


def determine_hint_strategy( hint_level: int) -> TeachingStrategy:
    """
    Функция определяет стратегию предоставления подсказки
    в зависимости от уровня необходимой помощи.
    """

    strategies: dict[int, TeachingStrategy] = {
        1: "socratic_question",
        2: "counterexample",
        3: "theory_reminder",
        4: "analogous_example",
        5: "guided_step"
    }

    return strategies[max(1, min(hint_level, 5))]