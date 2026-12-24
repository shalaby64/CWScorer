import os
import re
import time
import io
import json
import pandas as pd
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

def subParseCredits(entry):
    # 1. Split the string into two parts using delimiters: ';', '/', or ', '
    # (only splitting on ', ' if the second part contains an editor label or isn't between two names)
    parts = re.split(r'\s*;\s*|\s*/\s*|,\s+(?=editors?:|.*?\(editors?\))', entry, maxsplit=1, flags=re.IGNORECASE)

    constructor = parts[0]
    editor = parts[1] if len(parts) > 1 else ""

    # 2. Clean up role labels and extra punctuation
    # Remove "(constructor)" or standalone "constructor"
    constructor = re.sub(r'\s*\(?constructor\)?', '', constructor, flags=re.IGNORECASE).strip()

    # Remove "(editor)", "(editors)", "editor:", "editors:", or leading "editors "
    editor = re.sub(r'\s*\(?editors?\)?:?', '', editor, flags=re.IGNORECASE).strip()

    # 3. Standardize 'and' / '&' to a comma for multiple editors (optional)
    editor = re.sub(r'\s+(?:and|&)\s+', ', ', editor)

    return constructor, editor

def subParseAuthors(t,c='authors'):
    import spacy
    import re
    t[c]=t[c].apply(lambda r: re.sub(r'\s+(?:and|&)\s+', ', ',r))
    #t.loc[t[c]=='Erik',c]='Erik Agard'
    nlp = spacy.load("en_core_web_sm", disable=["tagger", "parser", "lemmatizer"])
    texts = t[c].fillna("Team").astype(str).tolist()
    # Extract PERSON entities in batches
    t[c] = [
        "/".join([ent.text.strip() for ent in doc.ents if ent.label_ == "PERSON"])
        for doc in nlp.pipe(texts, batch_size=50)
    ]
    #t[['constructor','editor']]=t['constructor'].str.split('/',expand=True,n=1)
    t['constructor']=t[c].str.split('/',expand=True)[0].str.strip()
    t.loc[t['constructor']=='','constructor']='Team'
    t.loc[t[c]=='',c]='Team'
    return t

def subResolveGoogleObject(file):
    file_id = file['id']
    file_name = file['name']
    mime_type = file['mimeType']
    if mime_type == 'application/vnd.google-apps.document':
        request = service.files().export_media(fileId=file_id, mimeType='text/plain')
        output_name = f"{file_name}.txt"
    elif mime_type == 'application/vnd.google-apps.spreadsheet':
        request = service.files().export_media(fileId=file_id, mimeType='text/csv')
        output_name = f"{file_name}.csv"
    elif mime_type.startswith('application/vnd.google-apps.'):
        print(f"Skipping unsupported Google Workspace type: {mime_type}")
    else:
        # Standard binary/text files (PDF, CSV, TXT, JSON, etc.)
        request = service.files().get_media(fileId=file_id, supportsAllDrives=True)
        output_name = file_name

    return output_name,request

