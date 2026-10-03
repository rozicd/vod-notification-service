from datetime import datetime

from pydantic import BaseModel


class Notification(BaseModel):
    """One notification-service's own record of telling a user their content
    finished (or failed) processing — populated from transcoding-service's
    completion event, not by reading its state directly."""

    upload_id: str
    status: str  # "completed" | "failed" — mirrors the transcoding event this notification is about
    message: str
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: list[Notification]
