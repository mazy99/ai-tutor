"""
Модуль функционирования узлов LLM агента
"""
import json

from agent.state import AgentState, Criterion
from agent.progress import update_criteria, calculate_progress_update
from agent.prompts import INTENT_CLASSIFICATION_PROMPT, SOLUTION_ANALYSIS_PROMPT, TASK_ANALYSIS_PROMPT, FEEDBACK_GENERATION_PROMPT, TEACHING_STRATEGY_PROMPTS

from models.llm import LLMClient
from models.schemas import IntentResponse, SolutionAnalysisResponse, TaskAnalysisResponse

llm = LLMClient()


def classify_intent(state: AgentState) -> dict:

    """
    Функция определения намерения студента на основании текущего сообщения 
    """

    context = build_context(state, history_limit=2)
    response = llm.generate_structured(
        system_prompt=INTENT_CLASSIFICATION_PROMPT,
        user_message=context,
        schema= IntentResponse,
    )


    return {
        "intent": response.intent,
        "intent_confidence": response.confidence,
        "intent_reason": response.reason
    }

def analyze_solution(state: AgentState) -> dict:
    """
    Выполняет анализ предложенного студентом решения
    """

    context =  {
        "task_description": state["task_description"],
        "task_requirements": state["task_requirements"],
        "task_constraints": state["task_constraints"],

        "evaluation_criteria": state["evaluation_criteria"],

        "current_solution": state["current_solution"],

        "conversation_history": state["messages"][-4:],

        "student_message": state["student_message"]
    }
    
    response = llm.generate_structured(
            system_prompt=SOLUTION_ANALYSIS_PROMPT,
            user_message=json.dumps(
                context,
                ensure_ascii=False,
                indent=2
            ),
            schema=SolutionAnalysisResponse,
        )

    updated_criteria = update_criteria(
        state["evaluation_criteria"],
        response.criteria_assessment
    )

    progress_update = calculate_progress_update(
        updated_criteria
    )


    return {
        "step_status": response.step_status,

        "current_solution": response.current_solution,

        "solution_confidence": response.confidence,

        "correct_aspects": response.correct_aspects,
        "errors": response.errors,
        "missing_aspects": response.missing_aspects,
        "knowledge_gaps": response.knowledge_gaps,

        "evaluation_criteria": updated_criteria,

        "attempts": state["attempts"] + 1,

        **progress_update
    }

def build_context(state: AgentState, history_limit: int =4) -> str:

    """
    Функия создающая контекст общения с ИИ агентом
    """

    context = {
        "task_description": state["task_description"],

        "conversation_history": (
            state["messages"][-history_limit:]
            if history_limit > 0 else []
        ),

        "current_student_message": state["student_message"]
    }

    return json.dumps(
        context,
        ensure_ascii=False,
        indent=2
    )


def analyze_task(state: AgentState) -> dict:

    """
    Функция выполняет анализ исходного учебного задания
    """

    response = llm.generate_structured(
        system_prompt=TASK_ANALYSIS_PROMPT,
        user_message=state["task_description"],
        schema=TaskAnalysisResponse,
        use_cache=True,
        cache_namespace="task"
    )

    criteria: list[Criterion] = []

    for index, description in enumerate(response.evaluation_criteria, start=1):

        criterion: Criterion = {
            "id": f"C{index}",
            "description": description,
            "status": "pending",
            "evidence": None
        }

        criteria.append(criterion)

    return {
        "task_goal": response.goal,
        "task_requirements": response.requirements,
        "task_constraints": response.constraints,
        "evaluation_criteria": criteria,
        "required_knowledge": response.required_knowledge,
        "test_cases": response.test_cases,
        "recommendations": response.recommendations,

        "completed_criteria": [],

        "remaining_criteria": [
            criterion["id"] for criterion in criteria
        ],

        "progress": 0.0
    }

def generate_feedback(state: AgentState) -> dict:
    """
    Формирует педагогическую обратную связь
    в соответствии с выбранной стратегией.
    """

    strategy = state["teaching_strategy"]

    if strategy is None:
        raise ValueError(
            "Педагогическая стратегия не определена"
        )

    # Получение выбранной инструкции
    strategy_prompt = TEACHING_STRATEGY_PROMPTS[strategy]

    # Динамическое формирование системного промпта
    system_prompt = (
        f"{FEEDBACK_GENERATION_PROMPT}\n\n"
        f"ВЫБРАННАЯ СТРАТЕГИЯ:\n"
        f"{strategy_prompt}"
    )

    # Формирование контекста
    context = {
        "task_description": state["task_description"],
        "task_constraints": state["task_constraints"],

        "student_message": state["student_message"],
        "current_solution": state["current_solution"],

        "step_status": state["step_status"],
        "solution_status": state["solution_status"],

        "correct_aspects": state["correct_aspects"],
        "errors": state["errors"],
        "missing_aspects": state["missing_aspects"],
        "knowledge_gaps": state["knowledge_gaps"],

        "progress": state["progress"],
        "progress_delta": state["progress_delta"],

        "hint_level": state["hint_level"],
        "hint_history": state["hint_history"][-5:],

        "conversation_history": state["messages"][-6:]
    }

    # Генерация ответа
    response = llm.generate(
        system_prompt=system_prompt,
        user_message=json.dumps(
            context,
            ensure_ascii=False
        )
    )

    result = {
        "agent_response": response
    }

    # Сохранение предоставленных подсказок
    if strategy in (
        "socratic_question",
        "counterexample",
        "theory_reminder",
        "analogous_example",
        "guided_step"
    ):

        result["hint_history"] = [
            *state["hint_history"],
            response
        ]

    return result