import logging
from datetime import UTC, datetime

from botocore.exceptions import BotoCoreError, ClientError
from opentelemetry import metrics

from notification_service.clients.aws import get_dynamodb_resource
from notification_service.config import settings
from notification_service.schemas import Notification

logger = logging.getLogger(__name__)

_meter = metrics.get_meter(__name__)
_notifications_sent_total = _meter.create_counter(
    "notifications_sent_total",
    unit="1",
    description="Number of transcoding.completed/.failed events turned into a notification, by outcome",
)


class NotificationStorageError(Exception):
    """Reading from/writing to DynamoDB failed."""


def ingest_transcoding_event(event: dict) -> None:
    """Build and persist this event's notification from a transcoding-service
    `transcoding.completed`/`transcoding.failed` message. Called by the SQS
    worker (worker.py), not from any API route.

    There is no real delivery channel yet (email/push/etc.) — "notifying"
    today means persisting a queryable record and logging it. Idempotent by
    construction: a `put_item` keyed by `upload_id`, so a redelivered event
    (or a later "completed" following an earlier "failed" retry) just
    overwrites the same item with the latest outcome, same pattern as
    catalog-service's own event ingestion.
    """
    notification = _from_transcoding_event(event)
    table = get_dynamodb_resource().Table(settings.dynamodb_table_name)
    try:
        table.put_item(Item=_to_item(notification))
    except (BotoCoreError, ClientError) as exc:
        logger.exception("failed to persist notification for upload %s", notification.upload_id)
        _notifications_sent_total.add(1, {"status": "storage_error"})
        raise NotificationStorageError("failed to persist notification") from exc

    logger.info("notification for upload_id=%s: %s", notification.upload_id, notification.message)
    _notifications_sent_total.add(1, {"status": notification.status})


def get_notification(upload_id: str) -> Notification | None:
    table = get_dynamodb_resource().Table(settings.dynamodb_table_name)
    try:
        item = table.get_item(Key={"upload_id": upload_id}).get("Item")
    except (BotoCoreError, ClientError) as exc:
        logger.exception("failed to read notification %s", upload_id)
        raise NotificationStorageError("failed to read notification") from exc
    return _from_item(item) if item is not None else None


def list_notifications(*, limit: int = 50) -> list[Notification]:
    # Plain `scan`, no cursor pagination — acceptable at this project's
    # local-dev data scale (same caveat as catalog-service's own scan-based
    # `list_entries`); revisit together if either ever needs to handle real
    # data volumes.
    table = get_dynamodb_resource().Table(settings.dynamodb_table_name)
    try:
        response = table.scan(Limit=limit)
    except (BotoCoreError, ClientError) as exc:
        logger.exception("failed to list notifications")
        raise NotificationStorageError("failed to list notifications") from exc
    return [_from_item(item) for item in response.get("Items", [])]


def _from_transcoding_event(event: dict) -> Notification:
    upload_id = event["upload_id"]
    status = event["status"]
    if status == "completed":
        message = f"Your upload {upload_id} has finished processing and is ready to watch."
    else:
        failure_reason = event.get("failure_reason") or "unknown error"
        message = f"Your upload {upload_id} failed processing: {failure_reason}"
    return Notification(upload_id=upload_id, status=status, message=message, created_at=datetime.now(UTC))


def _to_item(notification: Notification) -> dict:
    return {
        "upload_id": notification.upload_id,
        "status": notification.status,
        "message": notification.message,
        "created_at": notification.created_at.isoformat(),
    }


def _from_item(item: dict) -> Notification:
    return Notification(
        upload_id=item["upload_id"],
        status=item["status"],
        message=item["message"],
        created_at=item["created_at"],
    )
