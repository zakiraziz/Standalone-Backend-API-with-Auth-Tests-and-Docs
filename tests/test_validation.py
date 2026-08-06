import pytest
from pydantic import ValidationError

from z2.validation.schemas import NoteCreate, NoteUpdate, UserCreate


class TestUserCreateValidation:
    def test_valid_user_create(self):
        data = UserCreate(username="validuser", email="valid@example.com", password="Validpass1")
        assert data.username == "validuser"
        assert data.email == "valid@example.com"

    def test_username_too_short(self):
        with pytest.raises(ValidationError):
            UserCreate(username="ab", email="valid@example.com", password="Validpass1")

    def test_username_too_long(self):
        with pytest.raises(ValidationError):
            UserCreate(username="a" * 51, email="valid@example.com", password="Validpass1")

    def test_username_invalid_chars(self):
        with pytest.raises(ValidationError):
            UserCreate(username="invalid user!", email="valid@example.com", password="Validpass1")

    def test_password_too_short(self):
        with pytest.raises(ValidationError):
            UserCreate(username="validuser", email="valid@example.com", password="Short1")

    def test_password_no_uppercase(self):
        with pytest.raises(ValidationError):
            UserCreate(username="validuser", email="valid@example.com", password="validpass1")

    def test_password_no_lowercase(self):
        with pytest.raises(ValidationError):
            UserCreate(username="validuser", email="valid@example.com", password="VALIDPASS1")

    def test_password_no_digit(self):
        with pytest.raises(ValidationError):
            UserCreate(username="validuser", email="valid@example.com", password="Validpass")

    def test_invalid_email(self):
        with pytest.raises(ValidationError):
            UserCreate(username="validuser", email="not-an-email", password="Validpass1")


class TestNoteCreateValidation:
    def test_valid_note_create(self):
        data = NoteCreate(title="My Note", content="Some content here")
        assert data.title == "My Note"
        assert data.content == "Some content here"

    def test_empty_title(self):
        with pytest.raises(ValidationError):
            NoteCreate(title="", content="Some content")

    def test_whitespace_only_title(self):
        with pytest.raises(ValidationError):
            NoteCreate(title="   ", content="Some content")

    def test_empty_content(self):
        with pytest.raises(ValidationError):
            NoteCreate(title="My Note", content="")

    def test_whitespace_only_content(self):
        with pytest.raises(ValidationError):
            NoteCreate(title="My Note", content="   ")

    def test_title_too_long(self):
        with pytest.raises(ValidationError):
            NoteCreate(title="a" * 201, content="Content")


class TestNoteUpdateValidation:
    def test_valid_note_update(self):
        data = NoteUpdate(title="Updated Title")
        assert data.title == "Updated Title"
        assert data.content is None

    def test_partial_update_content_only(self):
        data = NoteUpdate(content="New content")
        assert data.content == "New content"
        assert data.title is None

    def test_whitespace_only_title_update(self):
        with pytest.raises(ValidationError):
            NoteUpdate(title="   ")

    def test_whitespace_only_content_update(self):
        with pytest.raises(ValidationError):
            NoteUpdate(content="   ")

    def test_empty_update_rejected(self):
        with pytest.raises(ValidationError):
            NoteUpdate()

    def test_title_too_long_update(self):
        with pytest.raises(ValidationError):
            NoteUpdate(title="a" * 201)

    def test_content_too_long_update(self):
        with pytest.raises(ValidationError):
            NoteUpdate(content="a" * 100001)


class TestNoteCreateContentLimit:
    def test_content_too_long_rejected(self):
        with pytest.raises(ValidationError):
            NoteCreate(title="My Note", content="a" * 100001)
