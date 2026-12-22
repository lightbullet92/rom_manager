from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional

@dataclass
class TaskItem:
    id: str
    device: str
    task_type: str
    description: str
    status: str = "pending"  # pending | running | completed | failed | cancelled
    progress: float = 0.0
    message: str = "В очереди"
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    finished_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "device": self.device,
            "task_type": self.task_type,
            "description": self.description,
            "status": self.status,
            "progress": round(self.progress, 1),
            "message": self.message,
            "created_at": self.created_at,
            "finished_at": self.finished_at,
        }
