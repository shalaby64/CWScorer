import io
import os
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

# Configuration from environment variables
SERVICE_ACCOUNT_INFO = json.loads(os.environ["GDRIVE_SA_JSON"])
FOLDER_ID = os.environ["GDRIVE_FOLDER_ID"]
TARGET_FILENAME = "Archive/CW_2026-12-05.txt" # Name of the file in Google Drive
GITHUB_DEST_PATH = "testfile.csv"  # Destination path inside your repo

def main():
    creds = service_account.Credentials.from_service_account_info(
        SERVICE_ACCOUNT_INFO,
        scopes=["https://www.googleapis.com/auth/drive.readonly"]
    )
    service = build("drive", "v3", credentials=creds)

    # Search for the specific file inside the Drive folder
    query = f"'{FOLDER_ID}' in parents and name = '{TARGET_FILENAME}' and trashed = false"
    print(query)
    results = service.files().list(q=query, fields="files(id, name, mimeType)").execute()
    files = results.get("files", [])

    if not files:
        print(f"File '{TARGET_FILENAME}' not found in folder.")
        return

    file_id = files[0]["id"]
    request = service.files().get_media(fileId=file_id)

    # Ensure the destination directory exists
    os.makedirs(os.path.dirname(GITHUB_DEST_PATH), exist_ok=True)

    # Download the file directly into the repo folder
    with io.FileIO(GITHUB_DEST_PATH, "wb") as fh:
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            status, done = downloader.next_chunk()
            print(f"Download {int(status.progress() * 100)}%.")

if __name__ == "__main__":
    main()
