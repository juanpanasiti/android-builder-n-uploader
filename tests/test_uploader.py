"""Unit and mock integration tests for GoogleDriveUploader."""

from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest
from android_builder.core.uploader import FOLDER_MIMETYPE, GoogleDriveUploader, UploadResult


def test_uploader_init_missing_credentials(tmp_path: Path) -> None:
    uploader = GoogleDriveUploader(folder_id="folder_123", credentials_file=tmp_path / "missing.json")
    with pytest.raises(FileNotFoundError):
        uploader.get_drive_service()


@patch("android_builder.core.uploader.Credentials.from_authorized_user_file")
@patch("android_builder.core.uploader.build")
def test_uploader_oauth_token_success(mock_build, mock_oauth_creds, tmp_path: Path) -> None:
    token_file = tmp_path / "token.json"
    token_file.write_text('{"token": "mock"}')

    mock_creds_instance = MagicMock()
    mock_creds_instance.valid = True
    mock_oauth_creds.return_value = mock_creds_instance

    uploader = GoogleDriveUploader(folder_id="folder_123", oauth_token_file=token_file)
    service, auth_type = uploader.get_drive_service()

    assert "OAuth 2.0 (User Token)" in auth_type
    mock_oauth_creds.assert_called_once()


@patch("android_builder.core.uploader.Credentials.from_authorized_user_file")
@patch("android_builder.core.uploader.build")
def test_uploader_oauth_token_refresh(mock_build, mock_oauth_creds, tmp_path: Path) -> None:
    token_file = tmp_path / "token.json"
    token_file.write_text('{"token": "mock"}')

    mock_creds_instance = MagicMock()
    mock_creds_instance.valid = False
    mock_creds_instance.expired = True
    mock_creds_instance.refresh_token = "mock_refresh"
    mock_creds_instance.to_json.return_value = '{"token": "refreshed"}'
    mock_oauth_creds.return_value = mock_creds_instance

    uploader = GoogleDriveUploader(folder_id="folder_123", oauth_token_file=token_file)
    service, auth_type = uploader.get_drive_service()

    assert "OAuth 2.0 (Refreshed Token)" in auth_type
    mock_creds_instance.refresh.assert_called_once()


@patch("android_builder.core.uploader.service_account.Credentials.from_service_account_file")
@patch("android_builder.core.uploader.build")
def test_upload_apk_success_service_account(mock_build, mock_creds, tmp_path: Path) -> None:
    # Setup files
    creds_file = tmp_path / "service_account.json"
    creds_file.write_text('{"type": "service_account"}')

    apk_file = tmp_path / "baby-care-v1.3.0.apk"
    apk_file.write_bytes(b"mock apk content" * 100)

    # Mock Drive Service
    mock_service = MagicMock()
    mock_build.return_value = mock_service

    mock_request = MagicMock()
    # First chunk progress, second chunk complete
    mock_status = MagicMock()
    mock_status.progress.return_value = 0.5
    mock_request.next_chunk.side_effect = [
        (mock_status, None),
        (None, {"id": "drive_file_id_999", "webViewLink": "https://drive.google.com/file/d/999/view", "size": "1600"}),
    ]
    mock_service.files().create.return_value = mock_request

    uploader = GoogleDriveUploader(folder_id="folder_abc", credentials_file=creds_file)
    progress_calls = []

    result = uploader.upload_apk(
        apk_path=apk_file,
        progress_callback=lambda p: progress_calls.append(p),
    )

    assert result.file_id == "drive_file_id_999"
    assert result.web_view_link == "https://drive.google.com/file/d/999/view"
    assert 50.0 in progress_calls
    assert 100.0 in progress_calls
    create_kwargs = mock_service.files().create.call_args.kwargs
    assert create_kwargs["body"]["parents"] == ["folder_abc"]
    assert mock_service.files().list.called is False


