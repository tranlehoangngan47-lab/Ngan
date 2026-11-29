from pathlib import Path
import json
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from terminal_workspace import install_style,header,index_strip,render
from terminal_workspace import market_snapshot
from market_overview import render_overview
from market_overview import QUOTES
from realtime_market import shared_feed,live_status,project_snapshot,append_live_bar,combined_quotes
from chart_timeframes import chart_window,timeframe_buttons,configure_time_axis
from smooth_plotly import smooth_chart
st.set_page_config(page_title='DSC Market | Bảng giá & dự báo',layout='wide',page_icon='📈',initial_sidebar_state='collapsed')
install_style()
ROOT=Path('data/dnse_market');OUT=Path('outputs');LIVE=Path('data/dnse_live')
expanded=Path('outputs/expanded/COMPLETE.json').exists() and st.sidebar.checkbox('Dùng lịch sử mở rộng và 31 đặc trưng',value=True)
if expanded:ROOT=Path('data/dnse_alltime')
horizon_options={'1 tuần · 5 phiên':'1w','1 tháng · 21 phiên':'1m','6 tháng · 126 phiên':'6m','1 năm · 252 phiên':'12m'}
if expanded and Path('outputs/expanded/t2/READY.json').exists():horizon_options={'T+2 · Hàng về có thể bán':'t2',**horizon_options}
if st.session_state.get('forecast_horizon') not in horizon_options:
 st.session_state['forecast_horizon']=st.session_state.get('_saved_forecast_horizon',next(iter(horizon_options)))
 if st.session_state['forecast_horizon'] not in horizon_options:st.session_state['forecast_horizon']=next(iter(horizon_options))
horizon_label=st.session_state['forecast_horizon']
st.session_state['_saved_forecast_horizon']=horizon_label
hkey=horizon_options[horizon_label]
OUT=OUT/('expanded' if expanded else 'long_horizon')/hkey
@st.cache_data(ttl=60)
def load(path,stamp):return pd.read_csv(path)
def read(path):
 path=Path(path);return load(str(path),path.stat().st_mtime_ns)
def info(path):return json.loads(Path(path).read_text(encoding='utf-8')) if Path(path).exists() else {}
if st.sidebar.button('Nạp lại dữ liệu'):st.cache_data.clear();st.rerun()
price_path=ROOT/'prices_daily_all.csv' if expanded else LIVE/'prices.csv';pred_path=OUT/'deployment_predictions.csv' if expanded else LIVE/f'predictions_{hkey}.csv'
if not price_path.exists() or not pred_path.exists():st.info('Dữ liệu đang được chuẩn bị. Vui lòng nạp lại sau.');st.stop()
prices=read(price_path);pred=read(pred_path);meta=read('data/dnse_inventory/stocks.csv');pred=pred.merge(meta[['symbol','name','exchange']],on='symbol',how='left');summary=info(OUT/'training_summary.json')
feed=shared_feed(meta.symbol.tolist())
base_snapshot=market_snapshot(prices)
market_dates=sorted(prices.date.dropna().unique())
@st.fragment(run_every=3)
def live_header():
 state=feed.snapshot()
 header(prices.date.max(),status=live_status(state))
 index_strip(state.get('indices',{}))
live_header()
st.sidebar.write('HOSE · HNX · UPCoM');st.sidebar.caption('Kỳ hạn tính theo phiên giao dịch, không phải số ngày lịch. Chỉ dùng nến ngày hoàn tất. Mỗi kỳ hạn có mô hình riêng.')
def choose_workspace(name):
 st.session_state['market_workspace']=name
workspace=st.session_state.get('market_workspace','Toàn cảnh thị trường')
with st.container(key='market_navigation'):
 overview_nav,detail_nav,chart_menu,spacer=st.columns([1.4,1.6,1.8,4],vertical_alignment='center')
 overview_nav.button('Toàn cảnh thị trường',key='nav_overview',type='primary' if workspace=='Toàn cảnh thị trường' else 'secondary',width='stretch',on_click=choose_workspace,args=('Toàn cảnh thị trường',))
 detail_nav.button('Thị trường chuyên sâu',key='nav_detail',type='primary' if workspace=='Thị trường chuyên sâu' else 'secondary',width='stretch',on_click=choose_workspace,args=('Thị trường chuyên sâu',))
 view=chart_menu.selectbox('Chế độ hiển thị',['Bản đồ nhiệt giá','Biểu đồ ngành'],key='overview_view',label_visibility='collapsed',on_change=choose_workspace,args=('Toàn cảnh thị trường',))
