from datetime import datetime
from pydantic import BaseModel

class UserCreate(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = 'bearer'

class ShortenRequest(BaseModel):
    original_url: str
    custom_alias: str | None = None
    expires_at: datetime | None = None

class ShortenResponse(BaseModel):
    short_code: str
    original_url: str
    short_link: str

class LinkStats(BaseModel):
    original_url: str
    created_at: datetime
    clicks: int
    last_used_at: datetime | None