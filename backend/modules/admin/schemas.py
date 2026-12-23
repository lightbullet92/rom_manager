from typing import Literal, Optional
from pydantic import BaseModel, Field

class AuthSettingsUpdate(BaseModel):
    allow_local_registration: bool
    session_ttl_hours: int = Field(..., ge=1, le=720)
    domain_enabled: bool
    ldap_url: str = ""
    domain_name: str = ""
    base_dn: str = ""
    admin_group: str = ""
    use_ssl: bool = False

AuthSettingsUpdateRequest = AuthSettingsUpdate

class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=6, max_length=128)
    role: Literal["admin", "user"] = "user"

AdminCreateUserRequest = UserCreateRequest

class UserUpdateRequest(BaseModel):
    role: Optional[Literal["admin", "user"]] = None
    is_active: Optional[bool] = None
    new_password: Optional[str] = Field(default=None, min_length=6, max_length=128)

AdminUpdateUserRequest = UserUpdateRequest

class LdapTestRequest(BaseModel):
    ldap_url: str
    use_ssl: bool = False

class NetworkBr0Update(BaseModel):
    mode: Literal["dhcp", "static"]
    bridge_ports: str = Field(default="enp3s0", min_length=1, max_length=64)
    address: str = ""
    netmask: str = ""
    gateway: str = ""
    dns_nameservers: str = ""

class BrandingUpdate(BaseModel):
    app_title: str = Field(..., min_length=1, max_length=64)