# normalize clue types dictionary
CLUE_TYPE_MAP = {
    # 1. Direct & Synonyms
    'direct': 'Direct / Synonym',
    'direct definition': 'Direct / Synonym',
    'definition': 'Direct / Synonym',
    'synonym': 'Direct / Synonym',
    'simple synonym': 'Direct / Synonym',
    'common': 'Direct / Synonym',

    # 2. Abbreviations & Prefixes
    'abbrev': 'Abbreviation / Prefix',
    'common abbrev': 'Abbreviation / Prefix',
    'common abbreviation': 'Abbreviation / Prefix',
    'synonym/abbrev': 'Abbreviation / Prefix',
    'simple synonym/abbrev': 'Abbreviation / Prefix',
    'prefix': 'Abbreviation / Prefix',

    # 3. Knowledge & Trivia
    'knowledge': 'Knowledge / Trivia',
    'common knowledge': 'Knowledge / Trivia',
    'general knowledge': 'Knowledge / Trivia',
    'specific knowledge': 'Knowledge / Trivia',
    'current knowledge': 'Knowledge / Trivia',
    'sports knowledge': 'Knowledge / Trivia',
    'trivia': 'Knowledge / Trivia',
    'specific trivia': 'Knowledge / Trivia',
    'trivia/quote': 'Knowledge / Trivia',
    'obscure': 'Knowledge / Trivia',

    # 4. Wordplay & Puns
    'wordplay': 'Wordplay / Pun',
    'heavy wordplay': 'Wordplay / Pun',
    'pun': 'Wordplay / Pun',
    'pun/wordplay': 'Wordplay / Pun',
    'pun/trivia': 'Wordplay / Pun',
    'hidden word': 'Wordplay / Pun',

    # 5. Inference
    'inference': 'Inference',
    'pun/inference': 'Inference',
    'inference/pun': 'Inference',
    'wordplay/inference': 'Inference',

    # 6. Phrases, Idioms & Fill-in-the-Blank
    'phrase': 'Phrase / Fill-in',
    'common phrase': 'Phrase / Fill-in',
    'fill-in': 'Phrase / Fill-in',
    'common fill-in': 'Phrase / Fill-in',
    'idiom': 'Phrase / Fill-in',
    'exclamation': 'Phrase / Fill-in',

    # 7. Language & Slang
    'language knowledge': 'Language / Slang',
    'language/knowledge': 'Language / Slang',
    'slang': 'Language / Slang',

    # 8. Theme
    'theme': 'Theme',
    'theme-dependent': 'Theme',
    'theme revealer': 'Theme',
    'theme/wordplay': 'Theme',
    'theme/pun': 'Theme',
}

dtFmt="%Y-%m-%d %H:%M:%S"
print(f'initiating job / {time.strftime(dtFmt)}')
print('Waiting for Google Authenticating...')
# Authenticate Google Access using the Service Account JSON from environment variables
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
sa_info = json.loads(os.environ["GDRIVE_SA_JSON"])
folder_id = os.environ['GDRIVE_IN_FOLDER']
folder_id_out = os.environ['GDRIVE_FOLDER_ID']

creds = service_account.Credentials.from_service_account_info(sa_info, scopes=SCOPES)
service = build("drive", "v3", credentials=creds)

# 1. Search for non-trashed files inside the specific folder
query = f"'{folder_id}' in parents and trashed = false"
results = service.files().list(
    q=query,
    fields="files(id, name, mimeType)",
    includeItemsFromAllDrives=True,
    supportsAllDrives=True
).execute()
print('Authenticated and Queried....')

files = results.get('files', [])
#Code above is customizable to the file sources
if not files:
    print("No New files found.")
