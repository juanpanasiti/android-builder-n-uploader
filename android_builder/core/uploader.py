"""Google Drive uploader for Android APK artifacts supporting OAuth 2.0 and Service Account credentials."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
import sys

from google.auth.transport.requests import Request
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

DRIVE_SCOPES = [
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/drive",
]
APK_MIMETYPE = "application/vnd.android.package-archive"
FOLDER_MIMETYPE = "application/vnd.google-apps.folder"


@dataclass
class UploadResult:
    """Outcome of Google Drive upload."""

    file_id: str
    file_name: str
    web_view_link: str | None = None
    web_content_link: str | None = None
    size_bytes: int | None = None


class GoogleDriveUploader:
    """Uploads APK files to Google Drive folder using OAuth 2.0 or Service Account authentication."""

    def __init__(
        self,
        folder_id: str,
        credentials_file: Path | str | None = None,
        oauth_client_file: Path | str | None = None,
        oauth_token_file: Path | str | None = None,
    ) -> None:
        self.folder_id = folder_id.strip()
        self.credentials_file = Path(credentials_file).expanduser().resolve() if credentials_file else None
        self.oauth_client_file = Path(oauth_client_file).expanduser().resolve() if oauth_client_file else None
        self.oauth_token_file = Path(oauth_token_file).expanduser().resolve() if oauth_token_file else None

    def get_credentials(self, log_callback: Callable[[str], None] | None = None):
        """Resolve valid Google credentials (OAuth User token -> OAuth Client Flow -> Service Account)."""
        def emit(msg: str) -> None:
            if log_callback is not None:
                log_callback(msg)

        # 1. Check existing OAuth token.json
        if self.oauth_token_file and self.oauth_token_file.is_file():
            try:
                creds = Credentials.from_authorized_user_file(str(self.oauth_token_file), scopes=DRIVE_SCOPES)
                if creds and creds.valid:
                    return creds, "OAuth 2.0 (User Token)"
                if creds and creds.expired and creds.refresh_token:
                    emit("Refreshing expired Google Drive OAuth token...")
                    creds.refresh(Request())
                    self.oauth_token_file.parent.mkdir(parents=True, exist_ok=True)
                    self.oauth_token_file.write_text(creds.to_json())
                    return creds, "OAuth 2.0 (Refreshed Token)"
            except Exception as e:
                emit(f"Warning: Failed to load existing token.json: {e}")

        # 2. Check OAuth client_secret.json (Interactive flow)
        if self.oauth_client_file and self.oauth_client_file.is_file():
            emit("Starting Google Drive OAuth login in browser...")
            flow = InstalledAppFlow.from_client_secrets_file(str(self.oauth_client_file), scopes=DRIVE_SCOPES)
            creds = flow.run_local_server(port=0)
            if self.oauth_token_file:
                self.oauth_token_file.parent.mkdir(parents=True, exist_ok=True)
                self.oauth_token_file.write_text(creds.to_json())
                emit(f"Saved OAuth credentials to: {self.oauth_token_file}")
            return creds, "OAuth 2.0 (User Login)"

        # 3. Fallback to Service Account JSON
        if self.credentials_file and self.credentials_file.is_file():
            creds = service_account.Credentials.from_service_account_file(
                str(self.credentials_file),
                scopes=DRIVE_SCOPES,
            )
            return creds, f"Service Account ({self.credentials_file.name})"

        raise FileNotFoundError(
            "No valid Google Drive authentication credentials found.\n"
            "Please provide an OAuth client_secret.json, token.json, or service_account.json."
        )

    def login_oauth(self, log_callback: Callable[[str], None] | None = None) -> bool:
        """Explicitly perform OAuth 2.0 browser login and save token.json."""
        if not self.oauth_client_file or not self.oauth_client_file.is_file():
            raise FileNotFoundError(f"OAuth client file not found: {self.oauth_client_file}")

        flow = InstalledAppFlow.from_client_secrets_file(str(self.oauth_client_file), scopes=DRIVE_SCOPES)
        creds = flow.run_local_server(port=0)
        if self.oauth_token_file:
            self.oauth_token_file.parent.mkdir(parents=True, exist_ok=True)
            self.oauth_token_file.write_text(creds.to_json())
        return True

    def get_drive_service(self, log_callback: Callable[[str], None] | None = None):
        """Initialize Google Drive API v3 resource."""
        creds, auth_type = self.get_credentials(log_callback=log_callback)
        service = build("drive", "v3", credentials=creds, cache_discovery=False)
        return service, auth_type

    def test_connection(self) -> tuple[bool, str]:
        """Test Google Drive authentication and folder access.

        Returns (success, message_or_error).
        """
        try:
            service, auth_type = self.get_drive_service()
            folder_info = service.files().get(
                fileId=self.folder_id,
                fields="id, name, mimeType",
                supportsAllDrives=True,
            ).execute()
            folder_name = folder_info.get("name", self.folder_id)
            return True, f"Successfully connected to folder '{folder_name}' ({self.folder_id}) using {auth_type}"
        except Exception as e:
            return False, f"Google Drive connection test failed: {e}"

    def get_or_create_folder(
        self,
        service,
        folder_name: str,
        parent_id: str | None = None,
        log_callback: Callable[[str], None] | None = None,
    ) -> str:
        """Find an existing non-trashed subfolder by name inside parent_id, or create it if missing."""
        clean_name = folder_name.strip()
        if not clean_name:
            raise ValueError("Folder name must not be empty.")

        effective_parent = (parent_id or self.folder_id).strip()

        def emit(msg: str) -> None:
            if log_callback is not None:
                log_callback(msg)

        escaped_parent = effective_parent.replace("\\", "\\\\").replace("'", "\\'")
        escaped_name = clean_name.replace("\\", "\\\\").replace("'", "\\'")
        query = (
            f"'{escaped_parent}' in parents "
            f"and name = '{escaped_name}' "
            f"and mimeType = '{FOLDER_MIMETYPE}' "
            "and trashed = false"
        )

        result = service.files().list(
            q=query,
            fields="files(id, name)",
            pageSize=10,
            supportsAllDrives=True,
            includeItemsFromAllDrives=True,
            orderBy="createdTime",
        ).execute()

        files = result.get("files", [])
        if files:
            folder_id = files[0]["id"]
            emit(f"Using existing Google Drive subfolder '{clean_name}' ({folder_id})")
            return folder_id

        folder_metadata = {
            "name": clean_name,
            "mimeType": FOLDER_MIMETYPE,
            "parents": [effective_parent],
        }
        created = service.files().create(
            body=folder_metadata,
            fields="id, name",
            supportsAllDrives=True,
        ).execute()
        folder_id = created["id"]
        emit(f"Created Google Drive subfolder '{clean_name}' ({folder_id})")
        return folder_id

    def upload_apk(
        self,
        apk_path: Path | str,
        target_name: str | None = None,
        subfolder_name: str | None = None,
        progress_callback: Callable[[float], None] | None = None,
        log_callback: Callable[[str], None] | None = None,
    ) -> UploadResult:
        """Upload APK to Google Drive folder (optionally inside an app-named subfolder) with progress reporting."""
        path = Path(apk_path).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"APK file does not exist: {path}")

        file_name = target_name or path.name

        def emit(msg: str) -> None:
            if log_callback is not None:
                log_callback(msg)

        service, auth_type = self.get_drive_service(log_callback=log_callback)
        emit(f"Authenticating with Google Drive via {auth_type}...")

        clean_subfolder = subfolder_name.strip() if subfolder_name else ""
        if clean_subfolder:
            target_folder_id = self.get_or_create_folder(
                service,
                clean_subfolder,
                parent_id=self.folder_id,
                log_callback=log_callback,
            )
        else:
            target_folder_id = self.folder_id

        file_metadata = {
            "name": file_name,
            "parents": [target_folder_id],
        }

        # 5MB chunk size for resumable progress upload
        media = MediaFileUpload(
            str(path),
            mimetype=APK_MIMETYPE,
            resumable=True,
            chunksize=5 * 1024 * 1024,
        )

        if clean_subfolder:
            emit(f"Starting upload for '{file_name}' to subfolder '{clean_subfolder}' ({target_folder_id})...")
        else:
            emit(f"Starting upload for '{file_name}' to folder ID '{target_folder_id}'...")
        request = service.files().create(
            body=file_metadata,
            media_body=media,
            fields="id, name, webViewLink, webContentLink, size",
            supportsAllDrives=True,
        )

        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                percent = float(status.progress()) * 100.0
                if progress_callback is not None:
                    progress_callback(percent)
                emit(f"Upload progress: {percent:.1f}%")

        if progress_callback is not None:
            progress_callback(100.0)

        file_id = response.get("id", "")
        web_view_link = response.get("webViewLink")
        web_content_link = response.get("webContentLink")
        size_bytes = int(response.get("size", 0)) if response.get("size") else None

        emit(f"Upload complete! File ID: {file_id}")
        if web_view_link:
            emit(f"Drive Link: {web_view_link}")

        return UploadResult(
            file_id=file_id,
            file_name=file_name,
            web_view_link=web_view_link,
            web_content_link=web_content_link,
            size_bytes=size_bytes,
        )