def test_get_or_create_folder_reuses_existing() -> None:
    mock_service = MagicMock()
    mock_service.files().list().execute.return_value = {
        "files": [{"id": "existing_sub_1", "name": "Baby Care"}]
    }
    uploader = GoogleDriveUploader(folder_id="root_folder")
    logs: list[str] = []

    folder_id = uploader.get_or_create_folder(mock_service, "Baby Care", log_callback=logs.append)

    assert folder_id == "existing_sub_1"
    mock_service.files().create.assert_not_called()
    list_kwargs = mock_service.files().list.call_args.kwargs
    assert list_kwargs["supportsAllDrives"] is True
    assert list_kwargs["includeItemsFromAllDrives"] is True
    assert list_kwargs["orderBy"] == "createdTime"
    assert "trashed = false" in list_kwargs["q"]
    assert f"mimeType = '{FOLDER_MIMETYPE}'" in list_kwargs["q"]
    assert "'root_folder' in parents" in list_kwargs["q"]
    assert "name = 'Baby Care'" in list_kwargs["q"]
    assert any("existing" in msg.lower() for msg in logs)


def test_get_or_create_folder_creates_when_missing() -> None:
    mock_service = MagicMock()
    mock_service.files().list().execute.return_value = {"files": []}
    mock_service.files().create().execute.return_value = {"id": "new_sub_2", "name": "galicare"}
    uploader = GoogleDriveUploader(folder_id="root_folder")
    logs: list[str] = []

    folder_id = uploader.get_or_create_folder(mock_service, "  galicare  ", log_callback=logs.append)

    assert folder_id == "new_sub_2"
    create_kwargs = mock_service.files().create.call_args.kwargs
    assert create_kwargs["body"] == {
        "name": "galicare",
        "mimeType": FOLDER_MIMETYPE,
        "parents": ["root_folder"],
    }
    assert create_kwargs["supportsAllDrives"] is True
    assert any("created" in msg.lower() for msg in logs)


def test_get_or_create_folder_escapes_special_characters() -> None:
    mock_service = MagicMock()
    mock_service.files().list().execute.return_value = {
        "files": [{"id": "escaped_id", "name": r"Kid's \App"}]
    }
    uploader = GoogleDriveUploader(folder_id="root's_id")

    folder_id = uploader.get_or_create_folder(mock_service, r"Kid's \App")

    assert folder_id == "escaped_id"
    list_kwargs = mock_service.files().list.call_args.kwargs
    assert r"name = 'Kid\'s \\App'" in list_kwargs["q"]
    assert r"'root\'s_id' in parents" in list_kwargs["q"]


def test_get_or_create_folder_rejects_blank_name() -> None:
    mock_service = MagicMock()
    uploader = GoogleDriveUploader(folder_id="root_folder")
    with pytest.raises(ValueError):
        uploader.get_or_create_folder(mock_service, "   ")


@patch("android_builder.core.uploader.service_account.Credentials.from_service_account_file")
@patch("android_builder.core.uploader.build")
def test_upload_apk_with_subfolder_uses_resolved_parent(mock_build, mock_creds, tmp_path: Path) -> None:
    creds_file = tmp_path / "service_account.json"
    creds_file.write_text('{"type": "service_account"}')

    apk_file = tmp_path / "baby-care-v1.3.0.apk"
    apk_file.write_bytes(b"mock apk content")

    mock_service = MagicMock()
    mock_build.return_value = mock_service
    mock_service.files().list().execute.return_value = {"files": []}

    mock_folder_create = MagicMock()
    mock_folder_create.execute.return_value = {"id": "sub_created_42", "name": "Baby Care"}

    mock_upload_request = MagicMock()
    mock_upload_request.next_chunk.return_value = (
        None,
        {"id": "file_42", "webViewLink": "https://drive.google.com/file/d/42/view", "size": "16"},
    )
    mock_service.files().create.side_effect = [mock_folder_create, mock_upload_request]

    uploader = GoogleDriveUploader(folder_id="folder_root", credentials_file=creds_file)
    result = uploader.upload_apk(apk_path=apk_file, subfolder_name="Baby Care")

    assert result.file_id == "file_42"
    assert mock_service.files().create.call_count == 2
    first_call_kwargs = mock_service.files().create.call_args_list[0].kwargs
    second_call_kwargs = mock_service.files().create.call_args_list[1].kwargs
    assert first_call_kwargs["body"] == {
        "name": "Baby Care",
        "mimeType": FOLDER_MIMETYPE,
        "parents": ["folder_root"],
    }
    assert second_call_kwargs["body"]["parents"] == ["sub_created_42"]
