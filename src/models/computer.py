from __future__ import annotations

from .request import Request


class Computer:
    """Единственный процессор (ЭВМ) моделируемой системы"""

    def __init__(self, processing_speed: int = 10) -> None:
        if processing_speed <= 0:
            raise ValueError("Скорость обработки должна быть положительной")
        self.processing_speed = processing_speed
        self.completed_requests: list[Request] = []

    def process_request(self, request: Request, available_time: float) -> float:
        """Обрабатывает заявку в пределах доступного процессорного времени

        За available_time секунд ЭВМ может обработать не более
        processing_speed * available_time знаков. Остаток сохраняется
        в заявке и затем возвращается в специальную очередь.

        Возвращает фактически затраченное процессорное время.
        """
        if available_time < 0:
            raise ValueError("Доступное время не может быть отрицательным")

        capacity = self.processing_speed * available_time
        processed_characters = min(request.remaining_length, capacity)
        request.remaining_length -= processed_characters
        used_time = processed_characters / self.processing_speed

        if request.is_completed:
            request.remaining_length = 0.0
            self.completed_requests.append(request)

        return used_time
