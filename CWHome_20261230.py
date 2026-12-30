import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

import numpy as np

import os
from wordcloud import WordCloud

st.markdown(
    """
    <style>
        [data-testid="stTable"] table {
            font-size: 12px;
            }
        .block-container {
            padding-top: 1rem;
            padding-bottom: 0rem;
         }
          .stAppViewContainer {
              zoom: 1;
          }
    </style>
    """,
    unsafe_allow_html=True,
)

st.html(
    """
    <style>
        .st-key-no_expand_chart [data-testid="stElementToolbar"],
        .st-key-no_expand_chart button[title="View fullscreen"] {
            display: none !important;
        }
        [data-testid="stMetric"] {
            display: flex;
            flex-direction: column;
            align-items: center;
            text-align: center;
        }
        [data-testid="stMetricLabel"],
        [data-testid="stMetricValue"],
        [data-testid="stMetricDelta"] {
            width: 100%;
            display: flex;
            justify-content: center;
    

    </style>
    """
)

st.set_page_config(
    page_title="Crossed By Crosswords",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
    # menu_items={                     # Custom http links in the top-right menu
    #     'Get help':
    #     'Report a bug': ,
    #     'About': 
    # }
)
#Globals
#Potly icon bars
plConfig = {
    "displaylogo": False,  # Removes the Plotly logo
    "modeBarButtonsToRemove": [
        "zoom2d",
        "pan2d",
        "select2d",
        "lasso2d",
        "zoomIn2d",
        "zoomOut2d",
        "autoScale2d",
        "toImage",
        #"resetScale2d",
    ],
}
levels={
    'GROK Got Lazy': 'No harvests for the day',
    'Smooth Sailing':'Everything is fine. I’m practically meditating',
    'Mildly Miffed': 'A minor hiccup, like stepping on a Lego with shoes on',
    'Sighing Loudly':'My eye just started twitching, and I’m questioning my life choices',
    'Ready to Flip a Table': 'I am actively drafting a strongly worded email in my head',
    'Full Meltdown':'Everything is on fire, and I am moving to the woods to live off the grid'
}
day_order = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
curators={'NYT':'NY Times','USA':'USA Today'}
dtFmt='%a %b %-d %Y'
ColorMap="RdYlGn_r"
discreteColorMap={"NY Times": "#1f77b4", "USA Today": "#ff7f0e"}
#Functions

def category_color_func(word, **kwargs):
    category = word_to_cat.get(word)
    return category_colors.get(category)

def subMakeGauge(cur,prev, title, base, showGauge):
    targ = [0,1, 2, 3, 4, 5]
    min_val, max_val = targ[0],targ[-1]
    n_steps = 100
    step_size = (max_val - min_val) / n_steps

    # Use "RdYlGn" for Red (1) -> Green (5), or "RdYlGn_r" for Green (1) -> Red (5)
    colors = px.colors.sample_colorscale(ColorMap, [i / n_steps for i in range(n_steps)])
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
        #elif prev==cur:
            #scaleDirection="invariant"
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
            title = {'text': f'{title}', "font":{"size": 14}},
            #title=f'{title}',
            delta={'reference': prev, "increasing": {"symbol": "▲", "color": "green"}, "relative": True,
                   "valueformat": ",.0%"},
            number={"font": {"size": 36}, "valueformat": valDict['Emperical']}
        )
        )

    return fig

