from __future__ import annotations

from random import Random

from .request import Request


class Terminal:
    """Источник заявок одного терминала.

    Интервалы между поступлениями генерируются целыми значениями
    равномерного распределения [110, 190] с. Длина каждой заявки
    генерируется независимо в пределах [550, 650] знаков.
    """

    def __init__(
        self,
        terminal_id: int,
        simulation_time: int,
        arrival_rng: Random,
        length_rng: Random,
        arrival_min: int = 110,
        arrival_max: int = 190,
        request_min: int = 550,
        request_max: int = 650,
    ) -> None:
        if simulation_time <= 0:
            raise ValueError("Время моделирования должно быть положительным")
        if arrival_min <= 0 or arrival_max < arrival_min:
            raise ValueError("Некорректные границы интервала поступления")
        if request_min <= 0 or request_max < request_min:
            raise ValueError("Некорректные границы длины заявки")

        self.terminal_id = terminal_id
        self.requests: list[Request] = []
        self._create_requests(
            simulation_time,
            arrival_rng,
            length_rng,
            arrival_min,
            arrival_max,
            request_min,
            request_max,
        )

    def _create_requests(
        self,
        simulation_time: int,
        arrival_rng: Random,
        length_rng: Random,
        arrival_min: int,
        arrival_max: int,
        request_min: int,
        request_max: int,
    ) -> None:
        """Формирует поток заявок до конца заданного интервала моделирования"""
        receive_time = 0
        request_number = 0

        while True:
            receive_time += arrival_rng.randint(arrival_min, arrival_max)
            if receive_time >= simulation_time:
                break

            request_number += 1
            request = Request(
                request_id=f"T{self.terminal_id}-{request_number}",
                receive_time=receive_time,
                length=length_rng.randint(request_min, request_max),
            )
            self.requests.append(request)
