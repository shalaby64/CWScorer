import os
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


# Authenticate using the Service Account JSON from environment variables
SCOPES = ['https://googleapis.com']
sa_info = json.loads(os.environ["GDRIVE_SA_JSON"])
folder_id = os.environ['GDRIVE_FOLDER_ID']
creds = service_account.Credentials.from_service_account_info(
 sa_info, scopes=SCOPES)
service = build("drive", "v3", credentials=creds)

file_metadata = {
    'name': 'CW_2026-12-05.txt',
    'parents': [folder_id]
}
media = MediaFileUpload('CW_2026-12-05.txt', resumable=True)

file = service.files().create(
    body=file_metadata,
    media_body=media,
    fields='id',
    supportsAllDrives=True
).execute()
print(f"Uploaded File ID: {file.get('id')}")

# print(f"Uploaded File ID: {file.get('id')}")
# # Query files inside the target folder
# folder_id = os.environ["GDRIVE_FOLDER_ID"]
# query = f"'{folder_id}' in parents and trashed = false"
# results = service.files().list(q=query, fields="files(id, name)").execute()
# files = results.get("files", [])
#
# # Write results to a file in the repo
# os.makedirs("output", exist_ok=True)
# with open("output/drive_results.json", "w") as f:
#     json.dump(files, f, indent=2)
