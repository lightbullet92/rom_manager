from typing import Literal, Optional
from pydantic import BaseModel, Field

class MountCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=40)
    protocol: Literal["smb", "nfs"]
    source: str
    username: Optional[str] = None
    password: Optional[str] = None
    domain: Optional[str] = None
    options: Optional[str] = None
    auto_mount: bool = True

class MountActionRequest(BaseModel):
    name: str

class MkdirRequest(BaseModel):
    path: str

class CopyIsoRequest(BaseModel):
    source_path: str

class RenameRequest(BaseModel):
    path: str = Field(..., min_length=1)
    new_name: str = Field(..., min_length=1, max_length=255)
