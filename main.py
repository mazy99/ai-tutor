from agent.state import AgentState, create_initial_state
from agent.nodes import classify_intent, analyze_solution, analyze_task, generate_feedback
from agent.router import route_intent
from agent.progress import calculate_progress_update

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

    # Основной цикл взаимодействия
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

            # Классификация намерения
            state.update(classify_intent(state))

            # Определение следующего узла
            next_node = route_intent(state)

            print(f"\nНамерение: {state['intent']}")
            print(f"Следующий узел: {next_node}")

            # Анализ решения студента
            if next_node == "analyze_solution":

                previous_progress = state["progress"]

                state.update(analyze_solution(state))

                print("\nАнализ решения:")

                print(
                    "Статус текущего шага:",
                    state["step_status"]
                )

                print(
                    "Общий статус решения:",
                    state["solution_status"]
                )

                print(
                    "Уверенность анализа:",
                    state["solution_confidence"]
                )

                print("\nАктуальное решение:")
                print(state["current_solution"])

                print(
                    "\nВерные аспекты:",
                    state["correct_aspects"]
                )

                print("Ошибки:", state["errors"])

                print(
                    "Недостающие элементы:",
                    state["missing_aspects"]
                )

                print(
                    "Пробелы в знаниях:",
                    state["knowledge_gaps"]
                )

                print(
                    "Количество попыток:",
                    state["attempts"]
                )

                print_progress(state)

                progress_delta = (
                    state["progress"] - previous_progress
                )

                print(
                    f"Изменение прогресса: "
                    f"{progress_delta:+.2f} п.п."
                )

                # Генерация обратной связи
                state.update(generate_feedback(state))

            else:

                print(
                    f"[DEBUG] Узел {next_node} "
                    "пока не реализован"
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



if __name__ == "__main__":
    main()