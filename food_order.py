"""Модуль керування замовленнями їжі та розрахунку вартості."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict


MONEY_QUANTUM = Decimal("0.01")


def to_decimal(value: object, field_name: str) -> Decimal:
    """Безпечно перетворює числове значення на Decimal."""
    if isinstance(value, bool):
        raise ValueError(f"{field_name} має бути числом.")
    try:
        result = Decimal(str(value))
    except Exception as exc:
        raise ValueError(f"{field_name} має бути коректним числом.") from exc
    if not result.is_finite():
        raise ValueError(f"{field_name} має бути скінченним числом.")
    return result


def money(value: Decimal) -> Decimal:
    """Округлює грошове значення до двох знаків."""
    return value.quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class MenuItem:
    """Позиція меню."""

    sku: str
    name: str
    price: Decimal

    def __post_init__(self) -> None:
        if not isinstance(self.sku, str) or not self.sku.strip():
            raise ValueError("SKU не може бути порожнім.")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Назва страви не може бути порожньою.")
        price = to_decimal(self.price, "Ціна")
        if price <= 0:
            raise ValueError("Ціна має бути більшою за нуль.")
        object.__setattr__(self, "price", money(price))


@dataclass
class OrderItem:
    """Позиція замовлення з кількістю."""

    menu_item: MenuItem
    quantity: int

    def __post_init__(self) -> None:
        if not isinstance(self.menu_item, MenuItem):
            raise TypeError("menu_item має бути об'єктом MenuItem.")
        self.set_quantity(self.quantity)

    def set_quantity(self, quantity: int) -> None:
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise ValueError("Кількість має бути цілим числом.")
        if quantity <= 0:
            raise ValueError("Кількість має бути більшою за нуль.")
        self.quantity = quantity

    @property
    def line_total(self) -> Decimal:
        return money(self.menu_item.price * self.quantity)


class FoodOrder:
    """Кошик замовлення з сервісним збором і промокодами."""

    def __init__(
        self,
        service_fee_percent: object = 0,
        promo_codes: Dict[str, object] | None = None,
    ) -> None:
        self.service_fee_percent = to_decimal(
            service_fee_percent, "Сервісний збір"
        )
        self._validate_percent(self.service_fee_percent, "Сервісний збір")
        self.promo_codes: Dict[str, Decimal] = {}

        for code, discount in (promo_codes or {}).items():
            if not isinstance(code, str) or not code.strip():
                raise ValueError("Код промокоду не може бути порожнім.")
            percent = to_decimal(discount, "Знижка промокоду")
            self._validate_percent(percent, "Знижка промокоду")
            self.promo_codes[code.strip().upper()] = percent

        self._items: Dict[str, OrderItem] = {}

    @staticmethod
    def _validate_percent(percent: Decimal, label: str) -> None:
        if percent < 0 or percent > 100:
            raise ValueError(f"{label} має бути в межах від 0 до 100.")

    @property
    def items(self) -> tuple[OrderItem, ...]:
        return tuple(self._items.values())

    def add_item(self, item: OrderItem) -> None:
        if not isinstance(item, OrderItem):
            raise TypeError("Додавати можна лише об'єкти OrderItem.")
        sku = item.menu_item.sku
        if sku in self._items:
            self._items[sku].set_quantity(
                self._items[sku].quantity + item.quantity
            )
        else:
            self._items[sku] = OrderItem(item.menu_item, item.quantity)

    def update_quantity(self, sku: str, quantity: int) -> None:
        if sku not in self._items:
            raise ValueError(f"Позицію з SKU '{sku}' не знайдено.")
        self._items[sku].set_quantity(quantity)

    def remove_item(self, sku: str) -> None:
        if sku not in self._items:
            raise ValueError(f"Позицію з SKU '{sku}' не знайдено.")
        del self._items[sku]

    def subtotal(self) -> Decimal:
        return money(sum(
            (item.line_total for item in self._items.values()),
            start=Decimal("0.00"),
        ))

    def total_with_service_fee(self) -> Decimal:
        fee = self.subtotal() * self.service_fee_percent / Decimal("100")
        return money(self.subtotal() + fee)

    def total_with_promo(self, promo_code: str | None = None) -> Decimal:
        total = self.total_with_service_fee()
        if promo_code is None:
            return total
        if not isinstance(promo_code, str):
            raise ValueError("Промокод має бути рядком.")
        discount = self.promo_codes.get(promo_code.strip().upper())
        if discount is None:
            raise ValueError("Промокод недійсний.")
        return money(total * (Decimal("100") - discount) / Decimal("100"))
