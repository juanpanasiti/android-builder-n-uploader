"""Unit and mock integration tests for GoogleDriveUploader."""

from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest
from android_builder.core.uploader import GoogleDriveUploader, UploadResult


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
