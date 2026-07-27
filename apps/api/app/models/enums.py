from enum import Enum


class StringEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class SupplierStatus(StringEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    UNDER_REVIEW = "under_review"
    SUSPENDED = "suspended"


class DocumentProcessingStatus(StringEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"


class ExtractionStatus(StringEnum):
    EXTRACTED = "extracted"
    FALLBACK_USED = "fallback_used"
    FAILED = "failed"


class EventSeverity(StringEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EventStatus(StringEnum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    PENDING_APPROVAL = "pending_approval"
    RESOLVED = "resolved"
    CLOSED = "closed"


class RecommendationUrgency(StringEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    IMMEDIATE = "immediate"


class RecommendationStatus(StringEnum):
    PROPOSED = "proposed"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    MORE_EVIDENCE_REQUESTED = "more_evidence_requested"
    EXECUTED = "executed"
    CLOSED = "closed"


class ApprovalDecision(StringEnum):
    APPROVED = "approved"
    REJECTED = "rejected"
    MORE_EVIDENCE_REQUESTED = "more_evidence_requested"


class ActorType(StringEnum):
    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"
    INTEGRATION = "integration"
