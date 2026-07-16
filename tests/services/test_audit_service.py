import pytest

from services.audit_service import AuditService


def test_audit_failure_is_not_silently_swallowed(temp_db):
    service = AuditService(temp_db)
    with pytest.raises(ValueError, match="有效用户"):
        service.log(0, "delete_record", "detection_records", 1)
