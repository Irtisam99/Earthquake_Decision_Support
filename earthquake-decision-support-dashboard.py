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
        labels=['low','medium','high','critical'],
    )

    # Tectonic type
    df['tectonic_type']=np.where(
        df['depth']<70,'Crustal',
        np.where(
            df['depth']<300,'intermdediate','Deep'
        )
    )


    return df


if uploaded_file is not None:
    st.markdown("Uploaded file Successfully!")
    df=load_and_process_data(uploaded_file)
