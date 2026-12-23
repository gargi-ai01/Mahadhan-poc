"""
Module: app.services.products
Purpose: Add and edit eligible products and their points. Past credits keep the
points they were given.
"""
from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, InputError, NotFoundError
from app.models import Product
from app.services.audit import write_audit
from app.services.validation import normalize_text

# Matching is "phrase appears in the line", so a very short phrase matches everything.
MIN_KEYWORD_LENGTH = 3


def _clean_keywords(db: Session, raw: str, *, own_id: str | None = None) -> str:
    words = list(dict.fromkeys(" ".join(word.split()).lower() for word in raw.split(",") if word.strip()))
    if not words:
        raise InputError("Enter at least one matching word.")
    for word in words:
        if len(normalize_text(word)) < MIN_KEYWORD_LENGTH:
            raise InputError(
                f'"{word}" is too short. Use at least {MIN_KEYWORD_LENGTH} letters or numbers.'
            )
    mine = {normalize_text(word) for word in words}
    for other in db.query(Product).filter(Product.id != (own_id or "")).all():
        shared = mine & {normalize_text(word) for word in other.keywords.split(",")}
        if shared:
            raise ConflictError(f'"{shared.pop()}" is already used by {other.name}.')
    return ",".join(words)


def list_products(db: Session) -> list[Product]:
    return db.query(Product).order_by(Product.name).all()


def _audit(db: Session, product: Product, action: str, actor: str) -> None:
    write_audit(
        db, action=action, actor=actor,
        detail=(
            f"{product.sku}; name={product.name}; points={product.points_per_unit}; "
            f"active={product.active}; keywords={product.keywords}"
        ),
    )


def create_product(
    db: Session, *, sku: str, name: str, keywords: str, points_per_unit: int, actor: str
) -> Product:
    if db.query(Product).filter(Product.sku == sku).first():
        raise ConflictError(f"Product code {sku} already exists.")
    product = Product(
        sku=sku, name=name, keywords=_clean_keywords(db, keywords), points_per_unit=points_per_unit
    )
    db.add(product)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise ConflictError(f"Product code {sku} already exists.") from error
    _audit(db, product, "PRODUCT_CREATED", actor)
    return product


def update_product(
    db: Session, product_id: str, *, name: str | None, keywords: str | None,
    points_per_unit: int | None, active: bool | None, actor: str,
) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise NotFoundError("Product not found. Reload the page.")
    if keywords is not None:
        product.keywords = _clean_keywords(db, keywords, own_id=product.id)
    if name is not None:
        product.name = name
    if points_per_unit is not None:
        product.points_per_unit = points_per_unit
    if active is not None:
        product.active = active
    db.commit()
    _audit(db, product, "PRODUCT_UPDATED", actor)
    return product
