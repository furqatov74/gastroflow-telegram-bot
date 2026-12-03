"""Finite State Machine (FSM) state definitions for multi-step bot flows."""

from aiogram.fsm.state import State, StatesGroup


class CheckoutFSM(StatesGroup):
    """Multi-step order checkout flow."""

    delivery_type = State()
    phone = State()
    address = State()
    payment_method = State()
    notes = State()
    confirm = State()


class FeedbackFSM(StatesGroup):
    """Customer rating and review flow."""

    rating = State()
    comment = State()


class AdminProductFSM(StatesGroup):
    """Admin flow to create a new dish."""

    category_id = State()
    name = State()
    description = State()
    price = State()
    image_url = State()


class BroadcastFSM(StatesGroup):
    """Admin broadcast flow to all active users."""

    content = State()
    confirm = State()
