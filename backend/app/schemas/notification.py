from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


NotificationType = Literal[
    "risk",
    "audit",
    "overdue",
    "vendor",
    "duplicates",
    "model",
    "system",
]

NotificationSeverity = Literal["critical", "warning", "info", "success"]


class NotificationItem(BaseModel):
    id: str
    type: NotificationType
    severity: NotificationSeverity
    title: str
    message: str
    count: int = 0
    action_path: str | None = None
    created_at: datetime | None = None


class NotificationFeed(BaseModel):
    generated_at: datetime
    total: int
    critical_count: int
    warning_count: int
    info_count: int
    success_count: int
    items: list[NotificationItem] = Field(default_factory=list)
