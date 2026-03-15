from datetime import datetime
import pytest
from app.auth_utils import create_token, decode_token, hash_password, verify_password
from app.models import Link, User
from app.routers.links import (
    CODE_LENGTH,
    _can_edit,
    _link_expired,
    generate_short_code,
)

class TestGenerateShortCode:
    def test_length(self):
        code = generate_short_code()
        assert len(code) == CODE_LENGTH

    def test_uniqueness(self):
        codes = {generate_short_code() for _ in range(50)}
        assert len(codes) == 50

class TestLinkExpired:
    def test_not_expired_when_none(self):
        link = Link(expires_at=None)
        assert _link_expired(link) is False

    def test_expired_when_past(self):
        link = Link(expires_at=datetime(2000, 1, 1))
        assert _link_expired(link) is True

    def test_not_expired_when_future(self):
        link = Link(expires_at=datetime(2030, 1, 1))
        assert _link_expired(link) is False

class TestCanEdit:
    def test_no_edit_without_user(self):
        link = Link(user_id=1)
        assert _can_edit(link, None) is False

    def test_edit_when_owner(self):
        link = Link(user_id=1)
        assert _can_edit(link, 1) is True

    def test_no_edit_when_not_owner(self):
        link = Link(user_id=1)
        assert _can_edit(link, 2) is False

class TestAuthUtils:
    def test_hash_and_verify(self):
        hashed = hash_password('pass1')
        assert verify_password('pass1', hashed) is True
        assert verify_password('wrong', hashed) is False

    def test_token_roundtrip(self):
        token = create_token(1)
        assert decode_token(token) == 1

    def test_decode_invalid_returns_none(self):
        assert decode_token('invalid') is None