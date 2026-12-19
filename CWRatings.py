import streamlit as st

home = st.Page("CWHome.py", title="Home", icon=":material/home:", default=True)
analytics = st.Page("CWDiag.py", title="Analytics", icon=":material/bar_chart:")

pg = st.navigation([home, analytics])
st.set_page_config(page_title="Crossword Miner", page_icon=":material/rocket_launch:")
pg.run()