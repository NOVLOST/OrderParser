"""Модуль для запуска парсеров и сохранения результатов в БД."""
import logging
from storage import get_source, add_order, add_notification
from parser.perevozka24 import Perevozka24Parser

logger = logging.getLogger(__name__)


async def parse_and_save_orders(source_id: int) -> int:
    """
    Запускает парсер для указанной площадки и сохраняет новые заказы в БД.
    Возвращает количество успешно сохраненных заказов.
    """
    source = get_source(source_id)
    if not source or source.name != "Perevozka24":
        logger.warning(f"Парсинг для source_id={source_id} ({source.name if source else 'Unknown'}) не поддерживается.")
        return 0

    logger.info(f"🚀 Запуск парсинга для {source.name} (ID: {source_id})...")
    parser = Perevozka24Parser(source_id=source_id)
    parsed_orders = await parser.parse_orders()

    saved_count = 0
    for p_order in parsed_orders:
        try:
            # Сохраняем заказ через существующую бизнес-логику
            order = add_order(
                where_from=p_order.where_from,
                where_to=p_order.where_to,
                cargo=p_order.cargo,
                price=p_order.price,
                source_place=p_order.source_place,
                priority=p_order.priority,
                external_id=p_order.external_id,
            )
            if order:
                saved_count += 1
        except Exception as e:
            # Если заказ уже существует (например, из-за UNIQUE ограничения на external_id),
            # мы просто пропускаем его. В будущем здесь можно добавить явную проверку дубликатов.
            logger.debug(f"Пропущен заказ {p_order.external_id} (возможно, дубликат): {e}")

    if saved_count > 0:
        add_notification(
            event_type="parsing_success",
            order_id=0,
            message=f"С площадки {source.name} успешно добавлено {saved_count} новых заказов."
        )
        logger.info(f"✅ Успешно сохранено {saved_count} заказов с {source.name}")
    else:
        logger.info(f"ℹ️ Новых заказов с {source.name} не найдено.")

    return saved_count