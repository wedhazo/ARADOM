"""Pytest configuration and fixtures for Aradom bot tests."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.models import User, Product, Order, OrderItem, SupportTicket, RefillRequest, AuditLog


@pytest.fixture(scope="function")
def engine():
    """Create an in-memory SQLite engine for each test."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def session(engine):
    """Create a new database session for each test."""
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def sample_user(session):
    """Create a sample user for tests."""
    user = User(
        telegram_id=123456789,
        username="testuser",
        full_name="Test User"
    )
    session.add(user)
    session.commit()
    return user


@pytest.fixture
def sample_products(session):
    """Create sample products for tests."""
    products = [
        Product(
            sku="PARA500",
            name="Paracetamol 500mg",
            category="Pain Relief",
            price=25.00,
            currency="ETB",
            in_stock=True,
            requires_prescription=False,
            description="For headache and fever."
        ),
        Product(
            sku="AMOX500",
            name="Amoxicillin 500mg",
            category="Antibiotics",
            price=85.00,
            currency="ETB",
            in_stock=True,
            requires_prescription=True,
            description="Broad-spectrum antibiotic."
        ),
        Product(
            sku="VICK",
            name="Vicks VapoRub 50g",
            category="Cold & Flu",
            price=75.00,
            currency="ETB",
            in_stock=False,
            requires_prescription=False,
            description="For cough and congestion."
        ),
        Product(
            sku="OMEP20",
            name="Omeprazole 20mg",
            category="Digestive",
            price=80.00,
            currency="ETB",
            in_stock=True,
            requires_prescription=True,
            description="For stomach acid."
        ),
        Product(
            sku="VITC1000",
            name="Vitamin C 1000mg",
            category="Vitamins",
            price=55.00,
            currency="ETB",
            in_stock=True,
            requires_prescription=False,
            description="Immune booster."
        ),
    ]
    for p in products:
        session.add(p)
    session.commit()
    return products


@pytest.fixture
def admin_id():
    """Return a test admin ID."""
    return 999999999
