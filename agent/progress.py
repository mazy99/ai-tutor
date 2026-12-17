"""
Модуль управления прогрессом выполнения задания
"""

from agent.state import Criterion, SolutionStatus
from models.schemas import CriterionAssessment

def calculate_progress(criteria: list[Criterion]) -> float:

    if not criteria:
        return 0.0

    completed = sum(1 for criterion in criteria if criterion["status"] == "completed")

    return round(completed / len(criteria) * 100, 2)

def get_completed_criteria(criteria: list[Criterion]) -> list[str]:


    return [
        criterion["id"]
        for criterion in criteria
        if criterion["status"] == "completed"
    ]

def get_remaining_criteria(criteria: list[Criterion]) -> list[str]:

    return[ criterion["id"] for  criterion in criteria if criterion["status"] != "completed" ]

def determine_solution_status(criteria: list[Criterion]) -> SolutionStatus:

    if not criteria:
        return "insufficient_data"

    statuses = [criterion["status"] for criterion in criteria]

    if all(status=="completed" for status in statuses):
        return "correct"

    if "completed" in statuses or "in_progress" in statuses:
        return "partially_correct"

    if "incorrect" in statuses:
        return "incorrect"

    return "insufficient_data"


def calculate_progress_update(criteria: list[Criterion]) -> dict:

    return {
        "progress": calculate_progress(criteria),

        "completed_criteria": get_completed_criteria(criteria),

        "remaining_criteria": get_remaining_criteria(criteria),

        "solution_status": determine_solution_status(criteria)
    }


def validate_criteria(criteria: list[Criterion], assessments) -> None:
    """
    Проверяет соответствует ли критерий задания оценкам от LLM
    """

    expected_ids = {
        criterion["id"] for criterion in criteria
    }

    received_ids = {
        assessment.criterion_id for assessment in assessments
    }

    if len(received_ids) != len(set(received_ids)):
        raise ValueError("Обнаружены дублирующиеся идентификаторы критериев")

    unknown_ids = set(received_ids) - expected_ids

    if unknown_ids:
        raise ValueError(f"Неизвестные критерии: {unknown_ids}")

    missing_ids = expected_ids - set(received_ids)

    if missing_ids:
        raise ValueError(f"Отсутствуют критерии: {missing_ids}")

    for assessment in assessments:

        if assessment.status != "pending":
            if not(assessment.evidence or "").strip():
                raise ValueError( f"Отсутствует обоснование "
                    f"критерия {assessment.criterion_id}")

def update_criteria(criteria: list[Criterion], assessments: list[CriterionAssessment]) -> list[Criterion]:
    """Функция обновления статуса критериев на основании результатов анализа решения студента"""

    validate_criteria(criteria, assessments)

    assessments_map = {
        assessment.criterion_id: assessment for assessment in assessments
    }

    update_criteria: list[Criterion] = []

    for criterion in criteria:

        assessment = assessments_map[criterion["id"]]

        update_criterion: Criterion = {
            "id": criterion["id"],
            "description": criterion["description"],
            "status": assessment.status,
            "evidence": assessment.evidence
        }

        update_criteria.append(update_criterion)

    return update_criteria



if __name__ == "__main__":

    criteria: list[Criterion] = [
        {
            "id": "C0",
            "description": "Представлен программный код",
            "status": "pending",
            "evidence": None
        },
        {
            "id": "C1",
            "description": "Корректность алгоритма",
            "status": "pending",
            "evidence": None
        },
        {
            "id": "C2",
            "description": "Соблюдены ограничения",
            "status": "pending",
            "evidence": None
        }
    ]

    # Имитация ответа языковой модели
    assessments = [
        CriterionAssessment(
            criterion_id="C0",
            status="completed",
            evidence="Студент предоставил программный код"
        ),

        CriterionAssessment(
            criterion_id="C1",
            status="incorrect",
            evidence="Максимум инициализирован нулём"
        ),

        CriterionAssessment(
            criterion_id="C2",
            status="completed",
            evidence="Функция max() не используется"
        )
    ]

    updated_criteria = update_criteria(
        criteria,
        assessments
    )

    print("Обновлённые критерии:")

    for criterion in updated_criteria:
        print(criterion)

    result = calculate_progress_update(updated_criteria)

    print("\nРезультаты расчёта:")

    for key, value in result.items():
        print(f"{key}: {value}")

    assert result["progress"] == 66.67
    assert result["solution_status"] == "partially_correct"
    assert result["completed_criteria"] == ["C0", "C2"]
    assert result["remaining_criteria"] == ["C1"]

    print("\nТест успешно пройден")