"""Парсер для сайта perevozka24.com"""
import re
import logging
from typing import List

from scrapling.fetchers import AsyncFetcher
from scrapling import Selector

from .base import BaseParser, ParsedOrder

logger = logging.getLogger(__name__)


class Perevozka24Parser(BaseParser):
    BASE_URL = "https://perevozka24.com"
    LOADS_URL = f"{BASE_URL}/poisk-gruzov"

    def __init__(self, source_id: int):
        super().__init__(source_id)
        self.fetcher = AsyncFetcher()

    async def authenticate(self) -> bool:
        """Базовый список грузов доступен без авторизации."""
        return True

    async def parse_orders(self) -> List[ParsedOrder]:
        """Основной метод парсинга списка заказов"""
        logger.info(f"Начинаю парсинг {self.LOADS_URL}")

        try:
            page = await self.fetcher.get(
                self.LOADS_URL,
                impersonate='chrome',
                timeout=30
            )

            if page.status != 200:
                logger.error(f"Ошибка HTTP {page.status} при запросе {self.LOADS_URL}")
                return []

            html = Selector(page.html_content, url=self.LOADS_URL)
            orders = []

            # Главный селектор карточки
            card_selector = "div.offer-item-wrapper.offer_main.block"
            cards = html.css(card_selector)

            logger.info(f"Найдено {len(cards)} карточек на странице")

            for card in cards:
                try:
                    parsed_order = self._parse_single_card(card)
                    if parsed_order:
                        orders.append(parsed_order)
                except Exception as e:
                    logger.warning(f"Ошибка парсинга отдельной карточки: {e}")
                    continue

            logger.info(f"✅ Успешно распарсено {len(orders)} заказов с Perevozka24")
            return orders

        except Exception as e:
            logger.error(f"Критическая ошибка парсинга Perevozka24: {e}")
            return []

    def _parse_single_card(self, card: Selector) -> ParsedOrder:
        """Парсинг данных из одной HTML-карточки с использованием get_all_text"""

        # 1. Получаем весь текст карточки в одну строку с пробелами-разделителями
        full_text = card.get_all_text(separator=' ')
        # Очищаем от множественных пробелов и переносов строк
        full_text = re.sub(r'\s+', ' ', full_text).strip()

        # 2. Номер заказа (ищем паттерн №1234567)
        match_id = re.search(r'№\s*(\d+)', full_text)
        external_id = match_id.group(1) if match_id else "unknown"

        # 3. Откуда и Куда (ищем текст до и после стрелки "→" вплоть до номера заказа)
        # Пример: "Иваново (Ивановская область) → Пермь (Пермский край) №1284999"
        route_match = re.search(
            r'([А-ЯЁ][А-Яёа-я\s\-\(\)]+?)\s*→\s*([А-ЯЁ][А-Яёа-я\s\-\(\)]+?)\s*№',
            full_text
        )

        if route_match:
            where_from = route_match.group(1).strip()
            where_to = route_match.group(2).strip()
        else:
            where_from = "Не указано"
            where_to = "Не указано"

        # 4. Цена (ищем "Бюджет: 15000 руб." или "Бюджет: 4 300 руб.")
        price_match = re.search(r'Бюджет:\s*([\d\s]+)\s*руб\.?', full_text)
        if price_match:
            price_str = price_match.group(1).replace(' ', '')
            price = int(price_str) if price_str.isdigit() else 0
        else:
            price = 0

        # 5. Описание груза (берем очищенный текст, обрезаем до 300 символов для БД)
        cargo = full_text[:300].strip()

        return ParsedOrder(
            where_from=where_from,
            where_to=where_to,
            cargo=cargo,
            price=price,
            source_place=self.source_id,
            priority=3,
            external_id=f"pv24_{external_id}"
        )