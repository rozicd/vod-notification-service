from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")

    service_name: str = "notification-service"
    environment: str = "local"

    # AWS / local emulation (LocalStack). No S3 here — notification-service
    # owns no blobs, only the record of what was told to a user.
    aws_region: str = "eu-central-1"
    aws_endpoint_url: str | None = "http://localstack:4566"
    aws_access_key_id: str = "test"
    aws_secret_access_key: str = "test"

    dynamodb_table_name: str = "notification-service-notifications"

    # This service's own subscriber queue on transcoding-service's
    # `transcoding-events` SNS topic — separate from catalog-service's own
    # queue on the same topic (one SQS queue can't deliver a message to two
    # independent consumers). LocalStack's account id is always
    # 000000000000, so the URL is predictable without a runtime lookup, same
    # as the other services' hardcoded queue URLs.
    transcoding_events_queue_url: str = (
        "http://localstack:4566/000000000000/notification-service-transcoding-events"
    )
    sqs_wait_time_seconds: int = 20

    # OpenTelemetry
    otel_exporter_otlp_endpoint: str = "http://jaeger:4317"
    otel_metrics_port: int = 9464


settings = Settings()
