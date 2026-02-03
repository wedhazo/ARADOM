from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Optional
from sqlalchemy import select, func, or_, and_
from sqlalchemy.orm import Session

from app.models import Product


@dataclass
class CatalogFilters:
    """Catalog filter options."""
    in_stock_only: bool = False
    no_prescription: bool = False
    sort_by: Literal["name", "price_asc", "price_desc"] = "name"
    category: Optional[str] = None


def list_categories(session: Session) -> list[str]:
    rows = session.execute(select(Product.category).distinct()).all()
    return sorted([r[0] for r in rows if r[0]])


def list_products_by_category(session: Session, category: str | None, page: int, per_page: int) -> tuple[list[Product], int]:
    if not category:
        return list_products(session, page, per_page)
    total = session.scalar(select(func.count()).select_from(Product).where(Product.category == category)) or 0
    total_pages = max(1, (total + per_page - 1) // per_page)
    rows = session.execute(
        select(Product)
        .where(Product.category == category)
        .offset((page - 1) * per_page)
        .limit(per_page)
    ).scalars().all()
    return rows, total_pages


def list_products(session: Session, page: int, per_page: int) -> tuple[list[Product], int]:
    total = session.scalar(select(func.count()).select_from(Product)) or 0
    total_pages = max(1, (total + per_page - 1) // per_page)
    rows = session.execute(
        select(Product).offset((page - 1) * per_page).limit(per_page)
    ).scalars().all()
    return rows, total_pages


def list_products_filtered(
    session: Session,
    filters: CatalogFilters,
    page: int = 1,
    per_page: int = 10
) -> tuple[list[Product], int]:
    """List products with filters and sorting."""
    query = select(Product)
    count_query = select(func.count()).select_from(Product)
    
    # Apply filters
    conditions = []
    if filters.category:
        conditions.append(Product.category == filters.category)
    if filters.in_stock_only:
        conditions.append(Product.in_stock == True)
    if filters.no_prescription:
        conditions.append(Product.requires_prescription == False)
    
    if conditions:
        query = query.where(and_(*conditions))
        count_query = count_query.where(and_(*conditions))
    
    # Get total
    total = session.scalar(count_query) or 0
    total_pages = max(1, (total + per_page - 1) // per_page)
    
    # Apply sorting
    if filters.sort_by == "price_asc":
        query = query.order_by(Product.price.asc())
    elif filters.sort_by == "price_desc":
        query = query.order_by(Product.price.desc())
    else:
        query = query.order_by(Product.name.asc())
    
    # Pagination
    query = query.offset((page - 1) * per_page).limit(per_page)
    
    products = session.execute(query).scalars().all()
    return list(products), total_pages


def search_products(session: Session, query: str, limit: int = 10) -> list[Product]:
    return session.execute(
        select(Product).where(Product.name.ilike(f"%{query}%")).limit(limit)
    ).scalars().all()


def search_products_advanced(
    session: Session,
    query: str,
    limit: int = 20,
    in_stock_only: bool = False,
    no_prescription: bool = False
) -> list[Product]:
    """
    Advanced search with:
    - Case-insensitive partial matching
    - Simple typo tolerance (Levenshtein-like)
    - Optional filters
    """
    if not query or len(query) < 2:
        return []
    
    query_lower = query.lower().strip()
    
    # Build base query
    stmt = select(Product)
    
    conditions = []
    
    # Primary: exact partial match (case-insensitive)
    conditions.append(Product.name.ilike(f"%{query_lower}%"))
    
    # Secondary: match on category
    conditions.append(Product.category.ilike(f"%{query_lower}%"))
    
    # Tertiary: match on description
    conditions.append(Product.description.ilike(f"%{query_lower}%"))
    
    # Generate typo variants for short queries (3-6 chars)
    if 3 <= len(query_lower) <= 6:
        typo_variants = generate_typo_variants(query_lower)
        for variant in typo_variants:
            conditions.append(Product.name.ilike(f"%{variant}%"))
    
    stmt = stmt.where(or_(*conditions))
    
    # Apply filters
    filter_conditions = []
    if in_stock_only:
        filter_conditions.append(Product.in_stock == True)
    if no_prescription:
        filter_conditions.append(Product.requires_prescription == False)
    
    if filter_conditions:
        stmt = stmt.where(and_(*filter_conditions))
    
    stmt = stmt.limit(limit)
    
    products = session.execute(stmt).scalars().all()
    
    # Deduplicate and sort by relevance
    seen = set()
    unique_products = []
    for p in products:
        if p.id not in seen:
            seen.add(p.id)
            unique_products.append(p)
    
    # Sort: exact matches first, then by name
    def relevance_score(p: Product) -> tuple:
        name_lower = p.name.lower()
        if query_lower in name_lower:
            if name_lower.startswith(query_lower):
                return (0, p.name)  # Best: starts with query
            return (1, p.name)  # Good: contains query
        return (2, p.name)  # Others
    
    unique_products.sort(key=relevance_score)
    
    return unique_products[:limit]


def generate_typo_variants(word: str) -> list[str]:
    """
    Generate simple typo variants using:
    - Character omissions (missing one letter)
    - Adjacent character swaps
    Lightweight approach, no heavy ML.
    """
    variants = set()
    
    # Omit each character
    for i in range(len(word)):
        variant = word[:i] + word[i+1:]
        if len(variant) >= 2:
            variants.add(variant)
    
    # Swap adjacent characters
    for i in range(len(word) - 1):
        variant = word[:i] + word[i+1] + word[i] + word[i+2:]
        variants.add(variant)
    
    # Common letter substitutions
    common_subs = {
        'a': 'e', 'e': 'a', 'i': 'e', 'o': 'u', 'u': 'o',
        'c': 'k', 'k': 'c', 's': 'z', 'z': 's',
    }
    for i, char in enumerate(word):
        if char in common_subs:
            variant = word[:i] + common_subs[char] + word[i+1:]
            variants.add(variant)
    
    return list(variants)


def get_product(session: Session, product_id: int) -> Product | None:
    return session.get(Product, product_id)


def alternatives(session: Session, category: str, price: float, limit: int = 3) -> list[Product]:
    return session.execute(
        select(Product)
        .where(Product.category == category)
        .where(Product.in_stock == True)
        .order_by(Product.price)
        .limit(limit)
    ).scalars().all()
