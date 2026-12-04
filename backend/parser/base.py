from abc import ABC, abstractmethod
from typing import List
from dataclasses import dataclass


@dataclass
class ParsedOrder:
    where_from: str
    where_to: str
    cargo: str
    price: int
    source_place: int
    priority: int
    external_id: str


class BaseParser(ABC):
    def __init__(self, source_id: int):
        self.source_id = source_id

    @abstractmethod
    async def authenticate(self) -> bool:
        pass

    @abstractmethod
    async def parse_orders(self) -> List[ParsedOrder]:
        pass