@st.fragment(run_every=3)
def live_workspace():
 if st.session_state.get('forecast_horizon',horizon_label)!=horizon_label:
  st.rerun(scope='app')
 state=feed.snapshot()
 snapshot,latest,previous=project_snapshot(base_snapshot,state,market_dates[-1],market_dates[-2] if len(market_dates)>1 else market_dates[-1])
 if workspace=='Toàn cảnh thị trường':
  cached=pd.read_csv(QUOTES) if QUOTES.exists() else pd.DataFrame()
  quotes=combined_quotes(state,cached)
  if len(market_dates)>1:
   render_overview(snapshot,meta,latest,previous,view=view,quotes_override=quotes)
  with st.container(key='terminal_workspace'):
   render(prices,pred,meta,hkey,horizon_label,summary.get('threshold',.5),horizon_options=horizon_options,live_snapshot=snapshot,market_date=latest,live_state=state)
 else:
  symbols=sorted(prices.symbol.unique())
  if st.session_state.get('detail_symbol') not in symbols:st.session_state['detail_symbol']='FPT' if 'FPT' in symbols else symbols[0]
  with st.form('stock_detail_search',border=False):
   search_field,search_button=st.columns([4,1])
   requested=search_field.text_input('Tìm mã cổ phiếu',placeholder='Nhập mã, ví dụ FPT',key='detail_symbol_query',label_visibility='collapsed')
   submitted=search_button.form_submit_button('Tìm kiếm',width='stretch')
  if submitted:
   code=requested.strip().upper()
   if code in symbols:st.session_state['detail_symbol']=code
   elif not code:st.warning('Vui lòng nhập mã cổ phiếu.')
   else:st.warning(f'Không tìm thấy mã “{code}”.')
  symbol=st.selectbox('Chọn cổ phiếu',symbols,key='detail_symbol');length=st.session_state.get('detail_chart_period',st.session_state.get('_detail_chart_period','6M')) or '6M'
  g=append_live_bar(prices[prices.symbol==symbol].sort_values('date').copy(),state,symbol)
  g['MA20']=g.close.rolling(20).mean();g['MA50']=g.close.rolling(50).mean();std=g.close.rolling(20).std();g['BB_upper']=g.MA20+2*std;g['BB_lower']=g.MA20-2*std;g=chart_window(g,length)
  fig=go.Figure(go.Candlestick(x=g.date,open=g.open,high=g.high,low=g.low,close=g.close,name=symbol))
  for col in ['MA20','MA50','BB_upper','BB_lower']:fig.add_scatter(x=g.date,y=g[col],name=col,line={'width':1})
  configure_time_axis(fig,symbol,length)
  fig.update_layout(template='plotly_dark',paper_bgcolor='#0b0f17',plot_bgcolor='#0b0f17',height=500,xaxis_rangeslider_visible=False,margin=dict(l=10,r=10,t=20,b=10));fig.update_yaxes(tickformat=',.1f',hoverformat=',.1f');fig.update_traces(hovertemplate='%{y:,.1f}<extra>%{fullData.name}</extra>',selector=dict(type='scatter'));smooth_chart(fig,key='detail_price_chart');timeframe_buttons('detail_chart_period')
  volume=go.Figure(go.Bar(x=g.date,y=g.volume,name='Khối lượng'))
  volume.update_layout(template='plotly_dark',paper_bgcolor='#0b0f17',plot_bgcolor='#0b0f17',height=180,margin=dict(l=10,r=10,t=10,b=25))
  configure_time_axis(volume,symbol,length);smooth_chart(volume,key='detail_volume_chart',config={'displayModeBar':False})
  p=pred[pred.symbol==symbol]
  if len(p):
   st.success(f"{symbol} • {horizon_label} • xác suất tăng {p.iloc[0].probability_up:.1%} • ngày dữ liệu {p.iloc[0].date}")
   if hkey=='t2':st.caption('So sánh giá đóng cửa ngày hàng về với giá mở cửa phiên mua kế tiếp ngày dữ liệu. Có thể bán từ phiên chiều T+2 khi cổ phiếu đã được phân bổ; mô hình không dự báo giá khớp lệnh cụ thể.')
  else:st.info('Chưa đủ điều kiện dữ liệu hoặc thanh khoản để dự báo.')
  st.caption('Giá/nến cập nhật từ WebSocket · ML dùng nến ngày đã hoàn tất, ngày dự báo ghi riêng trên thẻ.')
live_workspace()
