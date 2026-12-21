from unittest import result

import streamlit as st
import pandas as pd
import numpy as np
import os

#from openpyxl.styles.alignment import horizontal_alignments

#from pygments.lexers.sql import language_callback

st.set_page_config(page_title="Raw Data Diagnosing", layout="wide")
st.subheader("📊 Interactive Mining")
#@st.cache_data
def load_data(f,seps, skips):
    skips -= 1
    if not isinstance(f,str):
        #st.write(f.type)
        if f.type in ["text/csv","text/plain"]:
            inDF = pd.read_csv(f, encoding='utf-8', sep=seps,skiprows=skips)
        elif f.type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":
            inDF = pd.read_excel(f,skiprows=skips)
        elif f.type in ["image/png", "image/jpeg"]:
            st.image(f)
        elif f.type == "application/pdf":
            st.write("PDF uploaded:", f.name)
        else:
            st.warning('Unrecognized file type {f.type}')
    else:
        if f.find('.xlsx')>-1:
            inDF = pd.read_excel(f, skiprows=skips)
        else:
            inDF = pd.read_csv(f, encoding='utf-8', sep=f'{seps}', skiprows=skips,on_bad_lines="warn",
                               encoding_errors="replace")
            #st.write(seps, skips)
    return inDF

try:
    with os.scandir('.') as entries:
        files = [entry.name for entry in entries if entry.is_file()]
        files=[f for f in files if f.find('.csv')>0]

    c1,c2,c3 = st.columns(3,gap='medium',vertical_alignment='top')
    with c1:
        skips=st.number_input('Header Row Position',min_value=1,max_value=10,value=1,on_change='rerun')
        seps=st.text_input("Text Separator:",value="|",width="stretch",on_change='rerun')
    with c2:
        f=st.radio('Select Server Files',files,index=0)
        dfMain = load_data(f,seps,skips)
        fname=os.path.abspath(f)
    with c3:
        #uploaded_file = st.file_uploader("Upload a file", type=["csv", "xlsx", "png", "jpg", "pdf"])
        uploaded_file = st.file_uploader("Choose a local flat file", type=["csv",'xlsx','txt'])
        if uploaded_file is not None:
            dfMain = load_data(uploaded_file,seps,skips)
            fname=os.path.abspath(uploaded_file.name)
    st.info(f"using {fname}")

#Primary Row Filters
    df=dfMain.copy()
    colsToShow=dfMain.columns
    c1,c2 = st.columns(2,gap='small',vertical_alignment='top')
    with c2:
        st.write('Row Filters (Date Type)')
        #find first date columns
        dtCols=[]
        for c in dfMain.select_dtypes(exclude=np.number).columns.tolist():
            if c.lower().find('date')>-1:
                dtCols.append(c)
                st.write(f'Using first instance of a date column {dtCols}')
        if dtCols:
            dtCols = dtCols[0]
            dfMain[dtCols] = pd.to_datetime(dfMain[dtCols], errors='coerce')
            start_date = dfMain[dtCols].min().to_pydatetime()
            end_date = dfMain[dtCols].max().to_pydatetime()
            if start_date == end_date:
                start_date=start_date-pd.Timedelta(days=1)
            dateRange = st.slider('Select Span', start_date, end_date, (start_date, end_date), format='ddd MMM D, YYYY',label_visibility='visible')
            df=dfMain[dfMain[dtCols].between(dateRange[0], dateRange[1])]

        else:
            st.info('No Clear Date Column Detected', width='stretch')
    with c1:
        st.write('Column Filters')
        ignores={'CW_LOG':
                     ['rated_by','clue_ref','direction','answer_length','clue_text','editor','day','source_page','authors']
                 }
        ignoreCols=[]
        for e in ignores.keys():
            if fname.find(e)==0:
                ignoreCols=ignores[e]
        colsToShow=st.multiselect('Select Columns To Show',dfMain.columns,default=[c for c in dfMain.columns if c not in ignoreCols])

# Filter Selection
    df=df[colsToShow]

    with st.expander(f"Filtered Data Preview {len(df)} x {len(df.columns)}",expanded=False):
        st.dataframe(df, use_container_width=True)

    # Separate columns by type for cleaner UI choices
    all_cols = df.columns.tolist()
    num_cols = df.select_dtypes(include=np.number).columns.tolist()
    cat_cols = df.select_dtypes(exclude=np.number).columns.tolist()

    # 2. UI Controls in the Sidebar
    with st.sidebar:
        st.header("Data Transformation")
        operation = st.radio("Operation", ["None","GroupBy", "Pivot Table"],index=0)

        if operation!='None':
            agg_func = st.selectbox("Aggregation Function", ["sum", "mean", "count", "min", "max"])
            if operation == "GroupBy":
                group_cols = st.multiselect("Group By (Index)", options=cat_cols, default=[cat_cols[0]])
                val_cols = st.multiselect("Values to Aggregate", options=num_cols, default=[num_cols[0]])
            elif operation == "Pivot Table":
                index_cols = st.multiselect("Rows (Index)", options=cat_cols, default=[cat_cols[0]])
                col_cols = st.multiselect("Columns", options=cat_cols, default=[cat_cols[1]])
                val_cols = st.multiselect("Values", options=num_cols, default=[num_cols[0]])
                fill_zero = st.checkbox("Fill NaN with 0", value=True)
                showTotal=st.checkbox("Show Totals", value=True)


        result_df=[]
        if operation == "GroupBy":
            if group_cols and val_cols:
                # Direct mapping of UI inputs to df.groupby()
                result_df = df.groupby(group_cols, as_index=False)[val_cols].agg(agg_func)
                st.code(f"df.groupby({group_cols})[{val_cols}].agg('{agg_func}')",language='python')

        elif operation == "Pivot Table":
            if index_cols and val_cols:
                # Direct mapping of UI inputs to pd.pivot_table()
                result_df = pd.pivot_table(
                    df,
                    index=index_cols,
                    columns=col_cols if col_cols else None,
                    values=val_cols,
                    aggfunc=agg_func,
                    fill_value=0 if fill_zero else None,
                    margins=showTotal,
                )
                st.code(f"df.pivot_table(index={index_cols},columns={col_cols}, values={val_cols},agg_func='{agg_func}',fill_value={fill_zero}, margins={showTotal})",language='python')
        if isinstance(result_df,pd.DataFrame):
            #result_df.columns = ['_'.join(map(str, col)).strip() for col in result_df.columns.values]
            #result_df = result_df.reset_index()
            st.dataframe(result_df, use_container_width=True)

except Exception as e:
    st.error(f'Error Qualifying File For Processing: {e}')
