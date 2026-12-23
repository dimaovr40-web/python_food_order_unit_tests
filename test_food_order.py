"""Повний набір модульних тестів для food_order.py."""

from decimal import Decimal

import pytest

from food_order import FoodOrder, MenuItem, OrderItem


@pytest.fixture
def menu_items():
    return (
        MenuItem("P001", "Піца", Decimal("120.00")),
        MenuItem("D001", "Сік", Decimal("45.50")),
        MenuItem("S001", "Салат", Decimal("80.00")),
    )


@pytest.fixture
def order(menu_items):
    result = FoodOrder()
    result.add_item(OrderItem(menu_items[0], 1))
    return result


class TestMenuItem:
    def test_create_valid_menu_item(self):
        item = MenuItem("A1", "Борщ", "55.555")
        assert item.sku == "A1"
        assert item.name == "Борщ"
        assert item.price == Decimal("55.56")

    @pytest.mark.parametrize("sku", ["", " ", None, 123])
    def test_invalid_sku(self, sku):
        with pytest.raises(ValueError):
            MenuItem(sku, "Борщ", 50)

    @pytest.mark.parametrize("name", ["", " ", None, 123])
    def test_invalid_name(self, name):
        with pytest.raises(ValueError):
            MenuItem("A1", name, 50)

    @pytest.mark.parametrize("price", [0, -1, "-0.01"])
    def test_non_positive_price(self, price):
        with pytest.raises(ValueError):
            MenuItem("A1", "Борщ", price)

    @pytest.mark.parametrize("price", ["abc", float("inf"), float("nan"), True])
    def test_invalid_price_value(self, price):
        with pytest.raises(ValueError):
            MenuItem("A1", "Борщ", price)


class TestOrderItem:
    def test_create_valid_order_item(self, menu_items):
        item = OrderItem(menu_items[0], 2)
        assert item.quantity == 2
        assert item.line_total == Decimal("240.00")

    def test_non_menu_item_raises_type_error(self):
        with pytest.raises(TypeError):
            OrderItem("not a menu item", 1)

    @pytest.mark.parametrize("quantity", [0, -1, 1.5, True, "2"])
    def test_invalid_quantity(self, menu_items, quantity):
        with pytest.raises(ValueError):
            OrderItem(menu_items[0], quantity)

    def test_update_quantity(self, menu_items):
        item = OrderItem(menu_items[0], 1)
        item.set_quantity(4)
        assert item.quantity == 4