cwFile ='CW_LOG.csv' #st.file_uploader("Upload a CSV file", type=["csv"])
if os.path.isfile(cwFile):
    df = pd.read_csv(cwFile,encoding='utf-8',sep='|')
    df['date'] = pd.to_datetime(df['date'],errors='coerce')
    df['puzzle']=df['puzzle'].replace(curators,regex=True)
    #get the last 2 days
    dts=df['date'].drop_duplicates().sort_values().to_list()[-2:]
    st.write(f"###### Today's Frustration Level" )
    
    debug=False
    if debug:
        with st.expander(f'Debug Mode: {debug}', expanded=False):
            t=df[df['date'].isin(dts)].pivot_table(index='puzzle',columns='date',values='rating',
                    aggfunc={'rating':'mean'},fill_value=0).reset_index()
            st.write(t)
            
    t= (df[df['date'].isin(dts)].pivot_table(index='puzzle',columns='date',
        values=['rating','title'],aggfunc={'rating':'mean','title':'last'}).reset_index().
        fillna({'rating': 0, 'title': ''}))
    cols = st.columns(len(t), gap='small')
    for col, (_, r) in zip(cols, t.iterrows()):
        with col:
            #st.write(r)
            puzz,prev, curr,x,title = r
            score=list(levels.keys())[round(curr)]
            histAvg=df[(df['puzzle']==puzz)& (df['date']<dts[-1])]['rating'].mean()
            fig=subMakeGauge( curr , prev,title, histAvg, bool(curr))
            # fig.add_annotation(
            #     x=0.5,
            #     y=0.15,
            #     text=f"<b>Threshold: {histAvg}</b>",
            #     showarrow=False,
            #     font=dict(size=14, color="red"),
            # )
            fig.update_layout(height=300, margin=dict(t=30, b=10, l=25, r=25))
            if puzz.startswith('NY'):
                foo=f"https://www.nytimes.com/crosswords/game/daily/{dts[-1].strftime('%Y/%m/%d')}"
            else:
                foo="https://play.usatoday.com/crossword"
            with st.container(key=r,border=True):
                st.text(f'Kinda {score}', help=levels[score], text_alignment="center", width="stretch")
                st.plotly_chart(fig, width='content', config=plConfig)
                st.link_button(f"Go to {puzz} Puzzle", foo,width ='stretch' )
    c1, c2 = st.columns(2, gap='small', border=True)
    with c1:
        #t = df.groupby(['day', 'puzzle','clue_type']).agg({'rating': 'median'}).reset_index()
        fig=go.Figure()
        for p in df['puzzle'].unique():
            t = df[df['puzzle']==p].groupby(['puzzle','day']).agg(
                open=('rating','mean'),
                high=('rating','max'),
                low=('rating','min'),
               # close=('rating','mean'),
            ).reset_index()
            t["day"] = pd.Categorical(t["day"].str.strip(), categories=day_order, ordered=True)
            t = t.sort_values('day')
            histAvg = df[(df['puzzle'] == p) & (df['date'] == dts[-1])]['rating'].mean()
            t['close']=histAvg
            custom_hover = [
                f"<b>Day:</b> {row['day']}<br>"
                f"<b>Average:</b> {row['open']}<br>"
                f"<b>Highest:</b> {row['high']}<br>"
                f"<b>Lowest:</b> {row['low']}<br>"
                f"<b>Today:</b> {row['close']}"
                for _, row in t.iterrows()
            ]
            fig.add_trace(go.Candlestick(
                x=t["day"],
                open=t['open'],
                high=t["high"],
                low=t["low"],
                close=t["close"],
                name=p,
                increasing_line_color=discreteColorMap[p],
                decreasing_line_color=discreteColorMap[p],
                whiskerwidth=.75,  # Width of the horizontal tick at the top/bottom of wicks (0 to 1)
                line_width=3,  # Thickness of the wicks and box border in pixels (default is 1)
                hovertext=custom_hover,
                hoverinfo="text",  # Tells Plotly to show ONLY your custom text
            )
            )
            fig.add_hline(
                y=histAvg,
                line_dash="dashdot",  # Options: "solid", "dot", "dash", "dashdot"
                line_color=discreteColorMap[p],
                line_width=1,
                #annotation_text=f"Today: {histAvg:,.1f}",
                #annotation_position="bottom right",  # Options: "top left", "top right", "bottom left", "bottom right"
            )

        # fig = px.box(t,
        #              x="day",
        #              y='rating',
        #              color="puzzle",
        #              points=False,  # False, #outliers, all, supectedoutliers
        #              boxmode='group',  # overlay or group
        #              color_discrete_map=discreteColorMap,
        #              labels='puzzle',
        #              # hover_data=["ID"],
        #              )
        fig.update_layout(
            title="Weekly Obscurity Trend",
            xaxis_title="Day",
            yaxis_title="Obscurity",
            showlegend=True,
            # margin=dict(l=20, r=20, t=40, b=20),
            # height=400,
            legend=dict(orientation="h", yanchor="bottom", y=-1, xanchor="center", x=.5),
            legend_title_text="Puzzle Curator",
            xaxis_rangeslider_visible = False
        )
        st.plotly_chart(fig, width='content', height='content', config=plConfig)
    with c2:
        t = df.groupby(['clue_type', 'puzzle']).agg(cnts=('clue_ref', 'count')).reset_index()
        t['value'] = (t['cnts'] / t['cnts'].sum()) * 100
        # st.write(t['value'].sum())
        fig = px.bar(
            t,
            x="clue_type",
            y='value',
            color="puzzle",
            text_auto=False,
            barmode='overlay',
            color_discrete_map=discreteColorMap
        )
        fig.update_layout(
            title="Frequency of Clues Types",
            # barnorm='percent',
            xaxis_title="",
            yaxis_title="% of All Clues",
            showlegend=True,
            #margin=dict(l=20, r=20, t=40, b=20),
            # height=400,
            legend=dict(orientation="h", yanchor="bottom", y=-1, xanchor="center", x=.5),
            legend_title_text="Puzzle Curator"
        )
        fig.update_xaxes(categoryorder="total descending")
        st.plotly_chart(fig, width='content', height='content',config= plConfig)
        
    #Build The Side Bar
    t = df.pivot_table(index='puzzle', columns='rating', values='clue_ref', aggfunc='count',fill_value=0)
    #turn the values to percent prio to indexing
    t=t  / t.to_numpy().sum()
    t = t.T.reset_index()
    t.columns = ['Obscurity', 'NY Times', 'USA Today']
    styled_df = t.style.format({
        "Obscurity": "{:,.0f}",
        "NY Times": "{:,.0%}",
        'USA Today': "{:,.0%}",
    }).background_gradient(subset=["NY Times", 'USA Today'], cmap='Blues')\
        .set_properties(subset=['Obscurity'], **{'text-align': 'center'})

    t=df.groupby(['date']).agg({'clue_ref':'count'}).sort_values('date')
    t['cum']=t["clue_ref"].cumsum()
    #st.write(t.iloc[-2]['cum'])
    curr=t.iloc[-1]['cum']
    prev= t.iloc[-2]['cum']

    with st.sidebar.container( border=False):
        #fig=subMakeGauge(curr,prev,f"GROK harvesting thru {t.index[-1].strftime(dtFmt)}",0,False)
        #fig.update_layout(margin=dict(l=0, r=0, t=15, b=0))
        #st.plotly_chart(fig,height=100,width='content', config=plConfig)

        delta= f'{((curr-prev)/prev):.0%}' 
        curr=f'{curr:,.0f}'
        st.metric(f"GROK harvesting thru {t.index[-1].strftime(dtFmt)}",curr, delta, width='stretch' ,height='content' )
        st.table( styled_df, hide_index=True )

        with st.sidebar.popover(f'**Show Obscurity levels**',width='stretch'):
            t = pd.DataFrame.from_dict(levels, orient='index')
            t = t[1:].reset_index().reset_index()
            t.columns = ['Level', 'Feeling', 'Action']
            t['Level'] = t['Level'] + 1
            styled_df = t.style.background_gradient(cmap=ColorMap).set_table_styles([
                 {'selector': 'thead th',
                 'props': [('background-color', 'lightblue'), ('color', 'black'), ('font-weight', 'bold'),
                           ('font-size', '14px')]}
            ]).set_properties(subset=['Level'], **{'number-align': 'center'})
            st.table(styled_df, width='content')

    with st.sidebar.container(border=True):
        st.write("Scope By")
        puzzle = st.multiselect("Curator", df['puzzle'].unique(), default=df['puzzle'].unique() )
        if puzzle==[]:
            puzzle=df['puzzle'].unique()
        start_date = df['date'].min().to_pydatetime()
        end_date = df['date'].max().to_pydatetime()
        if st.radio('Date',['Range','Day'],index=0,horizontal=True)=='Range':
            dateRange = st.slider('Select Span', start_date, end_date, (start_date, end_date),format='ddd MMM D, YYYY',label_visibility='visible')
        else:
            dateRange = st.date_input(
                    " ",
                    value=end_date,
                    min_value=start_date,
                    max_value=end_date,
                format='MM/DD/YYYY',)
            dateRange=[dateRange,dateRange]

    #Filter Selection
    filt=df[(df['puzzle'].isin(puzzle)) & ((df['date'] >= pd.to_datetime(dateRange[0])) & (df['date'] <= pd.to_datetime(dateRange[1])))]
    filt=filt.drop_duplicates()
    if len(filt)==0:
        st.error(f"GROK took a break and didn't harvest for  {','.join(set([e.strftime(dtFmt) for e in dateRange]))}")
    else:
        # Filter Dependent Visuals
        t = filt.pivot_table(index=['answer','answer_length'], columns='puzzle', values='rating', aggfunc=['count', 'median'],
                             margins=True).reset_index()
        tots=df[df['answer'].isin(t['answer'])].groupby('answer').\
            agg({'rating':['count','median'],'constructor':'nunique'}).reset_index()
        tots.columns=[''.join(c) for c in tots.columns]
        x = st.slider("Subtle Hints", 1, min(250,len(t[:-1])),
                75 if len(set(dateRange))>1 else len(t[:-1]))
        t.columns = [' '.join(c).strip() for c in t.columns]
        t = t.merge(tots, on='answer')
        t['median All'] = t['ratingmedian'].astype(int)
        t['% All'] = t['count All'] / t['ratingcount'].sum()
        t = t[1:].sort_values('count All', ascending=False)[:x]
        cmap = plt.get_cmap(ColorMap)
        # Custom alternative:
        # cmap = mcolors.LinearSegmentedColormap.from_list("custom", ["#d73027", "#1a9850"])
        # 2. Sample 5 evenly spaced points from 0.0 to 1.0 and map to keys 1–5
        colorScale = list(range(1,6)) # [1, 2, 3, 4, 5]
        category_colors = {
            k: mcolors.to_hex(cmap(val))
            for k, val in zip(colorScale, np.linspace(0, 1, len(colorScale)))
        }

        word_to_freq = dict(zip(t["answer"], t["count All"]))
        word_to_cat = dict(zip(t["answer"], t["median All"]))

        fontSize=12
        wc = WordCloud(width=400, height=600, relative_scaling=0,
                min_font_size=fontSize, max_font_size=fontSize*3 # colormap="Greys",
        ).generate_from_frequencies(word_to_freq)

        wc.recolor(color_func=category_color_func)
        st.image(wc.to_array(), width='stretch')
        st.info(f"###### *{x} most used answers for puzzles between "
                f"{' and '.join([d.strftime(dtFmt) for d in dateRange], )} from {' and '.join(puzzle)}.*"
                )
        
        with st.expander('Not So Subtle Hints'):
            bgColor='white'
            bgColor=ColorMap
            #t.drop(columns=[c for c in t.columns[1:] if c.find('All') == -1], inplace=True)
            t=t[['answer','answer_length','median All','% All','constructornunique']]
            styled_df = t.head(x).style.format({
            '% All' : '{:,.2%}',
            'answer_length':'{:,.0f}',
            'median All': '{:,.0f}'}).background_gradient(subset=['median All'], cmap=bgColor)

            st.dataframe(styled_df, column_config={

            "answer":st.column_config.TextColumn("Clue Answer"),
            "answer_length":st.column_config.NumberColumn("Length"),
            "% All":st.column_config.NumberColumn("Appears"),
            "median All": st.column_config.NumberColumn("Obscurity"),
            "constructornunique":st.column_config.NumberColumn("Author Bias"),
            }   , width='stretch', hide_index=True, height=750)

        foo = f"{filt.iloc[0]['date'].strftime(dtFmt)} Single Day Rage" if filt['date'].nunique() == 1 else 'Trends for the Geeks'
        with st.expander(foo):
            if filt['date'].nunique() == 1:
                t = filt[filt['puzzle'].isin(puzzle)].groupby(['puzzle', 'day', 'date'],dropna=True).agg(
                    {'rating': 'mean'}).reset_index()
                cols = st.columns(len(t), gap='small')
                for col, (_, r) in zip(cols, t.iterrows()):
                    with col:
                        puzz, puzday, prev, curr = r
                        score = list(levels.keys())[round(curr)]
                        histAvg = df[df['puzzle'] == puzz]['rating'].mean()
                        fig = subMakeGauge(curr, curr, puzz, histAvg, bool(curr))
                        fig.update_layout(height=300, margin=dict(t=30, b=10, l=25, r=25))
                        st.text(f'Kinda {score}', help=levels[score], text_alignment="center", width="stretch")
                        st.plotly_chart(fig, width='content', key=r , config=plConfig)
                        if puzz.startswith('NY'):
                            foo = f"https://www.nytimes.com/crosswords/game/daily/{t['date'].dt.strftime('%Y/%m/%d')}"
                        else:
                            foo="https://play.usatoday.com/crossword"
                        st.link_button(f"Go to {puzz} Puzzle", foo, width='stretch')
            else:
                cols = st.columns(len(filt['puzzle'].unique()), gap='small')
                for col, (_, r) in zip(cols,filt['puzzle'].drop_duplicates().reset_index().iterrows()):
                    with col:
                        i,p = r
                        st.write(p)
                        t = filt[filt['puzzle'] == p].groupby(['constructor','clue_type']).agg(vals=('rating', 'median')).reset_index()
                        #st.write(t)
                        fig=px.bar(
                            t,
                            x="constructor",
                            y='vals',
                            color="clue_type",
                            text_auto=False,
                            barmode='overlay',
                            color_discrete_map=discreteColorMap
                        )
                        fig.update_layout(
                            title="Favored Clue Types",
                            barnorm='percent',
                            #xaxis_title="Curator",
                            yaxis_title="Obscurity",
                            showlegend=True,
                            # margin=dict(l=20, r=20, t=40, b=20),
                            # height=400,
                            legend=dict(orientation="h", yanchor="bottom", y=-1, xanchor="center", x=.1),
                            #legend_title_text="Puzzle Curator"
                        )
                        # grpColors = px.colors.qualitative.G10
                        # fig = go.Figure(data=[go.Pie(
                        #     labels=t['constructor'],
                        #     values=t['vals'],
                        #     textinfo='value+percent',
                        #     textfont_size=12,
                        #     title="",
                        #     marker=dict(colors=grpColors),
                        #     showlegend=False
                        # )])
                        # fig.update_traces(texttemplate='%{label}<br>%{value:.1} (%{percent:.1%})',textposition='inside', marker={'colors': grpColors})
                        # fig.update_layout(
                        #     margin=dict(l=10, r=10, t=0, b=0),
                        #     #legend=dict(orientation="h", yanchor="bottom", y=-.5, xanchor="center", x=.5),
                        #
                        # )
                        st.plotly_chart(fig, width='content', height='content',key=f'pie{p}', config=plConfig)
else:
    st.info(f"👆 {cwFile}  Does Not Exist")

