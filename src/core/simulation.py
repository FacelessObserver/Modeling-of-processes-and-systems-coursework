from __future__ import annotations

import heapq
from collections import deque
from itertools import count
from random import Random

from models import Computer, Request, Terminal


class Simulation:
    """
    Дискретно-событийная имитационная модель.
    Модельное время изменяется только при наступлении ближайшего события:
    поступления заявки, помещения остатка в специальную очередь или
    начала очередного 50-секундного цикла обслуживания.
    """

    ARRIVAL = "ARRIVAL"
    REQUEUE = "REQUEUE"
    SLOT = "SLOT"

    def __init__(
        self,
        terminals_amount: int = 3,
        simulation_time: int = 36_000,
        terminal_cycle: int = 50,
        processing_speed: int = 10,
        seed: int = 20,
    ) -> None:
        if terminals_amount <= 0:
            raise ValueError("Количество терминалов должно быть положительным")
        if simulation_time <= 0:
            raise ValueError("Время моделирования должно быть положительным")
        if terminal_cycle <= 0:
            raise ValueError("Длительность цикла должна быть положительной")
        if processing_speed <= 0:
            raise ValueError("Скорость обработки должна быть положительной")

        self.terminals_amount = terminals_amount
        self.simulation_time = simulation_time
        self.terminal_cycle = terminal_cycle
        self.processing_speed = processing_speed
        self.seed = seed
        self.history: dict[str, list] = {}

    def run(self) -> dict[str, float | int | list[float] | list[int]]:
        """Выполняет моделирование и возвращает статистические показатели"""
        computer = Computer(processing_speed=self.processing_speed)

        # Для каждого терминала создаются независимые воспроизводимые
        # генераторы случайных чисел: один для интервалов поступления,
        # второй для длин заявок. Фиксированный seed обеспечивает повторяемость
        terminals: list[Terminal] = []
        for terminal_index in range(self.terminals_amount):
            base_seed = self.seed + terminal_index * 10_000
            terminals.append(
                Terminal(
                    terminal_id=terminal_index + 1,
                    simulation_time=self.simulation_time,
                    arrival_rng=Random(base_seed + 1),
                    length_rng=Random(base_seed + 2),
                )
            )

        terminal_queues = [deque() for _ in terminals]
        # Элемент специальной очереди: (заявка, момент постановки в очередь)
        special_queue: deque[tuple[Request, float]] = deque()

        # Календарь событий - min-heap. Формат записи:
        # (время события, приоритет, порядковый номер, тип, терминал, заявка)
        # При одинаковом времени поступления и возвраты в очередь
        # обрабатываются перед запуском следующего цикла ЭВМ
        event_calendar: list[tuple] = []
        event_sequence = count()

        for terminal_index, terminal in enumerate(terminals):
            for request in terminal.requests:
                heapq.heappush(
                    event_calendar,
                    (
                        request.receive_time,
                        0,
                        next(event_sequence),
                        self.ARRIVAL,
                        terminal_index,
                        request,
                    ),
                )

        # Первый цикл начинается в момент t = 0 и выделяется терминалу 1
        heapq.heappush(
            event_calendar,
            (0.0, 1, next(event_sequence), self.SLOT, -1, None),
        )

        # Счетчики и интегральные характеристики
        busy_time = 0.0
        processed_characters = 0.0
        arrived_count = 0
        arrived_characters = 0.0
        max_special_queue = 0
        max_terminal_queues = [0 for _ in terminals]
        special_queue_area = 0.0
        terminal_queue_areas = [0.0 for _ in terminals]
        last_queue_update_time = 0.0
        special_wait_total = 0.0
        special_wait_count = 0
        slot_number = 0

        # Данные для графиков. Временная диаграмма использует только
        # первые 3600 секунд (10% от 10 часов моделирования)
        self.history = {
            "queue_times": [0.0],
            "terminal_queue_lengths": [[0] for _ in terminals],
            "special_queue_lengths": [0],
            "arrival_times": [[] for _ in terminals],
            "service_segments": [],
            "slot_boundaries": [],
            "slot_end_times": [],
            "slot_busy_times": [],
            "slot_capacities": [],
            "cumulative_utilization": [],
        }

        def update_queue_areas(at_time: float) -> None:
            """Добавляет площадь под графиками очередей между событиями"""
            nonlocal special_queue_area, last_queue_update_time
            elapsed = at_time - last_queue_update_time
            if elapsed < 0:
                raise RuntimeError("Нарушена хронология событий")
            if elapsed:
                special_queue_area += len(special_queue) * elapsed
                for index, queue in enumerate(terminal_queues):
                    terminal_queue_areas[index] += len(queue) * elapsed
            last_queue_update_time = at_time

        def record_queue_state(at_time: float) -> None:
            """Фиксирует состояние всех очередей для последующего графика"""
            self.history["queue_times"].append(float(at_time))
            for index, queue in enumerate(terminal_queues):
                self.history["terminal_queue_lengths"][index].append(len(queue))
            self.history["special_queue_lengths"].append(len(special_queue))

        def add_service_segment(
            start: float,
            end: float,
            source: str,
            request: Request | None,
            terminal_number: int | None,
        ) -> None:
            """Сохраняет интервал фактической работы ЭВМ для временной диаграммы"""
            if end <= start:
                return
            self.history["service_segments"].append(
                {
                    "start": float(start),
                    "end": float(end),
                    "source": source,
                    "request_id": request.request_id if request else "",
                    "terminal_number": terminal_number,
                }
            )

        while event_calendar:
            (
                event_time,
                _priority,
                _sequence,
                event_type,
                terminal_index,
                request,
            ) = heapq.heappop(event_calendar)

            if event_time > self.simulation_time:
                break

            update_queue_areas(float(event_time))

            if event_type == self.ARRIVAL:
                if event_time >= self.simulation_time:
                    continue

                terminal_queues[terminal_index].append(request)
                arrived_count += 1
                arrived_characters += request.original_length
                self.history["arrival_times"][terminal_index].append(float(event_time))
                max_terminal_queues[terminal_index] = max(
                    max_terminal_queues[terminal_index],
                    len(terminal_queues[terminal_index]),
                )
                record_queue_state(event_time)
                continue

            if event_type == self.REQUEUE:
                # Задание, не завершенное за выделенные 50 секунд,
                # переносится в общую FIFO-очередь остаточных заданий
                special_queue.append((request, float(event_time)))
                max_special_queue = max(max_special_queue, len(special_queue))
                record_queue_state(event_time)
                continue

            if event_type == self.SLOT:
                if event_time >= self.simulation_time:
                    continue

                slot_start = float(event_time)
                slot_end = min(
                    slot_start + self.terminal_cycle,
                    float(self.simulation_time),
                )
                slot_budget = slot_end - slot_start
                active_terminal = slot_number % self.terminals_amount
                terminal_number = active_terminal + 1
                slot_busy_time = 0.0
                cursor = slot_start

                self.history["slot_boundaries"].append(
                    {
                        "start": slot_start,
                        "end": slot_end,
                        "terminal_number": terminal_number,
                    }
                )

                # В выделенный цикл сначала обслуживается заявка
                # активного терминала. Одновременно в этом цикле берется
                # только одна новая заявка этого терминала
                if terminal_queues[active_terminal]:
                    current_request = terminal_queues[active_terminal].popleft()
                    before_length = current_request.remaining_length
                    used_time = computer.process_request(current_request, slot_budget)
                    processed_characters += before_length - current_request.remaining_length
                    busy_time += used_time
                    slot_busy_time += used_time
                    cursor += used_time
                    add_service_segment(
                        slot_start,
                        cursor,
                        source=f"Терминал {terminal_number}",
                        request=current_request,
                        terminal_number=terminal_number,
                    )

                    # При исходных параметрах длина каждой заявки не меньше
                    # 550 знаков, а квант позволяет обработать 500 знаков
                    # Поэтому остаток непременно переносится в спецочередь
                    if not current_request.is_completed:
                        heapq.heappush(
                            event_calendar,
                            (
                                slot_end,
                                0,
                                next(event_sequence),
                                self.REQUEUE,
                                -1,
                                current_request,
                            ),
                        )

                # Если у активного терминала нет своей заявки,
                # свободный цикл может использоваться для обслуживания
                # остатков из специальной очереди в порядке FIFO
                else:
                    while cursor < slot_end - 1e-9 and special_queue:
                        current_request, entered_at = special_queue.popleft()
                        special_wait_total += cursor - entered_at
                        special_wait_count += 1

                        available_time = slot_end - cursor
                        before_length = current_request.remaining_length
                        used_time = computer.process_request(
                            current_request,
                            available_time,
                        )
                        processed_characters += before_length - current_request.remaining_length
                        busy_time += used_time
                        slot_busy_time += used_time

                        segment_end = cursor + used_time
                        add_service_segment(
                            cursor,
                            segment_end,
                            source="Специальная очередь",
                            request=current_request,
                            terminal_number=terminal_number,
                        )
                        cursor = segment_end

                        # Если остаток по какой-либо причине не поместился
                        # в свободный цикл, он возвращается в конец FIFO
                        if not current_request.is_completed:
                            heapq.heappush(
                                event_calendar,
                                (
                                    slot_end,
                                    0,
                                    next(event_sequence),
                                    self.REQUEUE,
                                    -1,
                                    current_request,
                                ),
                            )
                            break

                # Если после обслуживания остаточных заданий время цикла
                # осталось свободным, отдельно фиксируется простой ЭВМ
                if cursor < slot_end - 1e-9:
                    add_service_segment(
                        cursor,
                        slot_end,
                        source="Простой ЭВМ",
                        request=None,
                        terminal_number=terminal_number,
                    )

                record_queue_state(event_time)
                self.history["slot_end_times"].append(slot_end)
                self.history["slot_busy_times"].append(slot_busy_time)
                self.history["slot_capacities"].append(slot_budget)
                self.history["cumulative_utilization"].append(
                    busy_time / slot_end if slot_end > 0 else 0.0
                )

                slot_number += 1
                # Следующий терминал получает квант через terminal_cycle секунд
                heapq.heappush(
                    event_calendar,
                    (
                        slot_end,
                        1,
                        next(event_sequence),
                        self.SLOT,
                        -1,
                        None,
                    ),
                )

        update_queue_areas(float(self.simulation_time))

        terminal_waiting = sum(len(queue) for queue in terminal_queues)
        special_waiting = len(special_queue)
        outstanding_requests = terminal_waiting + special_waiting
        outstanding_characters = sum(
            request.remaining_length
            for queue in terminal_queues
            for request in queue
        ) + sum(request.remaining_length for request, _ in special_queue)

        return {
            "simulation_time_s": self.simulation_time,
            "arrived_requests": arrived_count,
            "completed_requests": len(computer.completed_requests),
            "requests_waiting_at_terminals": terminal_waiting,
            "requests_in_special_queue": special_waiting,
            "unfinished_requests_total": outstanding_requests,
            "max_special_queue_length": max_special_queue,
            "average_special_queue_length": special_queue_area / self.simulation_time,
            "max_terminal_queue_lengths": max_terminal_queues,
            "average_terminal_queue_lengths": [
                area / self.simulation_time for area in terminal_queue_areas
            ],
            "average_special_queue_wait_s": (
                special_wait_total / special_wait_count if special_wait_count else 0.0
            ),
            "computer_busy_time_s": busy_time,
            "computer_idle_time_s": self.simulation_time - busy_time,
            "computer_utilization": busy_time / self.simulation_time,
            "arrived_characters": arrived_characters,
            "processed_characters": processed_characters,
            "unfinished_characters": outstanding_characters,
            "completed_requests_list": len(computer.completed_requests),
        }
