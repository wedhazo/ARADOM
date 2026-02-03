"""Shopping cart service layer."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from app.models import Cart, CartItem, Product, User


@dataclass
class CartItemDTO:
    """Cart item data transfer object (session-safe)."""
    id: int
    product_id: int
    product_name: str
    quantity: int
    unit_price: float
    currency: str
    line_total: float
    requires_prescription: bool
    in_stock: bool


@dataclass
class CartSummary:
    """Cart summary with items and totals."""
    items: list[CartItemDTO]
    item_count: int
    subtotal: float
    currency: str
    has_rx_items: bool


def get_or_create_cart(session: Session, user: User) -> Cart:
    """Get existing cart or create a new one for user."""
    cart = session.execute(
        select(Cart).where(Cart.user_id == user.id)
    ).scalar_one_or_none()
    
    if not cart:
        cart = Cart(user_id=user.id)
        session.add(cart)
        session.flush()
    
    return cart


def add_to_cart(
    session: Session,
    user: User,
    product_id: int,
    quantity: int = 1
) -> tuple[bool, str]:
    """
    Add product to cart or increase quantity if already in cart.
    Returns (success, message).
    """
    # Check product exists and is in stock
    product = session.get(Product, product_id)
    if not product:
        return False, "Product not found."
    
    if not product.in_stock:
        return False, f"{product.name} is out of stock."
    
    cart = get_or_create_cart(session, user)
    
    # Check if item already in cart
    existing_item = session.execute(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.product_id == product_id
        )
    ).scalar_one_or_none()
    
    if existing_item:
        existing_item.quantity += quantity
        message = f"Updated {product.name} quantity to {existing_item.quantity}."
    else:
        cart_item = CartItem(
            cart_id=cart.id,
            product_id=product_id,
            quantity=quantity
        )
        session.add(cart_item)
        message = f"Added {product.name} to cart."
    
    return True, message


def get_cart_items(session: Session, user: User) -> CartSummary:
    """Get all items in user's cart with full details."""
    cart = session.execute(
        select(Cart).where(Cart.user_id == user.id)
    ).scalar_one_or_none()
    
    if not cart:
        return CartSummary(items=[], item_count=0, subtotal=0.0, currency="ETB", has_rx_items=False)
    
    cart_items = session.execute(
        select(CartItem).where(CartItem.cart_id == cart.id)
    ).scalars().all()
    
    items: list[CartItemDTO] = []
    subtotal = 0.0
    has_rx_items = False
    currency = "ETB"
    
    for ci in cart_items:
        product = session.get(Product, ci.product_id)
        if product:
            line_total = product.price * ci.quantity
            subtotal += line_total
            currency = product.currency
            
            if product.requires_prescription:
                has_rx_items = True
            
            items.append(CartItemDTO(
                id=ci.id,
                product_id=product.id,
                product_name=product.name,
                quantity=ci.quantity,
                unit_price=product.price,
                currency=product.currency,
                line_total=line_total,
                requires_prescription=product.requires_prescription,
                in_stock=product.in_stock
            ))
    
    return CartSummary(
        items=items,
        item_count=len(items),
        subtotal=round(subtotal, 2),
        currency=currency,
        has_rx_items=has_rx_items
    )


def update_cart_item_qty(
    session: Session,
    user: User,
    cart_item_id: int,
    delta: int
) -> tuple[bool, str]:
    """
    Update cart item quantity by delta (+1 or -1).
    Removes item if quantity becomes 0.
    """
    cart = session.execute(
        select(Cart).where(Cart.user_id == user.id)
    ).scalar_one_or_none()
    
    if not cart:
        return False, "Cart not found."
    
    cart_item = session.execute(
        select(CartItem).where(
            CartItem.id == cart_item_id,
            CartItem.cart_id == cart.id
        )
    ).scalar_one_or_none()
    
    if not cart_item:
        return False, "Item not found in cart."
    
    product = session.get(Product, cart_item.product_id)
    product_name = product.name if product else "Item"
    
    new_qty = cart_item.quantity + delta
    
    if new_qty <= 0:
        session.delete(cart_item)
        return True, f"Removed {product_name} from cart."
    else:
        cart_item.quantity = new_qty
        return True, f"Updated {product_name} quantity to {new_qty}."


def remove_cart_item(session: Session, user: User, cart_item_id: int) -> tuple[bool, str]:
    """Remove a specific item from cart."""
    cart = session.execute(
        select(Cart).where(Cart.user_id == user.id)
    ).scalar_one_or_none()
    
    if not cart:
        return False, "Cart not found."
    
    cart_item = session.execute(
        select(CartItem).where(
            CartItem.id == cart_item_id,
            CartItem.cart_id == cart.id
        )
    ).scalar_one_or_none()
    
    if not cart_item:
        return False, "Item not found in cart."
    
    product = session.get(Product, cart_item.product_id)
    product_name = product.name if product else "Item"
    
    session.delete(cart_item)
    return True, f"Removed {product_name} from cart."


def clear_cart(session: Session, user: User) -> tuple[bool, str]:
    """Remove all items from user's cart."""
    cart = session.execute(
        select(Cart).where(Cart.user_id == user.id)
    ).scalar_one_or_none()
    
    if not cart:
        return False, "Cart is already empty."
    
    session.execute(
        delete(CartItem).where(CartItem.cart_id == cart.id)
    )
    
    return True, "Cart cleared."


def get_cart_item_count(session: Session, user: User) -> int:
    """Get the number of items in user's cart."""
    cart = session.execute(
        select(Cart).where(Cart.user_id == user.id)
    ).scalar_one_or_none()
    
    if not cart:
        return 0
    
    cart_items = session.execute(
        select(CartItem).where(CartItem.cart_id == cart.id)
    ).scalars().all()
    
    return len(list(cart_items))
