import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import os

#Globals
levels={
    'Smooth Sailing':'Everything is fine. I’m practically meditating',
    'Mildly Miffed': 'A minor hiccup, like stepping on a Lego with shoes on',
    'Sighing Loudly':'My eye just started twitching, and I’m questioning my life choices',
    'Ready to Flip a Table': 'I am actively drafting a strongly worded email in my head',
    'Full Meltdown':'Everything is on fire, and I am moving to the woods to live off the grid'
}
day_order = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
dtFmt='%a, %b %-d %Y'
# Page configuration
def subMakeGauge(cur,prev, title, base, showGauge):
    targ = [0,1, 2, 3, 4, 5]
    min_val, max_val = targ[0],targ[-1]
    n_steps = 1000
    step_size = (max_val - min_val) / n_steps

    # Use "RdYlGn" for Red (1) -> Green (5), or "RdYlGn_r" for Green (1) -> Red (5)
    colors = px.colors.sample_colorscale("RdYlGn_r", [i / n_steps for i in range(n_steps)])
    steps = [
        {
            "range": [min_val + i * step_size, min_val + (i + 1) * step_size],
            "color": colors[i],
        }
        for i in range(n_steps)
    ]
    valDict = {'Rate': ",.0%", 'Emperical': ',.2s'}
    if showGauge:
        deltaKey = {
            # Icon and color for when value goes up
            "increasing": {"symbol": "▲", "color":"red" },
            # Icon and color for when value goes down
            "decreasing": {"symbol": "▼", "color": "green"},
            # Icon and color for zero difference / no change
            "invariant": {"symbol": "-", "color": "blue"},
        }
        if prev>cur:
            scaleDirection="decreasing"
        elif prev==cur:
            scaleDirection="invariant"
        else:
            scaleDirection="increasing"

        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=cur,
            title = {'text': f'{title}', "font":{"size": 16}},
            delta={ "reference": prev,
                   "position": "bottom",
                  scaleDirection:  deltaKey[scaleDirection]
              },
            number={"font": {"size": 32}, "valueformat": valDict['Emperical']},
            gauge={'axis': {'range': [0, 5],
                            'tickformat': '.0', "tickmode": "array",
                            "tickvals": targ,  # Forces labels to appear at thresholds
                            #"ticktext": list(levels.keys()),
                            },
                   'bar': {'color': "lightblue"},
                   'steps': steps,
                   'threshold': {
                       'line': {'color': "black", 'width':5},
                       'thickness': 1,
                       'value': base
                   }
                 }
        ))
    else:
        fig = go.Figure(go.Indicator(
            mode="number+delta",
            value=cur,
            # title = {'text': f'{vLabel} ({unit})', "font":{"size": 16}},
            # title=f'##### {dtLabel}',
            delta={'reference': prev, "increasing": {"symbol": "▲", "color": "green"}, "relative": True,
                   "valueformat": ",.2%"},
            number={"font": {"size": 44}, "valueformat": valDict['Emperical']}
        )
        )

    return fig

st.set_page_config(page_title="Crossword Scorer", layout="wide")
st.header("📊Today's Frustration Factor")

