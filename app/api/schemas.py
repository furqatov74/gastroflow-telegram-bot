"""Pydantic v2 schemas for FastAPI endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class CategoryOut(BaseModel):
    id: int
    name: str
    emoji: str
    sort_order: int

    model_config = {"from_attributes": True}


class ProductOut(BaseModel):
    id: int
    category_id: int
    category_name: str = ""
    name: str
    description: str
    price: int
    stars_price: int
    image_url: str | None
    prep_minutes: int
    is_available: bool


class MenuResponse(BaseModel):
    categories: list[CategoryOut]
    products: list[ProductOut]
    currency: dict
    weather: dict
    delivery_fee_uzs: int
    free_delivery_threshold_uzs: int


class CartItemIn(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., ge=0, le=99)


class CartItemOut(BaseModel):
    product_id: int
    name: str
    unit_price: int
    quantity: int
    line_total: int
    image_url: str | None = None


class CartOut(BaseModel):
    items: list[CartItemOut]
    subtotal: int
    delivery_fee: int
    total_delivery: int


class OrderItemRequest(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., ge=1, le=99)


class CreateOrderRequest(BaseModel):
    items: list[OrderItemRequest] = Field(..., min_length=1)
    delivery_type: Literal["delivery", "pickup"] = "delivery"
    phone: str = Field(..., min_length=7, max_length=32)
    address: str = Field(..., min_length=3, max_length=350)
    payment_method: Literal["cash", "stars", "card"] = "cash"
    notes: str | None = Field(default=None, max_length=400)


class OrderItemOut(BaseModel):
    product_id: int | None
    product_name: str
    unit_price: int
    quantity: int

    model_config = {"from_attributes": True}


class OrderOut(BaseModel):
    id: int
    total_amount: int
    delivery_fee: int
    delivery_type: str
    phone: str
    address: str
    payment_method: str
    payment_status: str
    status: str
    status_label: str
    source: str
    notes: str | None
    created_at: datetime
    items: list[OrderItemOut]
