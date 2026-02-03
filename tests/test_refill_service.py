"""Tests for refill request service functionality."""
import pytest
from app.models import RefillRequest, AuditLog
from app.services.admin_service import update_refill_status, get_pending_refills


class TestRefillService:
    """Test refill request creation and status changes."""
    
    def test_create_refill_request(self, session, sample_user):
        """Test creating a refill request with photo file_id."""
        refill = RefillRequest(
            user_id=sample_user.id,
            medication_name="Metformin 500mg",
            quantity="30 tablets",
            prescription_file_id="AgACAgIAAxkBAAI...",  # Telegram file_id
            patient_name="Test Patient",
            phone="+251911234567",
            delivery_method="PICKUP",
            status="PENDING"
        )
        session.add(refill)
        session.commit()
        
        # Verify refill
        assert refill.id is not None
        assert refill.status == "PENDING"
        assert refill.prescription_file_id is not None
        assert refill.medication_name == "Metformin 500mg"
    
    def test_create_refill_without_photo(self, session, sample_user):
        """Test creating a refill request without prescription photo."""
        refill = RefillRequest(
            user_id=sample_user.id,
            medication_name="Paracetamol 500mg",
            quantity="20 tablets",
            prescription_file_id=None,  # No photo
            patient_name="Test Patient",
            phone="+251911234567",
            delivery_method="DELIVERY",
            status="PENDING"
        )
        session.add(refill)
        session.commit()
        
        assert refill.id is not None
        assert refill.prescription_file_id is None
    
    def test_update_refill_status(self, session, sample_user, admin_id):
        """Test updating refill status and audit log creation."""
        # Create refill
        refill = RefillRequest(
            user_id=sample_user.id,
            medication_name="Amoxicillin 500mg",
            quantity="21 capsules",
            prescription_file_id="test_file_id_123",
            patient_name="Test Patient",
            phone="+251911234567",
            delivery_method="PICKUP",
            status="PENDING"
        )
        session.add(refill)
        session.commit()
        refill_id = refill.id
        
        # Update status
        updated_refill = update_refill_status(session, refill_id, "APPROVED", admin_id)
        
        # Verify status change
        assert updated_refill is not None
        assert updated_refill.status == "APPROVED"
        
        # Verify audit log was created
        audit = session.query(AuditLog).filter_by(
            entity_type="REFILL",
            entity_id=refill_id
        ).first()
        
        assert audit is not None
        assert audit.admin_id == admin_id
        assert audit.old_status == "PENDING"
        assert audit.new_status == "APPROVED"
    
    def test_get_pending_refills(self, session, sample_user):
        """Test fetching pending refill requests."""
        # Create refills with different statuses
        statuses = ["PENDING", "PENDING", "APPROVED", "REJECTED", "DELIVERED"]
        for i, status in enumerate(statuses):
            refill = RefillRequest(
                user_id=sample_user.id,
                medication_name=f"Medicine {i}",
                quantity="10",
                patient_name="Test Patient",
                phone="+251911234567",
                delivery_method="PICKUP",
                status=status
            )
            session.add(refill)
        session.commit()
        
        # Get pending refills
        pending_refills, total_pages = get_pending_refills(session, page=1, per_page=10)
        
        assert len(pending_refills) == 2
        assert all(r.status == "PENDING" for r in pending_refills)
    
    def test_refill_status_flow(self, session, sample_user, admin_id):
        """Test complete refill status flow."""
        # Create refill
        refill = RefillRequest(
            user_id=sample_user.id,
            medication_name="Test Medicine",
            quantity="15",
            prescription_file_id="file_id_flow_test",
            patient_name="Flow Test Patient",
            phone="+251911234567",
            delivery_method="DELIVERY",
            status="PENDING"
        )
        session.add(refill)
        session.commit()
        refill_id = refill.id
        
        # Flow: PENDING -> APPROVED -> READY -> DELIVERED
        for new_status in ["APPROVED", "READY", "DELIVERED"]:
            updated = update_refill_status(session, refill_id, new_status, admin_id)
            assert updated.status == new_status
        
        # Verify all audit logs created
        audits = session.query(AuditLog).filter_by(
            entity_type="REFILL",
            entity_id=refill_id
        ).all()
        
        assert len(audits) == 3
