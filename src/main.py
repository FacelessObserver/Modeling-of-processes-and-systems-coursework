from pathlib import Path

from core import Simulation
from core.visualization import plot_results


if __name__ == "__main__":
    simulation = Simulation(seed=20)
    results = simulation.run()

    print("\nРезультаты моделирования\n")

    labels = {
        "simulation_time_s": "Время моделирования, с",
        "arrived_requests": "Поступило заявок",
        "completed_requests": "Полностью обработано заявок",
        "requests_waiting_at_terminals": "Заявок в очередях терминалов на конец моделирования",
        "requests_in_special_queue": "Заявок в специальной очереди на конец моделирования",
        "unfinished_requests_total": "Всего незавершенных заявок",
        "max_special_queue_length": "Максимальная длина специальной очереди",
        "average_special_queue_length": "Средняя длина специальной очереди",
        "average_terminal_queue_lengths": "Средние длины очередей терминалов",
        "max_terminal_queue_lengths": "Максимальные длины очередей терминалов",
        "average_special_queue_wait_s": "Среднее ожидание остатка до извлечения из Н0 (за эпизод), с",
        "computer_busy_time_s": "Время занятости ЭВМ, с",
        "computer_idle_time_s": "Время простоя ЭВМ, с",
        "computer_utilization": "Коэффициент загрузки ЭВМ",
        "arrived_characters": "Всего поступило знаков",
        "processed_characters": "Обработано знаков",
        "unfinished_characters": "Осталось необработанных знаков",
    }

    for key, label in labels.items():
        value = results[key]
        if key == "computer_utilization":
            print(f"{label}: {value:.2%}")
        elif isinstance(value, float):
            print(f"{label}: {value:.2f}")
        else:
            print(f"{label}: {value}")

    output_dir = Path(__file__).resolve().parent.parent / "results"
    graph_files = plot_results(
        simulation.history,
        output_dir=output_dir,
        simulation_time=simulation.simulation_time,
    )
