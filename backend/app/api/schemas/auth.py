from datetime import datetime
from typing import Annotated

from email_validator import EmailNotValidError, validate_email
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator


def _email_local_ok(v: str) -> str:
    """Validate email format while allowing special-use/reserved domains
    (e.g. `.test`, `.local`) commonly used in local development."""
    try:
        result = validate_email(v, test_environment=True)
        return result.normalized
    except EmailNotValidError as e:
        domain = v.lower().rsplit("@", 1)[-1] if "@" in v else ""
        if domain.endswith(".local"):
            # RFC 6762 mDNS names (e.g. `user@host.local`) are valid locally.
            return v
        raise ValueError(str(e)) from e


LocalEmailStr = Annotated[str, AfterValidator(_email_local_ok)]

# bcrypt only considers the first 72 bytes of a password; longer inputs raise
# in bcrypt 5. Reject them at the API boundary with a normal 422 instead.
MAX_PASSWORD_BYTES = 72
MAX_INTERESTS = 50
MAX_INTEREST_LENGTH = 100
# Mirrors the DIGEST_MAX_ARTICLES ceiling enforced by the pipeline.
MAX_DIGEST_ARTICLES = 50


def _bcrypt_password_ok(v: str) -> str:
    if len(v.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError(
            f"Password must be at most {MAX_PASSWORD_BYTES} bytes when UTF-8 encoded"
        )
    return v


BcryptPassword = Annotated[str, AfterValidator(_bcrypt_password_ok)]


def _normalize_interests(values: list[str]) -> list[str]:
    """Strip, deduplicate, bound, and length-check interest entries."""
    result: list[str] = []
    seen: set[str] = set()
    for raw in values:
        value = str(raw).strip()
        if not value:
            continue
        if len(value) > MAX_INTEREST_LENGTH:
            raise ValueError(
                f"Each interest must be at most {MAX_INTEREST_LENGTH} characters"
            )
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    if len(result) > MAX_INTERESTS:
        raise ValueError(f"At most {MAX_INTERESTS} interests are allowed")
    return result


class UserRegister(BaseModel):
    email: LocalEmailStr
    password: BcryptPassword = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=255)

    @field_validator("name")
    @classmethod
    def name_stripped(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Name is required")
        return s


class UserLogin(BaseModel):
    email: LocalEmailStr
    password: BcryptPassword = Field(min_length=1, max_length=128)


class TokenPairOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshTokenIn(BaseModel):
    refresh_token: str


class UserMeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str | None = None
    role: str
    status: str
    digest_subscribed: bool
    digest_frequency: str
    digest_max_articles: int
    interests: list[str]
    email_verified: bool
    last_login_at: datetime | None = None
    created_at: datetime


class UserUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    interests: list[str] | None = None
    preferred_language: str | None = Field(None, max_length=10)

    @field_validator("interests")
    @classmethod
    def interests_bounded(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return v
        return _normalize_interests(v)


class SubscriptionUpdate(BaseModel):
    digest_subscribed: bool | None = None
    digest_frequency: str | None = Field(None, max_length=20)
    digest_max_articles: int | None = Field(None, ge=1, le=MAX_DIGEST_ARTICLES)


class PasswordChange(BaseModel):
    current_password: BcryptPassword
    new_password: BcryptPassword = Field(min_length=8, max_length=128)