else:
    mainDB = 'CW_LOG.csv'
    if not os.path.isfile(mainDB):
        print('Error Finding Main Repository {os.path.abspath(mainDB)}, quitting processing.')
    else:
        print(f'Using Current Repository in {os.path.abspath(mainDB)}')
        dfMain = pd.read_csv(mainDB, encoding='utf-8', sep='|')
        print(f"Last Date Loaded was {dfMain['date'].max()}")

    # Process all files in input folder
    doPuz = []
    df = pd.DataFrame()
    for gFile in files[:]:
        try:
            # 2. Download or export the file from Google Drive
            f,request=subResolveGoogleObject(gFile)
            #os.makedirs(os.path.dirname(GITHUB_DEST_PATH), exist_ok=True)
            # Download the file directly into a memory buffer
            buffer = io.BytesIO()
            downloader = MediaIoBaseDownload(buffer, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()

            fh = io.BytesIO()
            buffer.seek(0)
            #Processing The File once read through system specific methods
            print('') #Creates a New Line
            print(f'Checking {os.path.basename(f)}', end='\t')
            gFile = pd.read_csv(buffer, encoding='utf-8', sep='|')
            if len(gFile) < 50:
                print(f'{f} is too small with {len(gFile)} rows')
            else:
                # Check For Header Row and add if missing
                headCol = ['puzzle', 'title', 'date', 'author', 'rated_by', 'source_page', 'clue_ref', 'direction',
                           'answer_length', 'rating', 'clue_type', 'clue_text', 'answer']
                if set(headCol).intersection(gFile.columns) == set():
                    new_row = pd.DataFrame([gFile.columns], columns=gFile.columns)
                    gFile = pd.concat([new_row, gFile], ignore_index=True)
                    gFile.columns = headCol
                    print(f'Added Missing Headers: {gFile.columns}')
                gFile = gFile.drop(gFile[gFile['clue_ref'].str.upper() == 'TOTAL'].index)
                gFile = gFile.dropna(subset=['date', 'direction', 'clue_ref'])
                gFile.columns = ['puzzle' if c.startswith('puzzle') else c for c in gFile.columns]
                gFile['date'] = pd.to_datetime(gFile['date']).dt.date
                # cleanse puzzle name
                for e in ['NYT', 'USA']:
                    gFile.loc[gFile['puzzle'].str.contains(e), 'puzzle'] = e
                puzDate = gFile.groupby(['puzzle']).agg({'date': 'max'}).reset_index()
                # display(puzDate)
                for r in puzDate.index:
                    puzz, pDate = puzDate.iloc[r].values
                    inMain = dfMain[(pd.to_datetime(dfMain['date']).dt.date == pDate) & (dfMain['puzzle'] == puzz)][
                        ['puzzle', 'date']].drop_duplicates()
                    if len(inMain) == 0:
                        t = gFile[(gFile['date'] == pDate) & (gFile['puzzle'] == puzz)].copy()
                        t['Source'] = os.path.basename(f)
                        e = [c for c in t.columns if c.find('author') > -1][0]
                        t = t.rename(columns={'distance_rating_1to5': 'rating', 'clue text': 'clue_text', e: 'authors',
                                              'clue_type': 'clue_type_raw'})
                        t['clue_type'] = t['clue_type_raw'].str.strip().str.lower().map(CLUE_TYPE_MAP).fillna('Other')
                        #t[['constructor', 'editor']] = [subParseCredits(item) for item in t['authors']]
                        t = subParseAuthors(t, 'authors')
                        t['day'] = pd.to_datetime(t['date']).dt.day_name()
                        print(f'Found {len(t)} clues in {puzz}/ {pDate}')
                        df = pd.concat([df, t])
                        doPuz.append(f'{puzz}/{pDate}')
                    else:
                        print(f'{puzz}/{pDate} Accounted For', end=',')
        except Exception as e:
            print(f'{f} Error {e}')
    print('')
    # Commit New Data for after passing QA Check
    df = df.drop_duplicates()
    errChecks = []
    if not errChecks:
        e = doPuz
        errChecks.append(['New Data Detected', doPuz != [], ','.join(doPuz)])
        if len(e)>0:
            e = set(dfMain.columns).difference(df.columns)
            errChecks.append(['Columns Match', e == set(), e])
            e = df.columns[df.isna().any()].difference(['title'])
            errChecks.append(['No Empty Columns', len(e) == 0, e])
        # All checks passed means no False tests performed
    if False not in [e[1] for e in errChecks]:
        df.to_csv(mainDB, mode='a', header=False, index=False, encoding='utf-8', sep='|')
        print(f'Added {len(df)} rows')
        errChecks.append(['Redo after adding rows', False, len(df)])
        print(df.groupby(['date', 'puzzle'], dropna=False).agg(clues=('puzzle', 'count'), obscurity=('rating', 'mean')))
    print(pd.DataFrame(errChecks, columns=['QA Step', 'Pass', 'Value']))
    print(f'Process Completed for {time.strftime(dtFmt)}')
