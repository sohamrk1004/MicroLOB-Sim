
from experiments.order_model import Order
from experiments.limit_level import LimitLevel
from experiments.trade import Trade
from experiments.invariant_audit import check_book_invariants


class OrderBook:

    def __init__(self):
        self.buy_levels = {}
        self.sell_levels = {}
        self.trades = []
        self._next_trade_id = 1

        self.buy_submitted_quantity = 0
        self.sell_submitted_quantity = 0

        self.buy_executed_quantity = 0
        self.sell_executed_quantity = 0

        self.buy_cancelled_quantity = 0
        self.sell_cancelled_quantity = 0

    def add_resting_order(self, order: Order):
        if self._has_active_order_id(order.order_id):
            raise ValueError(
                f"Order ID {order.order_id} is already active"
            )

        if order.remaining_quantity == 0:
            raise ValueError("Cannot add a completed order to the book")

        if order.side == "BUY":
            best_ask = self.get_best_ask()

            if best_ask is not None and order.price >= best_ask:
                raise ValueError(
                    "Cannot directly insert a BUY order that crosses "
                    "the best ask. Use process_order() instead."
                )

            self.buy_submitted_quantity += order.original_quantity

        else:
            best_bid = self.get_best_bid()

            if best_bid is not None and order.price <= best_bid:
                raise ValueError(
                    "Cannot directly insert a SELL order that crosses "
                    "the best bid. Use process_order() instead."
                )

            self.sell_submitted_quantity += order.original_quantity

        self._insert_resting_order(order)

        check_book_invariants(self)
    def _insert_resting_order(self, order: Order):
        if order.remaining_quantity == 0:
            raise ValueError("Cannot add a completed order to the book")

        if order.side == "BUY":
            levels = self.buy_levels
        else:
            levels = self.sell_levels

        if order.price not in levels:
            levels[order.price] = LimitLevel(order.price)

        levels[order.price].add_order(order)

    def get_best_bid(self):
        if not self.buy_levels:
            return None

        return max(self.buy_levels)

    def get_best_ask(self):
        if not self.sell_levels:
            return None

        return min(self.sell_levels)

    def _record_trade(
        self,
        incoming_order: Order,
        resting_order: Order,
        price: float,
        quantity: int
    ):
        if incoming_order.side == "BUY":
            buy_order_id = incoming_order.order_id
            sell_order_id = resting_order.order_id
        else:
            buy_order_id = resting_order.order_id
            sell_order_id = incoming_order.order_id

        trade = Trade(
            trade_id=f"T{self._next_trade_id:06d}",
            buy_order_id=buy_order_id,
            sell_order_id=sell_order_id,
            price=price,
            quantity=quantity,
            timestamp=incoming_order.timestamp
        )

        self.trades.append(trade)
        self._next_trade_id += 1

        self.buy_executed_quantity += quantity
        self.sell_executed_quantity += quantity

    def process_order(self, order: Order):
        if order.remaining_quantity == 0:
            raise ValueError("Cannot process a completed order")

        if self._has_active_order_id(order.order_id):
            raise ValueError(
                f"Order ID {order.order_id} is already active"
            )

        if order.side == "BUY":
            self.buy_submitted_quantity += order.original_quantity
            opposing_levels = self.sell_levels
        else:
            self.sell_submitted_quantity += order.original_quantity
            opposing_levels = self.buy_levels

        # The incoming order is temporarily outside the book.
        check_book_invariants(self, pending_order=order)

        while order.remaining_quantity > 0:

            if order.side == "BUY":
                best_price = self.get_best_ask()

                if best_price is None or order.price < best_price:
                    break

            else:
                best_price = self.get_best_bid()

                if best_price is None or order.price > best_price:
                    break

            level = opposing_levels[best_price]
            resting_order = level.get_first_order()

            executed_quantity = min(
                order.remaining_quantity,
                resting_order.remaining_quantity
            )

            self._record_trade(
                incoming_order=order,
                resting_order=resting_order,
                price=best_price,
                quantity=executed_quantity
            )

            order.remaining_quantity -= executed_quantity
            resting_order.remaining_quantity -= executed_quantity

            # Remove completed resting orders before auditing the book.
            if resting_order.remaining_quantity == 0:
                level.remove_first_order()

                if level.is_empty():
                    opposing_levels.pop(best_price)

            # Both orders and execution counters now reflect the trade.
            check_book_invariants(self, pending_order=order)

        # Place any unfilled quantity into the book.
        if order.remaining_quantity > 0:
            self._insert_resting_order(order)

        # The incoming order is now either resting or fully executed.
        check_book_invariants(self)

    def get_snapshot(self):
        bids = [
            {
                "price": price,
                "orders": [
                    {
                        "order_id": order.order_id,
                        "quantity": order.remaining_quantity
                    }
                    for order in self.buy_levels[price].orders
                ],
                "quantity": sum(
                    order.remaining_quantity
                    for order in self.buy_levels[price].orders
                )
            }
            for price in sorted(self.buy_levels, reverse=True)
        ]

        asks = [
            {
                "price": price,
                "orders": [
                    {
                        "order_id": order.order_id,
                        "quantity": order.remaining_quantity
                    }
                    for order in self.sell_levels[price].orders
                ],
                "quantity": sum(
                    order.remaining_quantity
                    for order in self.sell_levels[price].orders
                )
            }
            for price in sorted(self.sell_levels)
        ]

        best_bid = self.get_best_bid()
        best_ask = self.get_best_ask()

        spread = None

        if best_bid is not None and best_ask is not None:
            spread = best_ask - best_bid

        return {
            "bids": bids,
            "asks": asks,
            "best_bid": best_bid,
            "best_ask": best_ask,
            "spread": spread
        }

    def get_resting_quantity(self, side=None):
        total = 0

        if side is None:
            level_sets = (self.buy_levels, self.sell_levels)
        elif side == "BUY":
            level_sets = (self.buy_levels,)
        elif side == "SELL":
            level_sets = (self.sell_levels,)
        else:
            raise ValueError("Side must be BUY, SELL, or None")

        for levels in level_sets:
            for level in levels.values():
                for order in level.orders:
                    total += order.remaining_quantity

        return total

    def get_quantity_accounting(self):
        return {
            "buy": {
                "submitted": self.buy_submitted_quantity,
                "executed": self.buy_executed_quantity,
                "cancelled": self.buy_cancelled_quantity,
                "resting": self.get_resting_quantity("BUY")
            },
            "sell": {
                "submitted": self.sell_submitted_quantity,
                "executed": self.sell_executed_quantity,
                "cancelled": self.sell_cancelled_quantity,
                "resting": self.get_resting_quantity("SELL")
            }
        }

    def check_quantity_conservation(self):
        totals = self.get_quantity_accounting()

        for side in ("buy", "sell"):
            account = totals[side]

            if account["submitted"] != (
                account["executed"]
                + account["cancelled"]
                + account["resting"]
            ):
                return False

        return True

    def cancel_order(self, order_id):
        for side, levels in (
            ("BUY", self.buy_levels),
            ("SELL", self.sell_levels)
        ):
            for price, level in list(levels.items()):
                for index, order in enumerate(level.orders):

                    if order.order_id == order_id:
                        cancelled_quantity = order.remaining_quantity
                        level.orders.pop(index)

                        if side == "BUY":
                            self.buy_cancelled_quantity += cancelled_quantity
                        else:
                            self.sell_cancelled_quantity += cancelled_quantity

                        if level.is_empty():
                            del levels[price]

                        check_book_invariants(self)
                        return True

        return False

    def _has_active_order_id(self, order_id: str) -> bool:
        for levels in (self.buy_levels, self.sell_levels):
            for level in levels.values():
                for order in level.orders:
                    if order.order_id == order_id:
                        return True

        return False

if __name__ == "__main__":
    order1 = Order("BUY001", "BUY", 100.0, 20, 20, 1)
    order2 = Order("BUY002", "BUY", 101.0, 30, 30, 2)
    order3 = Order("BUY003", "BUY", 100.0, 15, 15, 3)
    order4 = Order("SELL001", "SELL", 103.0, 25, 25, 4)
    order5 = Order("SELL002", "SELL", 104.0, 40, 40, 5)

    book = OrderBook()

    book.add_resting_order(order1)
    book.add_resting_order(order2)
    book.add_resting_order(order3)
    book.add_resting_order(order4)
    book.add_resting_order(order5)

    print("Best bid:", book.get_best_bid())
    print("Best ask:", book.get_best_ask())

    print(
        "Orders at BUY 100:",
        len(book.buy_levels[100.0].orders)
    )

    print(
        "First order at BUY 100:",
        book.buy_levels[100.0].get_first_order().order_id
    )