class TestFoodOrder:
    def test_empty_order_subtotal_is_zero(self):
        assert FoodOrder().subtotal() == Decimal("0.00")

    def test_add_multiple_items_and_subtotal(self, menu_items):
        order = FoodOrder()
        order.add_item(OrderItem(menu_items[0], 2))
        order.add_item(OrderItem(menu_items[1], 3))
        assert order.subtotal() == Decimal("376.50")

    def test_add_same_sku_merges_quantities(self, menu_items):
        order = FoodOrder()
        order.add_item(OrderItem(menu_items[0], 2))
        order.add_item(OrderItem(menu_items[0], 3))
        assert len(order.items) == 1
        assert order.items[0].quantity == 5
        assert order.subtotal() == Decimal("600.00")

    def test_add_non_order_item_raises_type_error(self):
        with pytest.raises(TypeError):
            FoodOrder().add_item("wrong")

    def test_update_quantity(self, order):
        order.update_quantity("P001", 3)
        assert order.subtotal() == Decimal("360.00")

    @pytest.mark.parametrize("quantity", [0, -2, 1.2, True])
    def test_update_invalid_quantity(self, order, quantity):
        with pytest.raises(ValueError):
            order.update_quantity("P001", quantity)

    def test_update_missing_sku_raises_value_error(self, order):
        with pytest.raises(ValueError):
            order.update_quantity("UNKNOWN", 2)

    def test_remove_item(self, order):
        order.remove_item("P001")
        assert order.subtotal() == Decimal("0.00")

    def test_remove_missing_sku_raises_value_error(self, order):
        with pytest.raises(ValueError):
            order.remove_item("UNKNOWN")

    def test_items_property_is_read_only_tuple(self, order):
        assert isinstance(order.items, tuple)

    def test_service_fee_is_applied(self, menu_items):
        order = FoodOrder(service_fee_percent=10)
        order.add_item(OrderItem(menu_items[0], 1))
        assert order.total_with_service_fee() == Decimal("132.00")

    def test_service_fee_on_empty_order_is_zero(self):
        assert FoodOrder(service_fee_percent=15).total_with_service_fee() == Decimal("0.00")

    @pytest.mark.parametrize("fee", [-1, 100.01, "bad", float("inf")])
    def test_invalid_service_fee_configuration(self, fee):
        with pytest.raises(ValueError):
            FoodOrder(service_fee_percent=fee)

    def test_valid_promo_is_applied_after_service_fee(self, menu_items):
        order = FoodOrder(
            service_fee_percent=10,
            promo_codes={"SAVE10": 10},
        )
        order.add_item(OrderItem(menu_items[0], 1))
        # 120 + 10% service fee = 132; then 10% promo = 118.80
        assert order.total_with_promo("SAVE10") == Decimal("118.80")

    def test_promo_is_case_insensitive(self, menu_items):
        order = FoodOrder(promo_codes={"SAVE10": 10})
        order.add_item(OrderItem(menu_items[0], 1))
        assert order.total_with_promo("save10") == Decimal("108.00")
        assert order.total_with_promo("Save10") == Decimal("108.00")

    def test_invalid_promo_raises_value_error(self, order):
        with pytest.raises(ValueError):
            order.total_with_promo("NOT-FOUND")

    def test_non_string_promo_raises_value_error(self, order):
        with pytest.raises(ValueError):
            order.total_with_promo(123)

    def test_full_discount_makes_total_zero(self, menu_items):
        order = FoodOrder(promo_codes={"FREE": 100})
        order.add_item(OrderItem(menu_items[0], 2))
        assert order.total_with_promo("FREE") == Decimal("0.00")

    def test_zero_percent_discount_does_not_change_total(self, menu_items):
        order = FoodOrder(
            service_fee_percent=5,
            promo_codes={"ZERO": 0},
        )
        order.add_item(OrderItem(menu_items[0], 1))
        assert order.total_with_promo("ZERO") == order.total_with_service_fee()

    @pytest.mark.parametrize("discount", [-1, 100.01, "bad", float("nan")])
    def test_invalid_promo_configuration(self, discount):
        with pytest.raises(ValueError):
            FoodOrder(promo_codes={"BAD": discount})

    def test_empty_promo_code_is_invalid(self):
        with pytest.raises(ValueError):
            FoodOrder(promo_codes={" ": 10})

    def test_total_is_rounded_to_two_decimal_places(self):
        item = MenuItem("ROUND", "Тест", Decimal("10.01"))
        order = FoodOrder(
            service_fee_percent=10,
            promo_codes={"THIRD": Decimal("33.333")},
        )
        order.add_item(OrderItem(item, 1))
        assert order.total_with_service_fee() == Decimal("11.01")
        assert order.total_with_promo("THIRD") == Decimal("7.34")

    def test_large_quantity_is_supported(self, menu_items):
        order = FoodOrder()
        order.add_item(OrderItem(menu_items[0], 10**9))
        assert order.subtotal() == Decimal("120000000000.00")

    def test_promo_input_with_surrounding_spaces(self, menu_items):
        order = FoodOrder(promo_codes={"SAVE": 10})
        order.add_item(OrderItem(menu_items[0], 1))
        assert order.total_with_promo(" save ") == Decimal("108.00")

    def test_promo_none_returns_total_without_discount(self, order):
        assert order.total_with_promo() == order.total_with_service_fee()
