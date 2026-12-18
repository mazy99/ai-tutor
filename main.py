from agent.state import AgentState, create_initial_state
from agent.nodes import (
    classify_intent,
    analyze_solution,
    analyze_task,
    generate_feedback,
    generate_hint,
    socratic_question,
    explain_theory,
    clarify_task,
    handle_other,
    request_clarification,
    generate_knowledge_check,
    evaluate_understanding,
    complete_task
)
from agent.router import route_intent
from agent.progress import calculate_progress_update
from agent.pedagogy import determine_pedagogy

from openai import APIError

def print_progress(state: AgentState) -> None:
    """
    Отображает текущий прогресс выполнения задания.
    """

    print("\nКритерии выполнения:")

    for criterion in state["evaluation_criteria"]:

        print(
            f"{criterion['id']} | "
            f"{criterion['description']} | "
            f"{criterion['status']}"
        )

        if criterion["evidence"]:
            print(f"    Обоснование: {criterion['evidence']}")

    print(f"\nПрогресс выполнения: {state['progress']}%")

    print(
        "Выполненные критерии:",
        state["completed_criteria"]
    )

    print(
        "Оставшиеся критерии:",
        state["remaining_criteria"]
    )


def main():

    # Инициализация состояния агента
    state = create_initial_state(
        student_id="001",
        task_id="001",
        task_description=(
            "Реализовать поиск максимального элемента "
            "массива без использования max()."
        )
    )

    print(f"Исходное задание: {state['task_description']}")

    # Анализ исходного задания
    state.update(analyze_task(state))

    # Инициализация прогресса
    state.update(
        calculate_progress_update(state["evaluation_criteria"])
    )

    print("\nЦель задания:")
    print(state["task_goal"])

    print("\nТребования:")
    for requirement in state["task_requirements"]:
        print(f"- {requirement}")

    print("\nОграничения:")
    for constraint in state["task_constraints"]:
        print(f"- {constraint}")

    # Отображение критериев и прогресса
    print_progress(state)

    print("\nНеобходимые знания:")
    for knowledge in state["required_knowledge"]:
        print(f"- {knowledge}")

    print("\nТестовые сценарии:")
    for test_case in state["test_cases"]:
        print(f"- {test_case}")

    print("\nРекомендации:")
    for recommendation in state["recommendations"]:
        print(f"- {recommendation}")


    TEST_KNOWLEDGE_CHECK = True

    if TEST_KNOWLEDGE_CHECK:

        for criterion in state["evaluation_criteria"]:

            criterion["status"] = "completed"

        state.update(
            calculate_progress_update(
                state["evaluation_criteria"]
            )
        )

        state["current_solution"] = """
            def find_max(arr):
                if not arr:
                    return None

                maximum = arr[0]

                for element in arr[1:]:
                    if element > maximum:
                        maximum = element

                return maximum
        """

        state["attempts"] = 1

        state.update(
            generate_knowledge_check(state)
        )

        print("\nНаставник:")
        print(state["agent_response"])

        state["messages"].append({
            "role": "assistant",
            "content": state["agent_response"]
        })

    # Основной цикл взаимодействия
    while True:

        user_input = input("\nСтудент: ").strip()

        if user_input.lower() in ("exit", "quit", "выход"):
            break

        if not user_input:
            continue

        # Обновление текущего сообщения
        state["student_message"] = user_input
        state["agent_response"] = ""

        try:

            # Определение режима взаимодействия
            if state["knowledge_check_active"]:

                next_node = "evaluate_understanding"
            else:

                state.update(classify_intent(state))

                next_node = route_intent(state)

            print(f"\nНамерение: {state['intent']}")
            print(f"Следующий узел: {next_node}")

            # Анализ решения студента
            if next_node == "analyze_solution":

            # Анализ решения студента
                state.update(analyze_solution(state))

                # Определение педагогической стратегии
                state.update(determine_pedagogy(state))

                print("\nАнализ решения:")

                print(
                    "Статус текущего шага:",
                    state["step_status"]
                )

                print(
                    "Общий статус решения:",
                    state["solution_status"]
                )

                print("Ошибки:", state["errors"])

                print_progress(state)

                print("\nПедагогические показатели:")

                print(
                    "Изменение прогресса:",
                    state["progress_delta"]
                )

                print(
                    "Последовательных ошибок:",
                    state["consecutive_errors"]
                )

                print(
                    "Попыток без прогресса:",
                    state["consecutive_no_progress"]
                )

                print(
                    "Уровень помощи:",
                    state["hint_level"]
                )

                print(
                    "Стратегия:",
                    state["teaching_strategy"]
                )

                # Формирование ответа наставника
                if state["solution_status"] == "correct":

                    state.update(
                        generate_knowledge_check(state)
                    )

                else:

                    state.update(
                        generate_feedback(state)
                    )


                print(
                    "Предоставлено подсказок:",
                    len(state["hint_history"])
                )
            elif next_node == "generate_hint":

                state.update(generate_hint(state))

                print("\nПедагогические показатели:")
                print("Уровень помощи:", state["hint_level"])
                print("Стратегия:", state["teaching_strategy"])
                print(
                    "Предоставлено подсказок:",
                    len(state["hint_history"])
                )

            elif next_node == "socratic_question":

                state.update(socratic_question(state))

                print("\nОбнаружен запрос готового решения")

                print("Стратегия:", state["teaching_strategy"])
                print("Уровень помощи:", state["hint_level"])

            elif next_node == "explain_theory":

                state.update(explain_theory(state))

            elif next_node == "clarify_task":

                state.update(clarify_task(state))

            elif next_node == "handle_other":

                state.update(handle_other(state))

            elif next_node == "request_clarification":

                state.update(request_clarification(state))

            elif next_node == "evaluate_understanding":

                state.update(
                    evaluate_understanding(state)
                )

                print("\nРезультаты проверки понимания:")

                print(
                    "Статус:",
                    state["understanding_status"]
                )

                print(
                    "Уверенность:",
                    state["understanding_confidence"]
                )

                print(
                    "Количество попыток:",
                    state["knowledge_check_attempts"]
                )

                print(
                    "Понимание подтверждено:",
                    state["understanding_confirmed"]
                )

                if state["understanding_confirmed"]:

                    state.update(
                        complete_task(state)
                    )

            else:

                raise ValueError(
                    f"Неизвестный узел агента: {next_node}"
                )

        except ValueError as error:

            print(f"[ERROR] Ошибка обработки данных: {error}")

        except APIError as error:

            print(f"[ERROR] Ошибка API: {error}")

        # Сохранение сообщения студента
        state["messages"].append({
            "role": "user",
            "content": user_input
        })

        # Сохранение ответа наставника
        if state["agent_response"]:

            state["messages"].append({
                "role": "assistant",
                "content": state["agent_response"]
            })

            print("\nНаставник:")
            print(state["agent_response"])

        print(
            f"\nКоличество сообщений в истории: "
            f"{len(state['messages'])}"
        )
        if state["task_completed"]:
            break


if __name__ == "__main__":
    main()