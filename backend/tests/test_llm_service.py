import pytest
from unittest.mock import MagicMock, patch
from app.services.llm_service import LLMService


@pytest.fixture
def mock_genai():
    with patch("app.services.llm_service.genai") as mock:
        yield mock


@pytest.fixture
def llm_service(mock_genai):
    with patch("app.services.llm_service.settings") as mock_settings:
        mock_settings.gemini_api_key = "test-key"
        service = LLMService()
        return service


def test_generate_returns_text(llm_service):
    llm_service.model.generate_content.return_value = MagicMock(text="Generated text")

    result = llm_service.generate("Test prompt")

    assert result == "Generated text"
    llm_service.model.generate_content.assert_called_once()


def test_generate_json_parses_response(llm_service):
    llm_service.model.generate_content.return_value = MagicMock(
        text='{"key": "value", "number": 42}'
    )

    result = llm_service.generate_json("Test prompt")

    assert result == {"key": "value", "number": 42}


def test_generate_json_handles_markdown_wrapper(llm_service):
    llm_service.model.generate_content.return_value = MagicMock(
        text='```json\n{"key": "value"}\n```'
    )

    result = llm_service.generate_json("Test prompt")

    assert result == {"key": "value"}


def test_generate_retries_on_failure(llm_service):
    llm_service.model.generate_content.side_effect = [
        Exception("Temporary error"),
        MagicMock(text="Success")
    ]

    result = llm_service.generate("Test prompt")

    assert result == "Success"
    assert llm_service.model.generate_content.call_count == 2


def test_generate_raises_after_max_retries(llm_service):
    llm_service.model.generate_content.side_effect = Exception("Persistent error")

    with pytest.raises(Exception):
        llm_service.generate("Test prompt", max_retries=3)

    assert llm_service.model.generate_content.call_count == 3
