import json
import os
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Authenticate using the Service Account JSON from environment variables
sa_info = json.loads(os.environ["GDRIVE_SA_JSON"])
creds = service_account.Credentials.from_service_account_info(
    sa_info, scopes=["https://www.googleapis.com/auth/drive.readonly"]
)
service = build("drive", "v3", credentials=creds)

# Query files inside the target folder
folder_id = os.environ["GDRIVE_FOLDER_ID"]
query = f"'{folder_id}' in parents and trashed = false"
results = service.files().list(q=query, fields="files(id, name)").execute()
files = results.get("files", [])

# Write results to a file in the repo
os.makedirs("output", exist_ok=True)
with open("output/drive_results.json", "w") as f:
    json.dump(files, f, indent=2)
