# %%
import glob
import os
import re
import time
import pandas as pd


# %%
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


# %%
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

dtFmt="%Y-%m-%d"
# Get Main Repositorytoday = time.strftime()
print(f'initiating job for {time.strftime(dtFmt)}')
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
    for f in files:
        try:
            doPuz.append(False)
            t=pd.read_csv(f,encoding='utf-8',sep='|')
            if len(t) < 50:
                print(f'{f} is too small with {len(t)} rows')
            else:
                t.drop(t[t['clue_ref'].str.upper() == 'TOTAL'].index, inplace=True)
                t.dropna(subset=['date', 'direction', 'clue_ref'], inplace=True)
                t.columns = ['puzzle' if c.startswith('puzzle') else c for c in t.columns]
                puzDate = pd.to_datetime(t['date'].max())
                if puzDate not in pd.to_datetime(dfMain['date']).drop_duplicates().to_list():
                    t['Source'] = os.path.basename(f)
                    e = [c for c in t.columns if c.find('author') > -1][0]
                    t.rename(columns={'distance_rating_1to5': 'rating', 'clue text': 'clue_text', e: 'authors',
                                      'clue_type': 'clue_type_raw'}, inplace=True)
                    t['clue_type'] = t['clue_type_raw'].str.strip().str.lower().map(CLUE_TYPE_MAP).fillna('Other')
                    t[['constructor', 'editor']] = [subParseCredits(item) for item in t['authors']]
                    t['day'] = pd.to_datetime(t['date']).dt.day_name()
                    # cleanse puzzle name
                    for e in ['NYT', 'USA']:
                        t.loc[t['puzzle'].str.find(e) > -1, 'puzzle'] = e
                    print(f'Added {len(t)} from {os.path.basename(f)} rows')
                    df = pd.concat([df, t])
                    doPuz.append(True)
                else:
                    print(f'{puzDate} Accounted For')
        except Exception as e:
            print(f'{f} Error {e}')

    # Commit New Data for any files processed
    if True in doPuz:
        if set(dfMain.columns).difference(df.columns) == set():
            # df.drop(df[df['answer_length'].isna()].index,inplace=True)
            df.to_csv(mainDB, mode='a', header=False, index=False, encoding='utf-8', sep='|')
            print(f'Added {len(df)} rows')
            doPuz = False
            print(
                df.groupby(['date', 'puzzle'], dropna=False).agg(clues=('puzzle', 'count'), difficulty=('rating', 'mean')))
        else:
            print(f'Mismatched Columns,{set(dfMain.columns).difference(df.columns)}')
    else:
        print('No New Date to Add')
    print(f'Process Completed for {time.strftime(dtFmt)}')
