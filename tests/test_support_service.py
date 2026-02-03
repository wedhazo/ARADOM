"""Tests for support ticket service functionality."""
import pytest
from app.models import SupportTicket, AuditLog
from app.services.admin_service import update_ticket_status, get_open_tickets
from app.services.support_service import create_ticket


class TestSupportTicketService:
    """Test support ticket creation and status changes."""
    
    def test_create_support_ticket(self, session, sample_user):
        """Test creating a support ticket."""
        ticket = SupportTicket(
            user_id=sample_user.id,
            type="GENERAL_INQUIRY",
            message="I have a question about my order.",
            status="OPEN"
        )
        session.add(ticket)
        session.commit()
        
        assert ticket.id is not None
        assert ticket.status == "OPEN"
        assert ticket.type == "GENERAL_INQUIRY"
    
    def test_create_ticket_with_attachment(self, session, sample_user):
        """Test creating a support ticket with attachment."""
        ticket = SupportTicket(
            user_id=sample_user.id,
            type="PRESCRIPTION_ISSUE",
            message="Please check my prescription.",
            attachment_file_id="AgACAgIAAxkBAAI...",
            attachment_type="photo",
            status="OPEN"
        )
        session.add(ticket)
        session.commit()
        
        assert ticket.id is not None
        assert ticket.attachment_file_id is not None
        assert ticket.attachment_type == "photo"
    
    def test_update_ticket_status(self, session, sample_user, admin_id):
        """Test updating ticket status and audit log creation."""
        # Create ticket
        ticket = SupportTicket(
            user_id=sample_user.id,
            type="ORDER_ISSUE",
            message="My order is delayed.",
            status="OPEN"
        )
        session.add(ticket)
        session.commit()
        ticket_id = ticket.id
        
        # Update status to IN_PROGRESS
        updated_ticket = update_ticket_status(session, ticket_id, "IN_PROGRESS", admin_id)
        
        assert updated_ticket is not None
        assert updated_ticket.status == "IN_PROGRESS"
        
        # Verify audit log
        audit = session.query(AuditLog).filter_by(
            entity_type="TICKET",
            entity_id=ticket_id
        ).first()
        
        assert audit is not None
        assert audit.admin_id == admin_id
        assert audit.old_status == "OPEN"
        assert audit.new_status == "IN_PROGRESS"
    
    def test_close_ticket(self, session, sample_user, admin_id):
        """Test closing a support ticket."""
        # Create and close ticket
        ticket = SupportTicket(
            user_id=sample_user.id,
            type="GENERAL_INQUIRY",
            message="Quick question.",
            status="OPEN"
        )
        session.add(ticket)
        session.commit()
        
        # Close the ticket
        closed_ticket = update_ticket_status(session, ticket.id, "CLOSED", admin_id)
        
        assert closed_ticket.status == "CLOSED"
    
    def test_get_open_tickets(self, session, sample_user):
        """Test fetching open support tickets."""
        # Create tickets with different statuses
        statuses = ["OPEN", "IN_PROGRESS", "OPEN", "CLOSED", "CLOSED"]
        for i, status in enumerate(statuses):
            ticket = SupportTicket(
                user_id=sample_user.id,
                type=f"TYPE_{i}",
                message=f"Message {i}",
                status=status
            )
            session.add(ticket)
        session.commit()
        
        # Get open tickets (OPEN and IN_PROGRESS)
        open_tickets, total_pages = get_open_tickets(session, page=1, per_page=10)
        
        assert len(open_tickets) == 3
        assert all(t.status in ["OPEN", "IN_PROGRESS"] for t in open_tickets)
    
    def test_ticket_status_flow(self, session, sample_user, admin_id):
        """Test ticket status flow: OPEN -> IN_PROGRESS -> CLOSED."""
        ticket = SupportTicket(
            user_id=sample_user.id,
            type="FLOW_TEST",
            message="Testing status flow.",
            status="OPEN"
        )
        session.add(ticket)
        session.commit()
        ticket_id = ticket.id
        
        # Flow through statuses
        for new_status in ["IN_PROGRESS", "CLOSED"]:
            updated = update_ticket_status(session, ticket_id, new_status, admin_id)
            assert updated.status == new_status
        
        # Verify audit logs
        audits = session.query(AuditLog).filter_by(
            entity_type="TICKET",
            entity_id=ticket_id
        ).all()
        
        assert len(audits) == 2
