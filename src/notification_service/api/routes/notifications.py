from fastapi import APIRouter, HTTPException, Query, status

from notification_service.schemas import Notification, NotificationListResponse
from notification_service.services import notifications as notifications_service

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=NotificationListResponse)
def list_notifications(limit: int = Query(50, le=100)) -> NotificationListResponse:
    try:
        items = notifications_service.list_notifications(limit=limit)
    except notifications_service.NotificationStorageError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return NotificationListResponse(items=items)


@router.get("/{upload_id}", response_model=Notification)
def get_notification(upload_id: str) -> Notification:
    try:
        notification = notifications_service.get_notification(upload_id)
    except notifications_service.NotificationStorageError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    if notification is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="notification not found")
    return notification
