from __future__ import annotations


class Request:
    """
    Заявка терминала на обработку текста.

    request_id: уникальный номер заявки;
    receive_time: момент поступления в модель, с;
    original_length: исходная длина задания, знаков;
    remaining_length: еще не обработанная часть задания, знаков.
    """

    def __init__(self, request_id: str, receive_time: int, length: int) -> None:
        self.request_id = request_id
        self.receive_time = receive_time
        self.original_length = length
        self.remaining_length = float(length)

    @property
    def is_completed(self) -> bool:
        """Признак полного завершения обработки заявки."""
        return self.remaining_length <= 1e-9
