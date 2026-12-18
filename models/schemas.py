"""
В данном файле описаны схемы структурированных ответов языковой модели,
а так же выполняется валидация полученных данных
"""

from pydantic import BaseModel, Field, ConfigDict, model_validator, model_validator
from agent.state import (
    Intent,
    SolutionStatus,
    CriterionStatus,
    UnderstandingStatus
)
from typing import Self

class IntentResponse(BaseModel):

    model_config = ConfigDict(extra='forbid')

    intent: Intent = Field(
        description="Намерение студента"
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Уверенность модели в ответе"
    ) 

    reason: str = Field(
        description="Краткое обоснование выбранной категории"
    )
class CriterionAssessment(BaseModel):
    """
    Структура оценки отдельного критерия выполнения учебного задания
    """

    model_config = ConfigDict(extra="forbid")

    criterion_id: str = Field(
        description="Идентификатор критерия"
    )

    status: CriterionStatus = Field(
        description="Текущий статус выполнения критерия"
    )

    evidence: str | None = Field(
        description="Обоснование выставленного статуса"
    )

class SolutionAnalysisResponse(BaseModel):

    model_config = ConfigDict(extra="forbid")

    step_status: SolutionStatus = Field(
        description="Оценка текущего шага студента"
    )

    current_solution: str = Field(
        description=(
            "Актуальное решение студента с учётом "
            "предыдущих попыток и исправлений"
        )
    )

    correct_aspects: list[str] = Field(
        description="Правильные элементы решения"
    )

    errors: list[str] = Field(
        description="Обнаруженные ошибки"
    )

    missing_aspects: list[str] = Field(
        description="Нераскрытые части решения"
    )

    knowledge_gaps: list[str] = Field(
        description="Предполагаемые пробелы в знаниях"
    )

    criteria_assessment: list[CriterionAssessment] = Field(
        min_length=1,
        description="Оценка каждого критерия задания"
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Уверенность модели в оценке решения"
    )

    @model_validator(mode="after")
    def validate_consistency(self) -> Self:
        """
        Проверяет логическую согласованность
        результатов анализа решения.
        """

        has_incorrect_criteria = any(
            criterion.status == "incorrect"
            for criterion in self.criteria_assessment
        )

        if has_incorrect_criteria and not self.errors:
            raise ValueError(
                "Обнаружены критерии со статусом incorrect, "
                "однако список ошибок пуст."
            )

        if self.step_status == "incorrect" and not self.errors:
            raise ValueError(
                "При некорректном шаге необходимо "
                "указать обнаруженные ошибки."
            )

        return self

    @model_validator(mode="after")
    def validate_solution(self):

        if self.step_status == "correct":

            if self.errors:
                raise ValueError("Корректное решение содержит ошибки")

            if self.missing_aspects:
                raise ValueError( "Корректное решение содержит "
                    "недостающие элементы")

            if not self.correct_aspects:
                raise ValueError( "Отсутствуют правильные элементы решения")

        elif self.step_status == "partially_correct":

            if not self.correct_aspects:
                raise ValueError("Отсутствуют правильные элементы решения")

            if not self.errors and not self.missing_aspects:
                raise ValueError("Отсутствуют основания для частичной оценки")

        elif self.step_status == "incorrect":

           if not self.errors:
               raise ValueError("Некорректное решение должно "
                    "содержать описание ошибки")

        elif self.step_status == "insufficient_data":

            if self.errors:
                raise ValueError( "Недостаточно данных для определения "
                    "ошибок и пробелов в знаниях")

        return self


class TaskAnalysisResponse(BaseModel):

    model_config = ConfigDict(extra="forbid")

    goal: str = Field(
        description="Основная цель задания"
    )

    requirements: list[str] = Field(
        description="Обязательное требование задания"
    ) 

    constraints: list[str] = Field(
        description="Ограничения, указанные в условии"
    )

    evaluation_criteria: list[str] = Field(
        description="Критерии успешного выполнения задания"
    )

    required_knowledge: list[str] = Field(
        description="Знания, необходимые для выполнения задания"
    ) 

    test_cases: list[str] = Field(
    description=(
        "Сценарии для проверки корректности решения, "
        "включая граничные случаи"
        )
    )

    recommendations: list[str] = Field(
        description=(
            "Необязательные рекомендации по улучшению решения"
        )
    )

class KnowledgeCheckResponse(BaseModel):
    """
    Структура проверочного вопроса,
    сформированного языковой моделью.
    """

    model_config = ConfigDict(extra="forbid")

    question: str = Field(
        min_length=1,
        description=(
            "Проверочный вопрос, направленный "
            "на выявление понимания решения студентом"
        )
    )

    expected_answer: str = Field(
        min_length=1,
        description=(
            "Эталонное объяснение с основными смысловыми "
            "элементами правильного ответа. "
            "Используется только для внутренней оценки."
        )
    )

class UnderstandingEvaluationResponse(BaseModel):
    """
    Структура оценки понимания студентом
    принципов выполнения задания.
    """

    model_config = ConfigDict(extra="forbid")

    status: UnderstandingStatus = Field(
        description="Статус понимания материала студентом"
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Уверенность модели в оценке понимания"
    )

    correct_aspects: list[str] = Field(
        description="Правильно объяснённые аспекты"
    )

    knowledge_gaps: list[str] = Field(
        description="Выявленные пробелы в понимании"
    )

    feedback: str = Field(
        min_length=1,
        description=(
            "Краткая педагогическая обратная связь "
            "для студента без раскрытия эталонного ответа"
        )
    )

    follow_up_question: str | None = Field(
        description=(
            "Дополнительный вопрос для уточнения понимания. "
            "Если понимание подтверждено, вернуть null."
        )
    )

    @model_validator(mode="after")
    def validate_understanding(self) -> Self:
        """
        Проверяет согласованность оценки понимания.
        """

        if self.status == "confirmed":

            if self.follow_up_question is not None:

                raise ValueError(
                    "При подтверждённом понимании "
                    "дополнительный вопрос не требуется."
                )

            if self.knowledge_gaps:

                raise ValueError(
                    "При подтверждённом понимании "
                    "не должно быть пробелов по проверяемому вопросу."
                )

        elif not (
            self.follow_up_question
            and self.follow_up_question.strip()
        ):

            raise ValueError(
                "Если понимание не подтверждено, "
                "необходимо сформировать дополнительный вопрос."
            )

        return self