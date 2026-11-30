from __future__ import annotations

from pathlib import Path


def _get_plt():
    try:
        import matplotlib.pyplot as plt
    except ImportError as error:
        raise RuntimeError(
            "Для построения графиков установите зависимости: pip install -r requirements.txt"
        ) from error
    return plt


def plot_results(
    history: dict[str, list],
    output_dir: str | Path = "results",
    simulation_time: int = 36_000,
) -> list[Path]:
    """Строит динамику очередей, загрузку ЭВМ и временную диаграмму 10% модели"""
    plt = _get_plt()
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    saved_files: list[Path] = []

    queue_time_hours = [time / 3600 for time in history["queue_times"]]
    figure, (special_axis, terminal_axis) = plt.subplots(
        2,
        1,
        figsize=(13, 9),
        sharex=True,
        gridspec_kw={"height_ratios": [2, 1]},
    )
    special_axis.step(
        queue_time_hours,
        history["special_queue_lengths"],
        where="post",
        linewidth=1.8,
        label="Специальная очередь",
    )
    special_axis.set_title("Динамика специальной очереди остаточных заданий")
    special_axis.set_ylabel("Количество заявок")
    special_axis.set_ylim(bottom=0)
    special_axis.grid(True, alpha=0.3)
    special_axis.legend()

    for index, queue_lengths in enumerate(history["terminal_queue_lengths"], start=1):
        terminal_axis.step(
            queue_time_hours,
            queue_lengths,
            where="post",
            linewidth=1.2,
            label=f"Терминал {index}",
        )
    terminal_axis.set_title("Динамика очередей терминалов")
    terminal_axis.set_xlabel("Модельное время, ч")
    terminal_axis.set_ylabel("Количество заявок")
    terminal_axis.set_xlim(0, simulation_time / 3600)
    terminal_axis.set_ylim(bottom=0)
    terminal_axis.grid(True, alpha=0.3)
    terminal_axis.legend()
    figure.tight_layout()
    path = output_path / "queue_dynamics.png"
    figure.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(figure)
    saved_files.append(path)

    capacities = history["slot_capacities"]
    busy_times = history["slot_busy_times"]
    slot_times = [time / 3600 for time in history["slot_end_times"]]
    cycle_load = [
        (busy / capacity * 100.0) if capacity > 0 else 0.0
        for busy, capacity in zip(busy_times, capacities)
    ]
    cumulative_load = [value * 100.0 for value in history["cumulative_utilization"]]

    figure, axis = plt.subplots(figsize=(13, 6))
    axis.plot(slot_times, cycle_load, linewidth=0.9, alpha=0.65, label="Загрузка в цикле")
    axis.plot(
        slot_times,
        cumulative_load,
        linewidth=2.0,
        label="Накопительная загрузка ЭВМ",
    )
    axis.axhline(100, linestyle="--", linewidth=1, label="Предельная загрузка - 100%")
    axis.set_title("Загрузка ЭВМ во времени")
    axis.set_xlabel("Модельное время, ч")
    axis.set_ylabel("Загрузка, %")
    axis.set_xlim(0, simulation_time / 3600)
    axis.set_ylim(0, 105)
    axis.grid(True, alpha=0.3)
    axis.legend()
    figure.tight_layout()
    path = output_path / "computer_utilization.png"
    figure.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(figure)
    saved_files.append(path)

    diagram_duration = simulation_time * 0.10
    figure, axis = plt.subplots(figsize=(15, 5.8))
    lane_y = {
        "Терминал 1": 3,
        "Терминал 2": 2,
        "Терминал 3": 1,
        "Специальная очередь": 0,
        "Простой ЭВМ": -1,
    }
    lane_labels = ["Терминал 1", "Терминал 2", "Терминал 3", "Специальная очередь", "Простой ЭВМ"]
    source_colors = {
        "Терминал 1": "#4C78A8",
        "Терминал 2": "#F58518",
        "Терминал 3": "#54A24B",
        "Специальная очередь": "#B279A2",
        "Простой ЭВМ": "#BAB0AC",
    }

    for segment in history["service_segments"]:
        start = segment["start"]
        end = min(segment["end"], diagram_duration)
        if start >= diagram_duration or end <= start:
            continue
        source = segment["source"]
        y = lane_y[source]
        axis.barh(
            y,
            end - start,
            left=start,
            height=0.58,
            color=source_colors[source],
            edgecolor="black",
            linewidth=0.25,
        )

    boundary = 0
    while boundary <= diagram_duration:
        axis.axvline(boundary, color="#555555", linewidth=0.35, alpha=0.35)
        boundary += 50

    arrival_markers = [3.38, 2.38, 1.38]
    for index, arrival_times in enumerate(history["arrival_times"]):
        visible = [time for time in arrival_times if time <= diagram_duration]
        axis.scatter(
            visible,
            [arrival_markers[index]] * len(visible),
            marker="v",
            s=18,
            color=source_colors[f"Терминал {index + 1}"],
            label=f"Поступления: терминал {index + 1}",
            zorder=5,
        )

    axis.set_yticks([3, 2, 1, 0, -1], lane_labels)
    axis.set_xlim(0, diagram_duration)
    axis.set_ylim(-1.5, 3.8)
    axis.set_xlabel("Модельное время, с")
    axis.set_title("Временная диаграмма работы ЭВМ (первые 3600 с = 10% моделирования)")
    axis.grid(axis="x", alpha=0.2)
    axis.legend(loc="upper right", ncol=3, fontsize=8)
    figure.tight_layout()
    path = output_path / "time_diagram_10_percent.png"
    figure.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(figure)
    saved_files.append(path)

    return saved_files
