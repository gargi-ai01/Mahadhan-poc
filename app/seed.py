from sqlalchemy.orm import Session

from app.db import Base, SessionLocal, engine
from app.models import Influencer, Product

INFLUENCERS = [
    {"referral_id": "INF001", "name": "Influencer A"},
    {"referral_id": "INF002", "name": "Influencer B"},
    {"referral_id": "INF003", "name": "Influencer C"},
    {"referral_id": "INF004", "name": "Influencer D"},
    {"referral_id": "INF005", "name": "Influencer E"},
    {"referral_id": "INF006", "name": "Influencer F"},
    {"referral_id": "INF007", "name": "Influencer G"},
    {"referral_id": "INF008", "name": "Influencer H"},
    {"referral_id": "INF009", "name": "Influencer I"},
    {"referral_id": "INF010", "name": "Influencer J"},
    {"referral_id": "INF011", "name": "Influencer K"},
    {"referral_id": "INF012", "name": "Influencer L"},
    {"referral_id": "INF013", "name": "Influencer M"},
    {"referral_id": "INF014", "name": "Influencer N"},
    {"referral_id": "INF015", "name": "Influencer O"},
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
        existing = (
            db.query(Influencer)
            .filter(Influencer.referral_id == item["referral_id"])
            .first()
        )
        if existing:
            existing.name = item["name"]
            existing.active = True
        else:
            db.add(Influencer(**item, active=True))

    for item in PRODUCTS:
        existing = db.query(Product).filter(Product.sku == item["sku"]).first()
        if existing:
            existing.name = item["name"]
            existing.keywords = item["keywords"]
            existing.points_per_unit = item["points_per_unit"]
            existing.active = True
        else:
            db.add(Product(**item, active=True))

    db.commit()


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


def main() -> None:
    init_db()
    print("Database ready and seed data applied.")


if __name__ == "__main__":
    main()
