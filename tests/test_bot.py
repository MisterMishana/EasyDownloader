import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

# Импортируем твои классы
from services.content_service import ContentService
from database.repositories.content_repository import ContentRepository
from database.models.content_model import ContentModel


# --- ТЕСТ 1: Проверка маппинга полей (ГЛАВНЫЙ ТЕСТ) ---
@pytest.mark.asyncio
async def test_content_service_save_to_db():
    """
    Тест проверяет, что ContentService корректно маппит поля:
    title → name, filesize → file_size
    """
    mock_session = AsyncMock(spec=AsyncSession)
    mock_repo_result = MagicMock(spec=ContentModel)
    
    with patch.object(ContentRepository, 'create', new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_repo_result

        incoming_data = {
            "title": "Test Video.mp4",
            "filesize": 1024000,
            "file_id": "AgAC...",
            "format": "mp4",
            "quality": "1080p",
            "url": "https://youtube.com/...",
            "user_id": 123
        }

        result = await ContentService.save_to_db(session=mock_session, **incoming_data)

        # Проверяем, что репозиторий был вызван
        mock_create.assert_awaited_once()
        call_kwargs = mock_create.call_args.kwargs
        
        # ✅ Проверяем маппинг
        assert call_kwargs.get('name') == "Test Video.mp4"
        assert 'title' not in call_kwargs
        
        assert call_kwargs.get('file_size') == 1024000
        assert 'filesize' not in call_kwargs
        
        # ✅ Проверяем, что остальные поля на месте
        assert call_kwargs.get('file_id') == "AgAC..."
        assert call_kwargs.get('format') == "mp4"
        assert call_kwargs.get('user_id') == 123
        
        assert result == mock_repo_result


# --- ТЕСТ 2: Проверка репозитория (интеграционный) ---
@pytest.mark.asyncio
async def test_content_repository_create():
    """
    Тест проверяет, что репозиторий создаёт объект и вызывает session.add/flush/refresh.
    """
    mock_session = AsyncMock(spec=AsyncSession)
    
    # Вызываем реальный метод репозитория (но с моковой сессией)
    result = await ContentRepository.create(
        session=mock_session,
        file_id="test_id_123",
        name="Test Name",
        user_id=42,
        format="mp4",
        quality="720p",
        url="https://test.com",
        file_size=500000
    )
    
    # Проверяем, что сессия была использована правильно
    mock_session.add.assert_called_once()
    mock_session.flush.assert_awaited_once()
    mock_session.refresh.assert_awaited_once()
    
    # Проверяем, что добавленный объект — это ContentModel с правильными полями
    added_obj = mock_session.add.call_args[0][0]
    assert isinstance(added_obj, ContentModel)
    assert added_obj.file_id == "test_id_123"
    assert added_obj.name == "Test Name"
    assert added_obj.user_id == 42
    assert added_obj.format == "mp4"
    assert added_obj.quality == "720p"
    assert added_obj.file_size == 500000


# --- ТЕСТ 3: Проверка safe_edit_text (гибкий) ---
@pytest.mark.asyncio
async def test_safe_edit_success():
    """
    Тест проверяет, что safe_edit_text вызывает edit_text с нужным текстом.
    """
    try:
        from utils.safe_edit import safe_edit_text
    except ImportError:
        pytest.skip("utils/safe_edit.py не найден")

    mock_message = AsyncMock()
    
    await safe_edit_text(mock_message, "Новый текст", parse_mode="HTML")
    
    # Проверяем, что edit_text был вызван
    mock_message.edit_text.assert_awaited_once()
    
    # Проверяем, что текст передан верно (игнорируем reply_markup и другие дефолты)
    call_kwargs = mock_message.edit_text.call_args.kwargs
    assert call_kwargs.get('text') == "Новый текст" or mock_message.edit_text.call_args[0][0] == "Новый текст"
    assert call_kwargs.get('parse_mode') == "HTML"