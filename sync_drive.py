import os
import io
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload


# Authenticate using the Service Account JSON from environment variables
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
sa_info = json.loads(os.environ["GDRIVE_SA_JSON"])
folder_id = os.environ['GDRIVE_FOLDER_ID']
creds = service_account.Credentials.from_service_account_info(
 sa_info, scopes=SCOPES)
service = build("drive", "v3", credentials=creds)

# 1. Search for non-trashed files inside the specific folder
query = f"'{folder_id}' in parents and trashed = false"
results = service.files().list(
    q=query,
    fields="files(id, name, mimeType)",
    includeItemsFromAllDrives=True,
    supportsAllDrives=True
).execute()

files = results.get('files', [])

if not files:
    print("No files found.")
else:
    print(len(files),'Found')
    for file in files[:1]:
        file_id = file['id']
        file_name = file['name']
        mime_type = file['mimeType']
        print(f"Found: {file_name} ({mime_type})")

        # 2. Download or export the file
        if mime_type == 'application/vnd.google-apps.document':
            request = service.files().export_media(fileId=file_id, mimeType='text/plain')
            output_name = f"{file_name}.txt"
        elif mime_type == 'application/vnd.google-apps.spreadsheet':
            request = service.files().export_media(fileId=file_id, mimeType='text/csv')
            output_name = f"{file_name}.csv"
        elif mime_type.startswith('application/vnd.google-apps.'):
            print(f"Skipping unsupported Google Workspace type: {mime_type}")
            continue
        else:
            # Standard binary/text files (PDF, CSV, TXT, JSON, etc.)
            request = service.files().get_media(fileId=file_id, supportsAllDrives=True)
            output_name = file_name

        #os.makedirs(os.path.dirname(GITHUB_DEST_PATH), exist_ok=True)
        # Download the file directly into the repo folder
        with io.FileIO(GITHUB_DEST_PATH, "wb") as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                status, done = downloader.next_chunk()
                print(f"Download {int(status.progress() * 100)}%.")

        with io.FileIO(GITHUB_DEST_PATH, "wb") as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                status, done = downloader.next_chunk()
                print(f"Download {int(status.progress() * 100)}%.")

        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            status, done = downloader.next_chunk()

        with open(output_name, 'wb') as f:
            f.write(fh.getvalue())
        print(f"Saved locally as: {output_name}")

