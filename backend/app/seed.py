"""
Module: app.seed
Purpose: Create the schema and upsert reference data (influencers, products).
Run directly with `python -m app.seed`.
"""
from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.core.database import SessionLocal, create_schema
from app.models import Influencer, Product

logger = logging.getLogger(__name__)

INFLUENCERS = [
    {"referral_id": f"INF{index:03d}", "name": f"Influencer {letter}"}
    for index, letter in enumerate("ABCDEFGHIJKLMNO", start=1)
]

PRODUCTS = [
    {
        "sku": "MAH-UREA-45",
        "name": "Mahadhan Urea 45kg",
        "keywords": "mahadhan urea,urea 45",
        "points_per_unit": 25,
    },
    {
        "sku": "MAH-NPK-50",
        "name": "Mahadhan NPK 50kg",
        "keywords": "mahadhan npk,npk 12:32:16,npk",
        "points_per_unit": 40,
    },
    {
        "sku": "MAH-DAP-50",
        "name": "Mahadhan DAP 50kg",
        "keywords": "mahadhan dap,dap 50,diammonium",
        "points_per_unit": 35,
    },
    {
        "sku": "MAH-SSP-50",
        "name": "Mahadhan SSP 50kg",
        "keywords": "mahadhan ssp,ssp,single super",
        "points_per_unit": 20,
    },
]


def seed_database(db: Session) -> None:
    for item in INFLUENCERS:
        influencer = db.query(Influencer).filter_by(referral_id=item["referral_id"]).first()
        if influencer is None:
            db.add(Influencer(**item, active=True))
        else:
            influencer.name = item["name"]
            influencer.active = True

    for item in PRODUCTS:
        product = db.query(Product).filter_by(sku=item["sku"]).first()
        if product is None:
            db.add(Product(**item, active=True))
        else:
            product.name = item["name"]
            product.keywords = item["keywords"]
            product.points_per_unit = item["points_per_unit"]
            product.active = True
    db.commit()


def init_db() -> None:
    create_schema()
    with SessionLocal() as db:
        seed_database(db)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    init_db()
    logger.info("Database ready and seed data applied.")