cwFile ='CW_LOG.csv' #st.file_uploader("Upload a CSV file", type=["csv"])
if os.path.isfile(cwFile):
    df = pd.read_csv(cwFile,encoding='utf-8',sep='|')
    df['date'] = pd.to_datetime(df['date'],errors='coerce')
    t=df.groupby(['puzzle','date']).agg({'rating':'mean'}).sort_values(by='date')
    #get the last 2 days
    dts=df['date'].drop_duplicates().sort_values().to_list()[-2:]
    t=df[df['date'].isin(dts)].pivot_table(index='puzzle',columns='date',values='rating',aggfunc='mean').reset_index()
    c1,c2 = st.columns([.8,.2],gap='small',vertical_alignment='top')
    with c1:
        cols = st.columns(len(t))
        for col, (_, r) in zip(cols, t.iterrows()):
            with col:
                st.write(r)
                score=list(levels.keys())[2]#[round(r[2])]
                histAvg=2.5 #df[df['puzzle']==r[0]]['rating'].mean()
                #fig=subMakeGauge(r[2], r[1],f'{r[0]}... {score}', histAvg, True)
                fig=subMakeGauge(1, 5,f'... {score}', histAvg, True)
                fig.update_layout(height=300, margin=dict(t=30, b=10, l=25, r=25))
                st.plotly_chart(fig, width='content',key=r['puzzle'])
    with c2:
        with st.popover(f'Show {len(levels)} frustration levels.'):
            t=pd.DataFrame.from_dict(levels, orient='index')
            t=t.reset_index().reset_index()
            t.columns=['Level','Feeling','Action']
            t['Level']=t['Level']+1
            styled_df = t.style.set_table_styles([
                {"selector": "tbody tr:nth-child(even)", "props": [("background-color", "lightgray")]},
                {"selector": "tbody tr:nth-child(odd)", "props": [("background-color", "white")]},
                {'selector': 'thead th',
                 'props': [('background-color', 'navy'),('color', 'white'),('font-weight', 'bold')]}
            ])
            st.table(styled_df)
            #.set_properties(subset=['Level'], **{'text-align': 'center'})


    st.sidebar.write(f"**Latest Summary to {df['date'].dt.date.max().strftime(dtFmt)}**")
    t = df.pivot_table(index='puzzle', columns='rating', values='clue_ref', aggfunc='count')
    t = t.T.reset_index()
    t.columns = ['Obscurity', 'NYT', 'USA Today']
    styled_df = t.style.format({
        "Obscurity": "{:,.0f}",
        "NYT": "{:,.0f}",  # Percentage with + or - sign and 1 decimal
        'USA Today': "{:,.0f}",  # Integer with thousands comma
    }).background_gradient(subset=["NYT", 'USA Today'], cmap="Pastel1_r")\
        .set_properties(subset=['Obscurity'], **{'text-align': 'center'})

    st.sidebar.write(f'*Clues Collected*')
    st.sidebar.table( styled_df, hide_index=True )

    st.sidebar.write("Filter By:")
    puzzle = st.sidebar.multiselect("Select Curator", df['puzzle'].unique(), default=df['puzzle'].unique() )
    if puzzle==[]:
        puzzle=df['puzzle'].unique()
    date_range = st.sidebar.date_input(
            "Select Date Range",
            value=(pd.to_datetime(df['date']).min(), pd.to_datetime(df['date']).max()),
            min_value=pd.to_datetime(df['date']).min(),
            max_value=pd.to_datetime(df['date']).max(),
            #format="MM/DD/YYYY",
        )
    l = list(date_range)
    if len(l) == 1:
        l.append(l[0])
    l = [pd.to_datetime(e, errors='coerce') for e in l]
    filt=df[(df['puzzle'].isin(puzzle)) & ((df['date'] >= l[0]) & (df['date'] <= l[1]))]
    c1,c2=st.columns(2,gap='large')
    with c1:
        t=df.groupby(['day','puzzle']).agg({'rating':'mean'}).reset_index()
        t["day"] = pd.Categorical(t["day"], categories=day_order, ordered=True)
        t = t.sort_values("day")
        fig=px.line(
            t,
            x="day",
            y=["rating"],
            color='puzzle',
            color_discrete_map={"NYT": "#1f77b4", "USA Today": "#ff7f0e"}
        )
        fig.update_layout(
            title="Weekly Obscurity Trend",
            xaxis_title="Day of Week",
            yaxis_title="Obscurity",
            showlegend=True,
            # margin=dict(l=20, r=20, t=40, b=20),
            #height=400,
            legend=dict(orientation="h", yanchor="bottom", y=-1, xanchor="center", x=.5),
            legend_title_text="Puzzle Curator"
        )
        st.plotly_chart(fig,width='content',height='content')
    with c2:
        t=df.groupby(['clue_type','puzzle']).agg(cnts=('clue_ref','count')).reset_index()
        t['value']=(t['cnts']/t['cnts'].sum())*100
        #st.write(t['value'].sum())
        fig = px.bar(
            t,
            x="clue_type",
            y='value',
            color="puzzle",
            text_auto=False,
            barmode='overlay',
            color_discrete_map={"NYT": "#1f77b4", "USA Today": "#ff7f0e"}
        )
        fig.update_layout(
            title="Frequency of Clues Types",
            #barnorm='percent',
            xaxis_title="Clue Type",
            yaxis_title="% of Total",
            showlegend=True,
            # margin=dict(l=20, r=20, t=40, b=20),
            #height=400,
            legend=dict(orientation="h", yanchor="bottom", y=-1, xanchor="center", x=.5),
            legend_title_text="Puzzle Curator"
        )
        fig.update_xaxes(categoryorder="total descending")
        st.plotly_chart(fig, width='content', height='content')

    with st.expander("View Frequency of Clues Types  (Filter Enabled)"):
        for p in filt['puzzle'].unique():
            col1,col2 = st.columns(2,gap='large')
            with col1:
                st.write('Weekly Trend By Clue Type')
                t = filt[filt['puzzle'] == p].groupby(['day','clue_type']).agg({'rating':'mean'}).reset_index()
                t["day"] = pd.Categorical(t["day"], categories=day_order, ordered=True)
                t = t.sort_values("day")
                fig=px.line(
                    t,
                    x="day",
                    y="rating",
                    color='clue_type',
                    )
                fig.update_layout(
                        #title="Weekly Frequency of Ratings",
                        xaxis_title="Day of Week",
                        yaxis_title="Obscurity",
                        showlegend=True,
                        #margin=dict(l=20, r=20, t=40, b=20),
                        #height=400,
                        legend=dict(orientation="h", yanchor="bottom", y=-1, xanchor="center", x=.5),
                        legend_title_text="Clue Types"
                )
                st.plotly_chart(fig, width='content', height='content')
            with col2:
                st.write(f"{p} Obscurity")
                t=filt[filt['puzzle']==p].groupby(['constructor']).agg(vals=('rating','mean')).reset_index()
                fig = go.Figure(data=[go.Pie(
                    labels=t['constructor'],
                    values=t['vals'],
                    textinfo='value+percent',
                    textfont_size=16,
                    title=""
                )])
                fig.update_traces(texttemplate='%{value:.0} (%{percent:.1%})')
                fig.update_layout(
                    legend=dict(orientation="h", yanchor="bottom", y=-1, xanchor="center", x=.5),

                )
                st.plotly_chart(fig,width='content',height='content')
            st.divider()
    with st.expander('Explore Clue Frequencies (Filter Enabled)'):
        x = st.slider("Choose # of Top Words", 0, len(t), 25, disabled=False)
        t = filt.pivot_table(index='answer', columns='puzzle', values='rating', aggfunc=['count', 'mean'],
                             margins=True).reset_index()
        t.columns = [' '.join(c).strip() for c in t.columns]
        t.sort_values('count All', ascending=False, inplace=True)
        t.drop(columns=[c for c in t.columns[1:] if c.find('All') == -1], inplace=True)
        styled_df = t[1:].head(x).style.format({
            'mean All': '{:,.1f}',
            'count All': '{:,d}'}).background_gradient(subset=["count All"], cmap="YlOrRd")
        st.write(
            f"Showing {x} most used answers for puzzled between {' and '.join([d.strftime(dtFmt) for d in date_range])} from {' and '.join(puzzle)}.")
        st.dataframe(styled_df, column_config={
            "count All": st.column_config.NumberColumn("Counts"),
            "mean All": st.column_config.NumberColumn("Obscurity")
        }, use_container_width=True, hide_index=True, height=750)

else:
    st.info(f"👆 {cwFile}  Does Not Exist")

