import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np

import os
from wordcloud import WordCloud

st.html("""
<style>
[data-testid="stTable"] table {
    font-size: 12px;
}
</style>
""")

#Globals
levels={
    'Smooth Sailing':'Everything is fine. I’m practically meditating',
    'Mildly Miffed': 'A minor hiccup, like stepping on a Lego with shoes on',
    'Sighing Loudly':'My eye just started twitching, and I’m questioning my life choices',
    'Ready to Flip a Table': 'I am actively drafting a strongly worded email in my head',
    'Full Meltdown':'Everything is on fire, and I am moving to the woods to live off the grid'
}
day_order = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
curators={'NYT':'NY Times','USA':'USA Today'}
dtFmt='%A %b %-d %Y'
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
            # title = {'text': f'{vLabel} ({unit})', "font":{"size": 16}},
            # title=f'##### {dtLabel}',
            delta={'reference': prev, "increasing": {"symbol": "▲", "color": "green"}, "relative": True,
                   "valueformat": ",.2%"},
            number={"font": {"size": 44}, "valueformat": valDict['Emperical']}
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
    st.write(f"###### Crossword Frustration Level for {dts[1].strftime(dtFmt)}")
    t=df[df['date'].isin(dts)].pivot_table(index='puzzle',columns='date',values='rating',aggfunc='mean').reset_index()
    for r in t.index:
        puzz,prev, curr = t.loc[r,t.columns[:]]
        score=list(levels.keys())[round(curr)]
        histAvg=df[df['puzzle']==puzz]['rating'].mean()
        fig=subMakeGauge( curr , prev,puzz, histAvg, True)
        fig.update_layout(height=300, margin=dict(t=30, b=10, l=25, r=25))
        if puzz.startswith('NY'):
            foo=f"https://www.nytimes.com/crosswords/game/daily/{dts[-1].strftime('%Y/%m/%d')}"
        else:
            foo="https://play.usatoday.com/crossword"

        grid = st.grid(len(t), border=True)
        with grid.cell():
            st.text(score, help=levels[score], text_alignment="center", width="stretch")
            st.plotly_chart(fig, width='content', key=puzz)
            st.link_button(f"Go to {puzz} Puzzle", foo,width ='stretch')

    t = df.pivot_table(index='puzzle', columns='rating', values='clue_ref', aggfunc='count')
    #st.write( df.nlargest(2, 'date'))
    foo=f"{int(t.sum().sum()):,}"
    t = t.fillna(0).T.reset_index()
    t.columns = ['Obscurity', 'NY Times', 'USA Today']
    styled_df = t.style.format({
        "Obscurity": "{:,.0f}",
        "NY Times": "{:,.0f}",  # Percentage with + or - sign and 1 decimal
        'USA Today': "{:,.0f}",  # Integer with thousands comma
    }).background_gradient(subset=["NY Times", 'USA Today'], cmap="Pastel1_r")\
        .set_properties(subset=['Obscurity'], **{'text-align': 'center'})

    sidegrid=st.sidebar.grid(2,border=False)
    with sidegrid.cell():
        st.metric(f'*Clues Harvested*',foo,width='stretch' ,height='content' )
        st.table( styled_df, hide_index=True )

    with st.sidebar.popover(f'**Show Obscurity levels**',width='stretch'):
        t = pd.DataFrame.from_dict(levels, orient='index')
        t = t.reset_index().reset_index()
        t.columns = ['Level', 'Feeling', 'Action']
        t['Level'] = t['Level'] + 1
        styled_df = t.style.background_gradient(cmap="RdYlGn_r").set_table_styles([
             {'selector': 'thead th',
             'props': [('background-color', 'lightblue'), ('color', 'black'), ('font-weight', 'bold'),
                       ('font-size', '14px')]}
        ]).set_properties(subset=['Level'], **{'number-align': 'center'})
        st.table(styled_df, width='content')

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
            color_discrete_map={"NY Times": "#1f77b4", "USA Today": "#ff7f0e"}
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
            color_discrete_map={"NY Times": "#1f77b4", "USA Today": "#ff7f0e"}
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

    foo=f"{filt.iloc[0]['date'].strftime(dtFmt)} Puzzle Rage" if filt['date'].nunique()==1 else 'Frequency of Clues (Filter Enabled)'
    with st.expander(foo):
        for p in filt['puzzle'].unique():
            if filt['date'].nunique() > 1:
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
            else:
                t = filt[filt['puzzle'] == p].groupby(['puzzle', 'day','date']).agg({'rating': 'mean'}).reset_index()
                score = list(levels.keys())[round(t.loc[0, 'rating'])]
                st.text(score, help= levels[score], text_alignment="center", width="stretch")
                histAvg = df[df['puzzle'] == t.loc[0, 'puzzle']]['rating'].mean()
                fig = subMakeGauge(t.loc[0, 'rating'], t.loc[0,'rating'], "", histAvg, True)
                st.plotly_chart(fig, width='content',key= t.loc[0,['day','puzzle']])
                if t.loc[0,'puzzle'].startswith('NY'):
                    foo = f"https://www.nytimes.com/crosswords/game/daily/{t['date'].dt.strftime('%Y/%m/%d')}"
                    st.link_button(f"Go to {t.loc[0,'puzzle']} Puzzle", foo, width='stretch')
        st.divider()

    t = filt.pivot_table(index='answer', columns='puzzle', values='rating', aggfunc=['count', 'median'],
                         margins=True).reset_index()
    tots=df[df['answer'].isin(t['answer'])].groupby('answer').\
        agg({'rating':['count','median'],'constructor':'nunique'}).reset_index()
    tots.columns=[''.join(c) for c in tots.columns]

    x = st.slider("# of Rows to View", 1, min(750,len(t)), 25, disabled=False)
    st.info(f"###### *Showing {x} most used answers for puzzles between "
            f"{' and '.join([d.strftime(dtFmt) for d in date_range], )} from {' and '.join(puzzle)}.*"
            )

    t.columns = [' '.join(c).strip() for c in t.columns]
    t=t.merge(tots, on='answer' )
    #st.write(t.columns)
    t['median All'] = t['ratingmedian'].astype(int)
    t['% All'] = t['count All'] / t['ratingcount']
    t = t.sort_values('count All', ascending=False)[1:].head(x)

    cmap = plt.get_cmap("RdYlGn_r")
    # Custom alternative:
    # cmap = mcolors.LinearSegmentedColormap.from_list("custom", ["#d73027", "#1a9850"])
    # 2. Sample 5 evenly spaced points from 0.0 to 1.0 and map to keys 1–5
    colorScale = list(range(1,6)) # [1, 2, 3, 4, 5]
    category_colors = {
        k: mcolors.to_hex(cmap(val))
        for k, val in zip(colorScale, np.linspace(0, 1, len(colorScale)))
    }


    #default_color = "white"  # Gray fallback

    word_to_freq = dict(zip(t["answer"], t["count All"]))
    word_to_cat = dict(zip(t["answer"], t["median All"]))

    def category_color_func(word, **kwargs):
        category = word_to_cat.get(word)
        return category_colors.get(category)

    wc = WordCloud(width=800, height=400, relative_scaling=0,
            min_font_size=10, max_font_size=100 # colormap="RdYlGn",
    ).generate_from_frequencies(word_to_freq)
    wc.recolor(color_func=category_color_func)
    st.image(wc.to_array(), use_container_width=True)

    with st.expander('Not So Subtle Hints'):
        bgColor='white'
        bgColor="RdYlGn_r"
        #t.drop(columns=[c for c in t.columns[1:] if c.find('All') == -1], inplace=True)
        t=t[['answer','median All','% All','constructornunique']]
        styled_df = t.head(x).style.format({
        '% All' : '{:,.0%}',
        'median All': '{:,.0f}'}).background_gradient(subset=['median All'], cmap=bgColor)

        st.dataframe(styled_df, column_config={

        "answer":st.column_config.TextColumn("Clue Answer"),
        "% All":st.column_config.NumberColumn("Frequency"),
        "median All": st.column_config.NumberColumn("Obscurity"),
        "constructornunique":st.column_config.NumberColumn("Favored"),
        }   , use_container_width=True, hide_index=True, height=750)

else:
    st.info(f"👆 {cwFile}  Does Not Exist")

