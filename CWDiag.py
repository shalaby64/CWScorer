from unittest import result

import streamlit as st
import pandas as pd
import numpy as np
import os

#from pygments.lexers.sql import language_callback

st.set_page_config(page_title="Raw Data Diagnosing", layout="wide")
st.subheader("📊 Interactive Mining")
@st.cache_data
def load_data(f):
    inDF = pd.read_csv(f, encoding='utf-8', sep='|')
    return inDF

with os.scandir('.') as entries:
    files = [entry.name for entry in entries if entry.is_file()]
    files=[f for f in files if f.find('.csv')>0]

c1,c2 = st.columns(2,gap='small',vertical_alignment='top')
with c1:
    f=st.radio('Select Files',files,index=0)
    dfMain = load_data(f)
    fname=os.path.abspath(f)
with c2:
    uploaded_file = st.file_uploader("Choose a Flat File", type=["csv",'xlsx','txt'])
    if uploaded_file is not None:
        dfMain = load_data(uploaded_file)
        fname=os.path.abspath(uploaded_file.file_id)
st.info(f"using {fname}")
#Primary Row Filters
c1,c2 = st.columns(2,gap='small',vertical_alignment='top')
with c1:
    if 'date' in dfMain.columns:
        dfMain['date'] = pd.to_datetime(dfMain['date'], errors='coerce')
        st.write('Row Filters')
        start_date = dfMain['date'].min().to_pydatetime()
        end_date = dfMain['date'].max().to_pydatetime()
        if start_date < end_date:
            if st.radio('Select Date Span', ['Range', 'Day'], index=0, horizontal=True) == 'Range':
                dateRange = st.slider('Select Span', start_date, end_date, (start_date, end_date), format='ddd MMM D, YYYY',
                                      label_visibility='visible')
        else:
            dateRange = st.date_input(
                "Select Single Day",
                value=end_date,
                min_value=start_date,
                max_value=end_date,
                format='MM/DD/YYYY', )
            dateRange = [dateRange, dateRange]
with c2:
    st.write('Column Filters')
    ignoreCols=['rated_by','clue_ref','direction','answer_length','clue_text','editor','day','source_page','authors']
    colsToShow=st.multiselect('Select Columns To Show',dfMain.columns,default=[c for c in dfMain.columns if c not in ignoreCols])

# Filter Selection
df = dfMain[(dfMain['date'] >= pd.to_datetime(dateRange[0])) & (dfMain['date'] <= pd.to_datetime(dateRange[1]))]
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

try:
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
    st.error(f"No Date Frame Returned: {e}")
