"""
Модуль функционирования узлов LLM агента
"""
import json

from agent.state import AgentState, Criterion
from agent.progress import update_criteria, calculate_progress_update
from agent.prompts import (
    INTENT_CLASSIFICATION_PROMPT,
    SOLUTION_ANALYSIS_PROMPT,
    TASK_ANALYSIS_PROMPT,
    FEEDBACK_GENERATION_PROMPT,
    TEACHING_STRATEGY_PROMPTS,
    HINT_GENERATION_PROMPT,
    SOCRATIC_QUESTION_PROMPT,
    THEORY_EXPLANATION_PROMPT,
    TASK_CLARIFICATION_PROMPT,
    OTHER_MESSAGE_PROMPT,
    KNOWLEDGE_CHECK_PROMPT,
    UNDERSTANDING_EVALUATION_PROMPT
)
from agent.pedagogy import determine_hint_strategy
from models.llm import LLMClient
from models.schemas import (
    IntentResponse, 
    SolutionAnalysisResponse, 
    TaskAnalysisResponse, 
    KnowledgeCheckResponse,
    UnderstandingEvaluationResponse)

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


def _build_hint_context(state: AgentState,  hint_level: int | None = None) -> str:
    """
    Функиця формирует контекст для предоставления
    педагогической помощи студенту.
    """

    context = {
        "task_description": state["task_description"],
        "task_goal": state["task_goal"],
        "task_constraints": state["task_constraints"],

        "student_message": state["student_message"],
        "current_solution": state["current_solution"],

        "errors": state["errors"],
        "knowledge_gaps": state["knowledge_gaps"],

        "progress": state["progress"],
        "attempts": state["attempts"],

        "hint_history": state["hint_history"][-5:],
        "hint_level": ( hint_level if hint_level is not None else state["hint_level"]),

        "messages": state["messages"][-6:]
    }

    return json.dumps(
        context,
        ensure_ascii=False
    )

def generate_hint(state: AgentState) -> dict:
    """
    Функцтя генерирует адаптивную подсказку
    по непосредственному запросу студента.
    """

    hint_level = min(
        state["hint_level"] + 1,
        5
    )

    strategy = determine_hint_strategy(hint_level)

    system_prompt = (
        HINT_GENERATION_PROMPT
        + "\n\n"
        + TEACHING_STRATEGY_PROMPTS[strategy]
    )

    response = llm.generate(
        system_prompt=system_prompt,
        user_message=_build_hint_context(state, hint_level=hint_level)
    )

    return {
        "agent_response": response,
        "hint_level": hint_level,
        "teaching_strategy": strategy,
        "hint_history": [
            *state["hint_history"],
            response
        ]
    }


def socratic_question(state: AgentState) -> dict:
    """
    Функция обрабатывает запрос готового решения,
    направляя студента к самостоятельной работе.
    """

    response = llm.generate(
        system_prompt=SOCRATIC_QUESTION_PROMPT,
        user_message=_build_hint_context(state)
    )

    return {
        "agent_response": response,
        "teaching_strategy": "socratic_question",
        "hint_history": [
            *state["hint_history"],
            response
        ]
    }

def explain_theory(state: AgentState) -> dict:
    """
    Функция объясняет теоретический материал
    с учётом текущего задания и знаний студента.
    """

    context = {
        "task_description": state["task_description"],
        "student_message": state["student_message"],

        "current_solution": state["current_solution"],

        "required_knowledge": state["required_knowledge"],
        "knowledge_gaps": state["knowledge_gaps"],

        "conversation_history": state["messages"][-4:]
    }

    response = llm.generate(
        system_prompt=THEORY_EXPLANATION_PROMPT,
        user_message=json.dumps(
            context,
            ensure_ascii=False
        )
    )

    return {
        "agent_response": response
    }

def clarify_task(state: AgentState) -> dict:
    """
    Функция разъясняет условия и ограничения задания.
    """

    context = {
        "task_description": state["task_description"],

        "student_message": state["student_message"],

        "conversation_history": state["messages"][-4:]
    }

    response = llm.generate(
        system_prompt=TASK_CLARIFICATION_PROMPT,
        user_message=json.dumps(
            context,
            ensure_ascii=False
        )
    )

    return {
        "agent_response": response
    }


def handle_other(state: AgentState) -> dict:
    """
    Функция обрабатывает прочие сообщения студента.
    """

    response = llm.generate(
        system_prompt=OTHER_MESSAGE_PROMPT,
        user_message=build_context(
            state,
            history_limit=2
        )
    )

    return {
        "agent_response": response
    }

