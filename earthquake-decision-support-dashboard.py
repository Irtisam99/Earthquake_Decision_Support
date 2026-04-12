"""
Earthquake Decision Support Dashboard
- pip install streamlit
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime,timedelta
import warnings

from fontTools.misc.plistlib import end_data

warnings.filterwarnings('ignore')
st.set_page_config(
    layout='wide',
    page_title='Earthquake Decision Support Dashboard',
    initial_sidebar_state='expanded',
)
# Adding a page title

st.title('Earthquake Decision Support Dashboard')
st.markdown(
    "**Real time monitoring,clustering and decision support for geologists**"
)

# Uploading CSV file
uploaded_file=st.file_uploader("Upload a Earthquake CSV file",type=['csv'])
def load_and_process_data(uploaded_file):
    # Step 1: Read CSV to df
    df=pd.read_csv(uploaded_file)
    # Initial cols: time ,place,latitude, longitude,depth,magnitude

    # Step2: Convert the time column int datetime format for data manipulation
    df['time']=pd.to_datetime(
        df['time'],format='%Y-%m-%d %H:%M:%S.%f',errors='coerce')

    #Step3 : Drop rows where time values is null
    df=df.dropna(subset=['time'])

    # Time Features
    # Convert a datatime into seperate data,year,month,hour etc columns
    df['date']=df['time'].dt.date
    df['year']=df['time'].dt.year
    df['month']=df['time'].dt.month
    df['hour']=df['time'].dt.hour
    df['day_of_week']=df['time'].dt.day_name()

    # Risk level
    df['risk_level']=pd.cut(
        df['magnitude'],
        bins=[0,4.0,5.5,6.5,np.inf],
        labels=['Low','Moderate','High','Critical'],
    )

    # Tectonic type
    df['tectonic_type']=np.where(
        df['depth']<70,'Crustal',
        np.where(
            df['depth']<300,'intermdediate','Deep'
        )
    )

    # Cluster Detection
    df=df.sort_values('time').reset_index(drop=True)
    # for example:eq1 =100,eq2=200,eq3=350
    # so 0,100,150
    df['hours_since_prev']=df['time'].diff().dt.total_seconds()/3600
    df['hours_since_prev']=df['hours_since_prev'].fillna(0)
    df['cluster_flag']=df['hours_since_prev']<24

    return df


if uploaded_file is not None:
    st.markdown("Uploaded file Successfully!")
    with st.spinner('Loading data...'):
        df = load_and_process_data(uploaded_file)

    # Sidebar
    st.sidebar.header("Filters")

    # Time
    time_window=st.sidebar.selectbox(
        "Time Window",
        ["All Time","Last 7 days","Last 30 days","Last 90 days",'Custom']

    )
    if time_window=='Custom':
        start_date=st.sidebar.date_input("Start Date",df['date'].min())
        end_data=st.sidebar.date_input("End Date",df['date'].max())
        filter_df=df[(df['date']>=start_date) & (df['date']<=end_data) ]

    else:
        days={
            'All Time':9999,
            'Last 7 days':7,
            'Last 30 days':30,
            'Last 90 days':90,
        }
        cutoff=df['time'].max()-timedelta(days=days[time_window])
        filter_df=df[df['time']>=cutoff]

    # Magnitude and depth
    mag_range=st.sidebar.slider("Magnitude",
                               float(df['magnitude'].min()),float(df['magnitude'].max()),
                                (float(df['magnitude'].min()),float(df['magnitude'].max())),)

    depth_range = st.sidebar.slider("Depth(km)",
                                  float(df['depth'].min()), float(df['depth'].max()),
                                  (float(df['depth'].min()), float(df['depth'].max())), )

    # Risk & Tectonic

    risk_levels=st.sidebar.multiselect("Risk Level",
                                       ['Low',"Moderate",'High','Critical'],
                                       default=['Low','Moderate','High','Critical']

                                    )

    tectonic_types=st.sidebar.multiselect("Tectonic Type",
                                       ['Crustal','Intermediate','Deep'],
                                       default=['Crustal','Intermediate','Deep']
                                       )
    # Apply filters
    filter_df = filter_df[
        (filter_df['magnitude'].between(mag_range[0], mag_range[1])) &
        (filter_df['depth'].between(depth_range[0], depth_range[1])) &
        (filter_df['risk_level'].isin(risk_levels)) &
        (filter_df['tectonic_type'].isin(tectonic_types))
        ]

    # Executive summary

    st.markdown("---") # Creates a horizontal line
    # Section starts with header
    st.header("Executive Summary")
    col1,col2,col3,col4,col5=st.columns(5)

    total_events=len(filter_df)
    critical_events=len(filter_df[filter_df['risk_level']=='critical'])
    recent_24h=len(filter_df[filter_df['time']>=(filter_df['time'].max()-timedelta(hours=24))])
    avg_mag=filter_df['magnitude'].mean()
    max_mag=filter_df['magnitude'].max()

    with col1:
        st.metric("Total Events",total_events)
    with col2:
        st.metric("Critical Events (M>=6.5)",critical_events)
    with col3:
        st.metric("Recent 24 Hours",recent_24h)
    with col4:
        st.metric("Average Magnitude",f"{avg_mag:.2f}")
    with col5:
        st.metric("Max Magnitude",f"{max_mag:.2f}")


    # Alert System
    st.markdown("---")
    st.header("Current Alerts")

    now=datetime.now()
    recent_events=filter_df[filter_df['time']>=(now-timedelta(hours=24))]
    alert_df=recent_events[recent_events['magnitude']>=4.5].copy()
    alert_df['time_ago']=(now-alert_df['time']).dt.total_seconds()/3600

    if len(alert_df)>0:
        st.error(f"High-risk events in last 24h: {len(alert_df)}")
        for _,row in alert_df.head(6).iterrows():
            st.warning(f"**M{row['magnitude']:.1f}** - {row['place'][:50]} | {row['time_ago']:.1f}h ago")
    else:
        st.success("No high risk events in last 24h")


    # Trends
    st.markdown("---")
    st.header("Risk Trends")
    col1,col2=st.columns(2)

    with col1:
        fig_pie=px.pie(
            filter_df['risk_level'].value_counts().reset_index(),
            values='count',
            names='risk_level',
            title='Risk Distribution'

        )

        st.plotly_chart(
            fig_pie,use_container_width=True
        )

        hourly=filter_df.groupby('hour').size().reset_index(name='count')
        fig_hour=px.bar(
            hourly,
            x='hour',
            y='count',
            title='Events by hour'
        )
        st.plotly_chart(
            fig_hour,use_container_width=True
        )

    with col2:
        daily=filter_df.groupby('date').size().reset_index(name='count')
        fig_daily=px.line(
            daily,
            x='date',
            y='count',
            title="Daily Rate",
            markers=True,
        )
        fig_daily.add_hline(
            y=daily['count'].mean(),
            line_dash='dash',
            annotation_text="Avg"
        )
        st.plotly_chart(
            fig_daily,use_container_width=True
        )

        fig_mag=px.scatter(
            filter_df,
            x='time',
            y='magnitude',
            color='risk_level',
            color_discrete_map={'Low': '#90EE90',
                                'Moderate': '#FFD700',
                                'High': '#FFA500',
                                'Critical': '#FF4500'},
            title='Magnitude Over Time',
        )
        st.plotly_chart(
            fig_mag,use_container_width=True
        )


    # Hazard Mapping
    st.markdown("---")
    st.header("Risk Map")
    fig_map=px.scatter_mapbox(
        filter_df,
        lat='latitude',
        lon='longitude',
        size='magnitude',
        color='magnitude',
        color_continuous_scale="Reds",
        size_max=20,
        opacity=0.8,
        hover_name='place',
        hover_data=['risk_level','depth','time','tectonic_type'],
        mapbox_style="open-street-map",
        zoom=3

    )
    fig_map.update_layout(height=600,margin=dict(r=0,t=40,l=0,b=0))
    st.plotly_chart(
        fig_map,use_container_width=True
    )


