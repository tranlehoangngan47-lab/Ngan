"""Calendar-based chart windows, independent of ML forecast horizons."""
import pandas as pd
import streamlit as st

PERIODS = ['1D','5D','1M','3M','6M','1Y','5Y','All']


def chart_window(frame, period):
    frame=frame.sort_values('date')
    if frame.empty or period=='All':
        return frame
    if isinstance(period,int):
        return frame.tail(period)
    if period in ('1D','5D'):
        # Daily candles: D shortcuts mean the last 1 or 5 observed sessions.
        return frame.tail(1 if period=='1D' else 5)
    count=int(period[:-1])
    offset=pd.DateOffset(months=count) if period.endswith('M') else pd.DateOffset(years=count)
    start=pd.Timestamp(frame.date.iloc[-1])-offset
    return frame[pd.to_datetime(frame.date).ge(start)]


def timeframe_buttons(key):
    def keep_selection():
        if st.session_state.get(key) is None:
            st.session_state[key]=st.session_state.get('_'+key,'6M')
        st.session_state['_'+key]=st.session_state[key]
    st.segmented_control('Mốc thời gian biểu đồ',PERIODS,selection_mode='single',default=st.session_state.get('_'+key,'6M'),
                         key=key,label_visibility='collapsed',on_change=keep_selection)


def configure_time_axis(fig, symbol, period):
    fig.update_xaxes(type='date',nticks=8,showgrid=False,hoverformat='%d/%m/%Y',
                     rangebreaks=[dict(bounds=['sat','mon'])],rangeslider_visible=False)
    fig.update_layout(uirevision=f'{symbol}:{period}')