def request_clarification(state: AgentState) -> dict:
    """
    Функция запрашивает уточнение при недостаточной
    уверенности классификатора намерений.
    """

    return {
        "agent_response": (
            "Уточни, пожалуйста, что именно вызывает "
            "затруднение. Тебе необходимо объяснить "
            "теоретический материал, дать подсказку "
            "или проверить твоё решение?"
        )
    }

def generate_knowledge_check(state: AgentState) -> dict:
    """
    Функция формирует проверочный вопрос после успешного
    выполнения учебного задания.
    """

    context = {
        "task_description": state["task_description"],
        "task_goal": state["task_goal"],

        "current_solution": state["current_solution"],

        "evaluation_criteria": state["evaluation_criteria"],
        "knowledge_gaps": state["knowledge_gaps"],

        "previous_question": state["knowledge_check_question"],

        "conversation_history": state["messages"][-6:]
    }

    response = llm.generate_structured(
        system_prompt=KNOWLEDGE_CHECK_PROMPT,
        user_message=json.dumps(
            context,
            ensure_ascii=False
        ),
        schema=KnowledgeCheckResponse
    )

    return {
        "knowledge_check_question": response.question,
        "knowledge_check_expected_answer": response.expected_answer,

        "knowledge_check_active": True,
        "knowledge_check_attempts": 0,

        "understanding_confirmed": False,
        "understanding_status": None,
        "understanding_confidence": None,
        "understanding_feedback": None,

        "teaching_strategy": "knowledge_check",

        "task_completed": False,

        "agent_response": (
            "Решение соответствует критериям задания. "
            "Давай проверим, насколько хорошо ты "
            "понимаешь принцип его работы.\n\n"
            f"{response.question}"
        )
    }


def evaluate_understanding(state: AgentState) -> dict:
    """
    Функция оценивает ответ студента на проверочный вопрос.
    """

    if not state["knowledge_check_active"]:
        raise ValueError(
            "Проверка понимания не активна"
        )

    if not state["knowledge_check_question"]:
        raise ValueError(
            "Отсутствует проверочный вопрос"
        )

    context = {
        "task_description": state["task_description"],
        "current_solution": state["current_solution"],

        "question": state["knowledge_check_question"],

        "expected_answer": (
            state["knowledge_check_expected_answer"]
        ),

        "student_answer": state["student_message"],

        "previous_attempts": (
            state["knowledge_check_attempts"]
        ),

        "conversation_history": state["messages"][-6:]
    }

    response = llm.generate_structured(
        system_prompt=UNDERSTANDING_EVALUATION_PROMPT,
        user_message=json.dumps(
            context,
            ensure_ascii=False
        ),
        schema=UnderstandingEvaluationResponse
    )

    confirmed = response.status == "confirmed"

    agent_response = response.feedback

    if response.follow_up_question:
        agent_response += (
            "\n\n"
            + response.follow_up_question
        )

    return {
        "understanding_status": response.status,
        "understanding_confidence": response.confidence,
        "understanding_feedback": response.feedback,

        "understanding_confirmed": confirmed,

        "knowledge_check_active": not confirmed,

        "knowledge_check_attempts": (
            state["knowledge_check_attempts"] + 1
        ),

        "knowledge_check_question": (
            response.follow_up_question
            or state["knowledge_check_question"]
        ),

        "knowledge_gaps": response.knowledge_gaps,

        "agent_response": agent_response
    }

def complete_task(state: AgentState) -> dict:
    """
    Фунция завершает учебное задание после подтверждения
    правильности решения и понимания студента.
    """

    if state["solution_status"] != "correct":
        raise ValueError(
            "Решение ещё не прошло проверку"
        )

    if not state["understanding_confirmed"]:
        raise ValueError(
            "Понимание материала не подтверждено"
        )

    summary = (
        "\n\nЗадание успешно завершено!\n\n"
        f"Прогресс выполнения: {state['progress']}%\n"
        f"Количество попыток решения: {state['attempts']}\n"
        f"Количество подсказок: {len(state['hint_history'])}\n"
        f"Попыток проверки понимания: "
        f"{state['knowledge_check_attempts']}\n"
        "Понимание материала подтверждено."
    )

    return {
        "task_completed": True,
        "knowledge_check_active": False,

        "agent_response": (
            state["agent_response"] + summary
        )
    }