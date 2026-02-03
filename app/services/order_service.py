from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass

from sqlalchemy import select, delete
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models import AuditLog, Order, OrderItem, Product, User, Cart, CartItem


@dataclass
class OrderDTO:
    """Order data transfer object (session-safe)."""
    id: int
    status: str
    delivery_method: str
    address: str | None
    phone: str
    payment_method: str | None
    payment_status: str
    payment_reference: str | None
    subtotal: float
    delivery_fee: float
    total: float
    requires_rx_review: bool
    items: list[dict]


def _confirm_token(user_id: int, payload: str) -> str:
    raw = f"{user_id}:{payload}:{uuid.uuid4().hex}"
    return hashlib.sha256(raw.encode()).hexdigest()


def build_confirm_token(user_id: int, payload: str) -> str:
    return _confirm_token(user_id, payload)


def create_order(
    session: Session,
    user: User,
    product: Product,
    quantity: int,
    delivery_method: str,
    address: str | None,
    phone: str,
    confirm_token: str,
) -> Order:
    order = Order(
        user_id=user.id,
        status="RECEIVED",
        delivery_method=delivery_method,
        address=address,
        phone=phone,
        confirm_token=confirm_token,
    )
    item = OrderItem(
        product_id=product.id,
        quantity=quantity,
        unit_price=product.price,
    )
    order.items.append(item)
    session.add(order)
    try:
        session.flush()
    except IntegrityError:
        session.rollback()
        existing = session.execute(select(Order).where(Order.confirm_token == confirm_token)).scalar_one_or_none()
        if existing:
            return existing
        raise

    audit = AuditLog(
        event_id=uuid.uuid4().hex,
        action="ORDER_CREATED",
        entity_type="Order",
        entity_id=order.id,
        message=f"Order created by user {user.telegram_id}",
    )
    session.add(audit)
    return order


def update_order_status(session: Session, order_id: int, status: str) -> Order | None:
    order = session.get(Order, order_id)
    if not order:
        return None
    order.status = status
    audit = AuditLog(
        event_id=uuid.uuid4().hex,
        action="ORDER_STATUS",
        entity_type="Order",
        entity_id=order.id,
        message=f"Status changed to {status}",
    )
    session.add(audit)
    return order


def update_order_payment_status(session: Session, order_id: int, payment_status: str) -> Order | None:
    """Update the payment status of an order (e.g., mark as PAID)."""
    order = session.get(Order, order_id)
    if not order:
        return None
    order.payment_status = payment_status
    audit = AuditLog(
        event_id=uuid.uuid4().hex,
        action="PAYMENT_STATUS",
        entity_type="Order",
        entity_id=order.id,
        message=f"Payment status changed to {payment_status}",
    )
    session.add(audit)
    return order


def create_order_from_cart(
    session: Session,
    user: User,
    delivery_method: str,
    address: str | None,
    phone: str,
    payment_method: str,
    delivery_fee: float = 0.0,
) -> tuple[OrderDTO | None, str]:
    """
    Create an order from user's cart contents.
    Empties the cart after successful order creation.
    Returns (OrderDTO, message) or (None, error_message).
    """
    # Get user's cart
    cart = session.execute(
        select(Cart).where(Cart.user_id == user.id)
    ).scalar_one_or_none()
    
    if not cart:
        return None, "Your cart is empty."
    
    cart_items = session.execute(
        select(CartItem).where(CartItem.cart_id == cart.id)
    ).scalars().all()
    
    if not cart_items:
        return None, "Your cart is empty."
    
    # Calculate totals and check for prescription items
    subtotal = 0.0
    has_rx_items = False
    order_items_data = []
    
    for ci in cart_items:
        product = session.get(Product, ci.product_id)
        if not product:
            continue
        
        if not product.in_stock:
            return None, f"{product.name} is no longer in stock. Please update your cart."
        
        if product.requires_prescription:
            has_rx_items = True
        
        line_total = product.price * ci.quantity
        subtotal += line_total
        
        order_items_data.append({
            "product_id": product.id,
            "product_name": product.name,
            "quantity": ci.quantity,
            "unit_price": product.price,
            "line_total": line_total,
            "requires_prescription": product.requires_prescription,
        })
    
    if not order_items_data:
        return None, "Your cart is empty."
    
    total = subtotal + delivery_fee
    confirm_token = build_confirm_token(user.id, f"cart:{cart.id}:{uuid.uuid4().hex}")
    
    # Create order
    order = Order(
        user_id=user.id,
        status="RECEIVED",
        delivery_method=delivery_method,
        address=address,
        phone=phone,
        confirm_token=confirm_token,
        payment_method=payment_method,
        payment_status="PENDING",
        subtotal=round(subtotal, 2),
        delivery_fee=round(delivery_fee, 2),
        total=round(total, 2),
        requires_rx_review=has_rx_items,
    )
    session.add(order)
    session.flush()  # Get order.id
    
    # Generate payment reference for bank transfers
    if payment_method == "BANK_TRANSFER":
        order.payment_reference = f"ORDER-{order.id}"
    
    # Create order items
    for item_data in order_items_data:
        order_item = OrderItem(
            order_id=order.id,
            product_id=item_data["product_id"],
            quantity=item_data["quantity"],
            unit_price=item_data["unit_price"],
        )
        session.add(order_item)
    
    # Clear cart
    session.execute(
        delete(CartItem).where(CartItem.cart_id == cart.id)
    )
    
    # Create audit log
    audit = AuditLog(
        event_id=uuid.uuid4().hex,
        admin_id=0,  # System action
        action="ORDER_CREATED",
        entity_type="ORDER",
        entity_id=order.id,
        message=f"Order #{order.id} created from cart by user {user.telegram_id}",
    )
    session.add(audit)
    
    # Build DTO
    order_dto = OrderDTO(
        id=order.id,
        status=order.status,
        delivery_method=order.delivery_method,
        address=order.address,
        phone=order.phone,
        payment_method=order.payment_method,
        payment_status=order.payment_status,
        payment_reference=order.payment_reference,
        subtotal=order.subtotal,
        delivery_fee=order.delivery_fee,
        total=order.total,
        requires_rx_review=order.requires_rx_review,
        items=order_items_data,
    )
    
    return order_dto, "Order placed successfully!"


def get_order_by_id(session: Session, order_id: int) -> Order | None:
    """Get an order by ID."""
    return session.get(Order, order_id)
