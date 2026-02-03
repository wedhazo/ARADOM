"""Tests for order service functionality."""
import pytest
from app.models import Order, OrderItem, AuditLog
from app.services.admin_service import update_order_status, get_pending_orders


class TestOrderService:
    """Test order creation and status changes."""
    
    def test_create_order(self, session, sample_user, sample_products):
        """Test creating an order with items."""
        # Create order
        order = Order(
            user_id=sample_user.id,
            status="RECEIVED",
            delivery_method="PICKUP",
            phone="+251911234567",
            confirm_token="test-token-123"
        )
        session.add(order)
        session.commit()
        
        # Add order items
        item = OrderItem(
            order_id=order.id,
            product_id=sample_products[0].id,
            quantity=2,
            unit_price=sample_products[0].price
        )
        session.add(item)
        session.commit()
        
        # Verify order
        assert order.id is not None
        assert order.status == "RECEIVED"
        assert len(order.items) == 1
        assert order.items[0].quantity == 2
    
    def test_update_order_status(self, session, sample_user, admin_id):
        """Test updating order status and audit log creation."""
        # Create order
        order = Order(
            user_id=sample_user.id,
            status="RECEIVED",
            delivery_method="DELIVERY",
            address="123 Test Street",
            phone="+251911234567",
            confirm_token="test-token-456"
        )
        session.add(order)
        session.commit()
        order_id = order.id
        
        # Update status
        updated_order = update_order_status(session, order_id, "CONFIRMED", admin_id)
        
        # Verify status change
        assert updated_order is not None
        assert updated_order.status == "CONFIRMED"
        
        # Verify audit log was created
        audit = session.query(AuditLog).filter_by(
            entity_type="ORDER",
            entity_id=order_id
        ).first()
        
        assert audit is not None
        assert audit.admin_id == admin_id
        assert audit.old_status == "RECEIVED"
        assert audit.new_status == "CONFIRMED"
        assert audit.action == "STATUS_CHANGE"
    
    def test_get_pending_orders(self, session, sample_user):
        """Test fetching pending orders with pagination."""
        # Create multiple orders with different statuses
        statuses = ["RECEIVED", "CONFIRMED", "PROCESSING", "DELIVERED", "CANCELLED"]
        for i, status in enumerate(statuses):
            order = Order(
                user_id=sample_user.id,
                status=status,
                delivery_method="PICKUP",
                phone="+251911234567",
                confirm_token=f"token-{i}"
            )
            session.add(order)
        session.commit()
        
        # Get pending orders (should only include RECEIVED, CONFIRMED, PROCESSING)
        pending_orders, total_pages = get_pending_orders(session, page=1, per_page=10)
        
        assert len(pending_orders) == 3
        assert all(o.status in ["RECEIVED", "CONFIRMED", "PROCESSING"] for o in pending_orders)
    
    def test_order_status_flow(self, session, sample_user, admin_id):
        """Test complete order status flow."""
        # Create order
        order = Order(
            user_id=sample_user.id,
            status="RECEIVED",
            delivery_method="DELIVERY",
            address="456 Test Ave",
            phone="+251911234567",
            confirm_token="flow-test-token"
        )
        session.add(order)
        session.commit()
        order_id = order.id
        
        # Flow: RECEIVED -> CONFIRMED -> READY -> DELIVERED
        for new_status in ["CONFIRMED", "READY", "DELIVERED"]:
            updated = update_order_status(session, order_id, new_status, admin_id)
            assert updated.status == new_status
        
        # Verify all audit logs created
        audits = session.query(AuditLog).filter_by(
            entity_type="ORDER",
            entity_id=order_id
        ).all()
        
        assert len(audits) == 3
