"""Daily market terminal backed by project data, with no simulated quotes."""
import html,json
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from chart_timeframes import chart_window,timeframe_buttons,configure_time_axis
from smooth_plotly import smooth_chart

GREEN='#20d6a0';RED='#ff637d';GOLD='#f6c85f';BLUE='#68a5ff'

def install_style():
 st.markdown('''<style>
 :root{color-scheme:light}.stApp{background:#eef4fb;color:#182b49}
 .stApp [data-stale="true"]{opacity:1!important;transition:none!important}
 [data-testid="stStatusWidget"]{visibility:hidden}
 [data-testid="stHeader"]{background:#ffffffee;border-bottom:1px solid #dce6f2}.block-container{padding:0 1.5rem 2rem;max-width:1920px}
 [data-testid="stSidebar"]{background:#ffffff;border-right:1px solid #dce6f2}
 h1,h2,h3{letter-spacing:-.025em;color:#18345d}h3{font-size:1.05rem!important}
 .terminal-header{display:flex;align-items:center;justify-content:space-between;padding:14px 18px;margin:0 -1.5rem 0;background:#fff;border-bottom:1px solid #dce6f2;gap:18px}
 .brand-wrap{display:flex;align-items:center;gap:10px;min-width:265px}.brand-logo{width:36px;height:36px;border-radius:11px;display:grid;place-items:center;color:white;font-size:21px;font-weight:900;background:linear-gradient(145deg,#7356f4,#3479ed);box-shadow:0 4px 12px #5d75dd55}
 .brand{font-size:20px;font-weight:800;color:#142b52;letter-spacing:-.6px}.brand em{font-style:normal;color:#496feb}.brand-sub{font-size:12px;color:#4b607c;margin-top:2px}
 .status-pill{font-size:12px;background:#f1f6ff;border:1px solid #d2e0f2;color:#405a7c;border-radius:999px;padding:7px 11px}
 .alpha-nav{display:flex;align-items:center;gap:34px;background:#fff;margin:0 -1.5rem 14px;padding:13px 26px;border-bottom:1px solid #dce6f2;color:#6c7f9b;font-weight:650}.alpha-nav .active{color:#18345d;border-bottom:3px solid #2f6bf2;padding-bottom:11px;margin-bottom:-14px}
 .index-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin:16px 0 20px}
 .index-card{background:#fff;border:1px solid #d8e4f2;border-radius:13px;padding:14px 16px;box-shadow:0 4px 14px #355b8c12}.index-name{font-size:13px;color:#a36900;font-weight:700}.index-price{font-size:23px;font-weight:700;margin:6px 0 2px;font-variant-numeric:tabular-nums}
 .index-change{font-size:13px}.positive{color:#087b50}.negative{color:#c82245}.neutral{color:#886300}
 .panel-label{font-size:14px;color:#18345d;font-weight:700;padding:12px 0 9px;border-top:1px solid #d7e3f1;margin-top:5px}
 .ticker-title{display:flex;align-items:baseline;gap:12px;margin:8px 0}.ticker-symbol{font-size:26px;font-weight:800;color:#18345d}.ticker-name{color:#4b607c;font-size:13px}
 .quote-price{font-size:30px;font-weight:700;font-variant-numeric:tabular-nums}.quote-change{font-size:14px;margin-left:12px}
 .mini-label{font-size:13px;color:#4b607c}.forecast{background:linear-gradient(125deg,#15283c,#121d2d);border:1px solid #2f5279;border-radius:9px;padding:16px;margin:8px 0 14px}
 .forecast-value{font-size:34px;color:#eef6ff;font-weight:700;margin:8px 0 2px}.forecast-note,.forecast .mini-label{font-size:13px;color:#c5d5eb;line-height:1.5}
 .forecast .positive{color:#62e6b5}.forecast .negative{color:#ff8fa6}.forecast .neutral{color:#f3cf70}
 .watch-row{display:flex;justify-content:space-between;padding:11px 0;border-bottom:1px solid #d4e0ee;font-size:14px;color:#18345d}.watch-symbol{font-weight:700;color:#18345d}
 .breadth{display:flex;height:7px;overflow:hidden;border-radius:4px;margin:9px 0}.breadth-legend{display:flex;gap:12px;font-size:13px;color:#4b607c;margin-bottom:14px}
 [data-testid="stMetric"]{background:#fff;border:1px solid #d8e4f2;border-radius:10px;padding:10px!important}[data-testid="stMetricLabel"]{font-size:13px;color:#4b607c}[data-testid="stMetricValue"]{font-size:21px;color:#18345d}
 [data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{color:#4b607c!important;opacity:1!important}
 .stTabs [data-baseweb="tab-list"]{gap:24px;border-bottom:1px solid #cddbeb}.stTabs [data-baseweb="tab"]{font-size:14px;padding:10px 0;height:42px;color:#637895}.stTabs [aria-selected="true"]{color:#1d4c9a!important}
 [data-baseweb="input"],[data-baseweb="select"]>div{background:#fff!important;color:#203a60!important;border-color:#d1deed!important}
 input::placeholder,textarea::placeholder{color:#526781!important;opacity:1!important}
 [data-testid="stDataFrame"]{border:1px solid #d5e1ef;border-radius:8px}button[kind="secondary"]{background:#fff;color:#31527d;border:1px solid #d0deed}
 .st-key-terminal_chart_period button,.st-key-detail_chart_period button{color:#294568!important;background:#fff!important;border-color:#d1deed!important}
 .st-key-terminal_chart_period button[aria-pressed="true"],.st-key-detail_chart_period button[aria-pressed="true"],.st-key-terminal_chart_period button[data-testid="stBaseButton-segmentedControlActive"],.st-key-detail_chart_period button[data-testid="stBaseButton-segmentedControlActive"]{background:#3168ef!important;color:#fff!important}
 @media(max-width:1100px){.st-key-terminal_workspace [data-testid="stHorizontalBlock"]{flex-wrap:wrap}.st-key-terminal_workspace [data-testid="stColumn"]{min-width:100%!important;flex:1 1 100%!important}}
 @media(max-width:1000px){.index-grid{grid-template-columns:repeat(3,1fr)}.block-container{padding:1rem}.brand-sub{display:none}}
 @media(max-width:600px){.index-grid{grid-template-columns:repeat(2,1fr)}.index-price{font-size:19px}.terminal-header{align-items:flex-start}.status-pill{font-size:12px}}
 </style>''',unsafe_allow_html=True)
 st.markdown('''<style>
 :root{color-scheme:dark}.stApp{background:#22262f;color:#e1e4eb}
 .block-container{max-width:1920px;padding:3.5rem 1.8rem 2rem;font-size:13px}
 button[kind="primary"]{background:#3168ef!important;border-color:#3168ef!important;color:#fff!important}
 [data-testid="stHeader"],[data-testid="stSidebar"]{background:#22262f;border-color:#434b5d}
 .terminal-header,.alpha-nav{background:#22262f;border-color:#434b5d;padding-top:8px;padding-bottom:8px}
 .brand,.ticker-symbol,.watch-symbol,.watch-row,h1,h2,h3,h4,.panel-label{color:#e1e4eb!important}
 .brand em{color:#60baff}.brand-logo{background:#39465e;box-shadow:none;border-radius:4px}
 .brand-sub,.ticker-name,.mini-label,.breadth-legend,.alpha-nav,.status-pill{color:#b3bdd0!important}
 .status-pill{background:#292e39;border-color:#434b5d;border-radius:4px}
 .alpha-nav .active{color:#60baff;border-color:#60baff}
 .index-grid{gap:12px;margin:10px 0 14px}
 .index-card,[data-testid="stMetric"],.forecast{background:#22262f;border:1px solid #434b5d;border-radius:5px;box-shadow:none;padding:10px 12px}
 .index-name{color:#b3bdd0;font-size:14px}.index-price{font-size:23px}
 .positive{color:#28d17c}.negative{color:#ff5367}.neutral{color:#e5c66b}
 .watch-row,.panel-label{border-color:#434b5d}.watch-row{padding:8px 0}
 [data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{color:#b3bdd0!important}
 [data-testid="stMetricLabel"],[data-testid="stMetricValue"]{color:#e1e4eb!important}
 [data-baseweb="input"],[data-baseweb="select"]>div{background:#292e39!important;color:#e1e4eb!important;border-color:#434b5d!important;border-radius:4px}
 input::placeholder,textarea::placeholder{color:#aab6ca!important}
 button[kind="secondary"]{background:#292e39;color:#d7e2f3;border-color:#434b5d;border-radius:4px}
 [data-testid="stDataFrame"]{border-color:#434b5d;border-radius:4px}
 .st-key-terminal_chart_period button,.st-key-detail_chart_period button{background:#292e39!important;color:#d7e2f3!important;border-color:#434b5d!important}
 .forecast .mini-label,.forecast-note{color:#c5d5eb!important}
 </style>''',unsafe_allow_html=True)

def header(date,status=''):
 st.markdown(f'<div class="terminal-header"><div class="brand-wrap"><div class="brand-logo">A</div><div><div class="brand">AI DSC <em>Market</em> <span class="status-pill">BETA</span></div><div class="brand-sub">Công cụ đầu tư chứng khoán thế hệ mới, được tăng cường bởi AI</div></div></div></div><div class="alpha-nav"><span class="active">⌁ &nbsp; Thị trường</span><span style="margin-left:auto" class="status-pill">{html.escape(status)} &nbsp; | &nbsp; NẾN ĐÓNG · {html.escape(str(date))}</span></div>',unsafe_allow_html=True)

@st.cache_data(ttl=60)
def market_snapshot(prices):
 last=prices.sort_values(['symbol','date']).groupby('symbol',sort=False).tail(2).copy()
 last['previous_close']=last.groupby('symbol').close.shift()
 last['previous_date']=last.groupby('symbol').date.shift()
 last=last.groupby('symbol',sort=False).tail(1);last['change_pct']=(last.close/last.previous_close-1)*100
 return last

def index_strip(live_indices=None):
 columns=st.columns(5,gap='small')
 for column,symbol in zip(columns,['VNINDEX','VN30','HNX','UPCOM','HNX30']):
  p=Path('data/dnse_alltime/raw')/(symbol+'.json')
  if not p.exists():continue
  b=json.loads(p.read_text())['body'];g=pd.DataFrame({'t':b['t'],'close':b['c']}).sort_values('t');g['date']=pd.to_datetime(g.t,unit='s',utc=True).dt.tz_convert('Asia/Ho_Chi_Minh').dt.strftime('%Y-%m-%d');g=g[~g.date.duplicated(keep=False)]
  if len(g)<2:continue
  value=float(g.close.iloc[-1]);change=value-float(g.close.iloc[-2]);pct=change/float(g.close.iloc[-2])*100;cls='positive' if change>0 else 'negative' if change<0 else 'neutral'
  date=g.date.iloc[-1]
  live=(live_indices or {}).get(symbol)
  if live and live.get('event_time','')[:10]==str(pd.Timestamp.now(tz='Asia/Ho_Chi_Minh').date()) and live.get('valueIndexes'):
   value=float(live['valueIndexes']);change=float(live.get('changedValue') or 0);pct=float(live.get('changedRatio') or 0);date=live['event_time'][11:19];cls='positive' if change>0 else 'negative' if change<0 else 'neutral'
  # Daily history remains separate from the live quote displayed above it.
  history=g.copy();history['pct']=history.close.pct_change()*100;history=history.tail(45)
  details=[f'{row.date} · {float(row.close):,.1f} điểm\n{float(row.pct):+.1f}% so với phiên trước' for row in history.itertuples()]
  fig=go.Figure(go.Scatter(x=history.date.tolist(),y=history.close.astype(float).tolist(),
      mode='lines+markers',marker=dict(size=3,opacity=.3),line=dict(color='#28d17c' if change>=0 else '#ff5367',width=1.5),
      customdata=details,hovertemplate='%{x}<br>%{y:,.1f} điểm<extra></extra>',name=symbol))
  fig.update_layout(height=170,template='plotly_dark',paper_bgcolor='#22262f',plot_bgcolor='#22262f',
      margin=dict(l=6,r=6,t=6,b=6),showlegend=False,hovermode='closest',clickmode='event',dragmode=False,
      hoverlabel=dict(bgcolor='#292e39',font=dict(color='#e1e4eb',size=11)),uirevision=f'index-{symbol}')
  fig.update_xaxes(type='category',visible=False,fixedrange=True)
  fig.update_yaxes(showticklabels=False,showgrid=True,gridcolor='#363e4e',zeroline=False,fixedrange=True,nticks=3)
  with column:
   with st.container(border=True,key=f'index_card_{symbol}'):
    st.markdown(f'<div class="index-name">{symbol}</div><div class="index-price {cls}">{value:,.1f}</div><div class="index-change {cls}">{change:+,.1f} ({pct:+.1f}%) <span class="mini-label">· {date}</span></div>',unsafe_allow_html=True)
    smooth_chart(fig,key=f'index_history_{symbol}',config={'displayModeBar':False,'scrollZoom':False},point_details=True)

def candle(g,symbol,overlays,length):
 g=g.sort_values('date').copy();g['MA20']=g.close.rolling(20).mean();g['MA50']=g.close.rolling(50).mean();std=g.close.rolling(20).std();g['BB_upper']=g.MA20+2*std;g['BB_lower']=g.MA20-2*std;g=chart_window(g,length)
 fig=make_subplots(rows=2,cols=1,shared_xaxes=True,vertical_spacing=.035,row_heights=[.78,.22])
 fig.add_trace(go.Candlestick(x=g.date,open=g.open,high=g.high,low=g.low,close=g.close,name=symbol,increasing_line_color=GREEN,decreasing_line_color=RED),row=1,col=1)
 for name,color in [('MA20',GOLD),('MA50',BLUE),('BB_upper','#776ba7'),('BB_lower','#776ba7')]:
  if name in overlays:fig.add_trace(go.Scatter(x=g.date,y=g[name],name=name,line=dict(color=color,width=1.2)),row=1,col=1)
 fig.add_trace(go.Bar(x=g.date,y=g.volume,name='Khối lượng',marker_color=np.where(g.close>=g.open,GREEN,RED),opacity=.65),row=2,col=1)
 fig.update_layout(template='plotly_dark',paper_bgcolor='#0b0f17',plot_bgcolor='#0b0f17',height=445,margin=dict(l=0,r=5,t=8,b=0),xaxis_rangeslider_visible=False,showlegend=True,legend=dict(orientation='h',y=1.1,x=0,font=dict(size=11)),font=dict(color='#9bacc5',size=11),hovermode='x unified',dragmode='pan')
 configure_time_axis(fig,symbol,length);fig.update_yaxes(gridcolor='#1e2939',side='right',zeroline=False)
 fig.update_yaxes(tickformat=',.1f',hoverformat=',.1f',row=1,col=1)
 fig.update_traces(hovertemplate='%{y:,.1f}<extra>%{fullData.name}</extra>',selector=dict(type='scatter'))
 return fig

def render(prices,pred,meta,hkey,horizon_label,threshold=.5,horizon_options=None,live_snapshot=None,market_date=None,live_state=None):
 snapshot=live_snapshot if live_snapshot is not None else market_snapshot(prices);latest=market_date or prices.date.max();market=snapshot[snapshot.date.eq(latest)].merge(meta[['symbol','name','exchange']],on='symbol',how='left')
 # Filter against latest common market date; suspended/stale symbols are not shown as live quotes.
 market=market.merge(pred[['symbol','probability_up','direction']],on='symbol',how='left',validate='one_to_one')
 up=int(market.change_pct.gt(0).sum());down=int(market.change_pct.lt(0).sum());flat=int(market.change_pct.eq(0).sum());total=max(up+down+flat,1)
 left,center,right=st.columns([1.15,2.1,1.0],gap='medium')
 with left:
  st.markdown('<div class="panel-label">BẢNG GIÁ THỊ TRƯỜNG</div>',unsafe_allow_html=True)
  exchange=st.selectbox('Sàn',['Tất cả','HOSE','HNX','UPCoM'],label_visibility='collapsed')
  query=st.text_input('Tìm mã hoặc doanh nghiệp',placeholder='Tìm mã, tên doanh nghiệp…',key='terminal_search')
  view=market if exchange=='Tất cả' else market[market.exchange.eq(exchange)]
  if query:view=view[view.symbol.str.contains(query,case=False,regex=False)|view.name.fillna('').str.contains(query,case=False,regex=False)]
  view=view.sort_values('volume',ascending=False).reset_index(drop=True)
  show=view[['symbol','close','change_pct','volume']].rename(columns={'symbol':'Mã','close':'Giá','change_pct':'% đổi','volume':'KL'})
  def shade(v):return 'color: '+('#28d17c' if pd.notna(v) and v>0 else '#ff5367' if pd.notna(v) and v<0 else '#e5c66b')
  styled=show.style.map(shade,subset=['% đổi']).format({'Giá':'{:,.1f}','% đổi':'{:+.1f}','KL':'{:,.0f}'},na_rep='—')
  event=st.dataframe(styled,hide_index=True,width='stretch',height=423,on_select='rerun',selection_mode='single-row',key='terminal_quotes')
  if event.selection.rows and event.selection.rows[0]<len(view):
   selected=view.iloc[event.selection.rows[0]].symbol
   if selected!=st.session_state.get('_last_table_symbol'):
    st.session_state['terminal_symbol']=selected;st.session_state['_last_table_symbol']=selected
  st.caption(f'{len(view):,} mã · Cập nhật tự động 3 giây · chọn dòng để xem biểu đồ')
  st.download_button('Tải bảng giá CSV',view.to_csv(index=False).encode('utf-8-sig'),'bang_gia.csv','text/csv',width='stretch')
 with center:
  symbols=sorted(prices.symbol.unique())
  with st.form('terminal_symbol_search',border=False):
   search_input,search_action=st.columns([3,1])
   requested=search_input.text_input('Tìm mã cổ phiếu',placeholder='Nhập mã, ví dụ FPT',key='terminal_symbol_query',label_visibility='collapsed')
   submitted=search_action.form_submit_button('Tìm kiếm',width='stretch')
  if submitted:
   code=requested.strip().upper()
   if code in symbols:st.session_state['terminal_symbol']=code
   elif not code:st.warning('Vui lòng nhập mã cổ phiếu.')
   else:st.warning(f'Không tìm thấy mã “{code}”.')
  c1,c2=st.columns([1.1,1])
  if st.session_state.get('terminal_symbol') not in symbols:st.session_state['terminal_symbol']='FPT' if 'FPT' in symbols else symbols[0]
  symbol=c1.selectbox('Cổ phiếu',symbols,key='terminal_symbol',label_visibility='collapsed')
  c2.caption('Biểu đồ nến ngày · 1D')
  length=st.session_state.get('terminal_chart_period',st.session_state.get('_terminal_chart_period','6M')) or '6M'
  g=prices[prices.symbol.eq(symbol)].sort_values('date').copy()
  if live_state:
   from realtime_market import append_live_bar
   g=append_live_bar(g,live_state,symbol)
  last=g.iloc[-1];change=(last.close/g.close.iloc[-2]-1)*100 if len(g)>1 else 0;cls='positive' if change>0 else 'negative' if change<0 else 'neutral'
  names=meta[meta.symbol.eq(symbol)];name=names.name.iloc[0] if len(names) else symbol
  st.markdown(f'<div class="ticker-title"><span class="ticker-symbol">{symbol}</span><span class="ticker-name">{html.escape(str(name))}</span></div><div><span class="quote-price {cls}">{last.close:,.1f}</span><span class="quote-change {cls}">{change:+.1f}%</span><span class="mini-label"> · {last.date}</span></div>',unsafe_allow_html=True)
  overlays=st.multiselect('Chỉ báo',['MA20','MA50','BB_upper','BB_lower'],default=['MA20','MA50'],label_visibility='collapsed')
  smooth_chart(candle(g,symbol,overlays,length),key='terminal_price_chart',config={'scrollZoom':True})
  timeframe_buttons('terminal_chart_period')
  a,b,c=st.columns(3);a.metric('Mở cửa',f'{last.open:,.1f}');b.metric('Cao / thấp',f'{last.high:,.1f} / {last.low:,.1f}');c.metric('Khối lượng',f'{last.volume:,.0f}')
  st.caption('Giá theo đơn vị nguồn DNSE · Nến mới nhất có thể đang hình thành · Cuộn để phóng to, kéo để di chuyển')
 with right:
  st.markdown('<div class="panel-label">DỰ BÁO MACHINE LEARNING</div>',unsafe_allow_html=True)
  if horizon_options:
   st.selectbox('Kỳ hạn dự báo',list(horizon_options),key='forecast_horizon',help='Kỳ hạn tính theo phiên giao dịch. Lựa chọn áp dụng cho toàn bộ dashboard.')
  p=pred[pred.symbol.eq(symbol)]
  if len(p):
   row=p.iloc[0];direction='TĂNG' if row.direction=='Tang' else 'GIẢM';cls='positive' if direction=='TĂNG' else 'negative'
   st.markdown(f'<div class="forecast"><div class="mini-label">{symbol} · {horizon_label}</div><div class="forecast-value">{row.probability_up:.1%}</div><div class="forecast-note">Xác suất tăng</div><div class="{cls}" style="margin:12px 0;font-weight:700">Xu hướng {direction}</div><div class="forecast-note">Ngày dữ liệu: {row.date}<br>Cuối kỳ ước tính: {row.estimated_target_date}</div></div>',unsafe_allow_html=True)
   st.progress(float(row.probability_up));st.caption(f'Ngưỡng phân loại tăng của mô hình: {threshold:.1%}.')
   if hkey=='t2':st.caption(f"Mua dự kiến: {row.estimated_entry_date}. Xác suất giá đóng cửa ngày hàng về cao hơn giá mở cửa phiên mua; chưa trừ phí, thuế.")
  else:st.info('Mã này chưa đủ điều kiện để dự báo.')
  st.caption('Xác suất chưa hiệu chỉnh. Ngày cuối kỳ chưa loại ngày lễ. Dự báo hỗ trợ phân tích, chưa chứng minh hiệu quả đầu tư.')
  st.markdown('<div class="panel-label">ĐỘ RỘNG THỊ TRƯỜNG</div>',unsafe_allow_html=True)
  st.markdown(f'<div class="breadth"><span style="width:{up/total*100}%;background:{GREEN}"></span><span style="width:{flat/total*100}%;background:{GOLD}"></span><span style="width:{down/total*100}%;background:{RED}"></span></div><div class="breadth-legend"><span class="positive">{up} tăng</span><span class="neutral">{flat} đứng</span><span class="negative">{down} giảm</span></div>',unsafe_allow_html=True)
  st.markdown('<div class="panel-label">DANH SÁCH THEO DÕI</div>',unsafe_allow_html=True)
  watch=st.multiselect('Mã theo dõi',symbols,default=[s for s in ['FPT','HPG','MBB','TCB'] if s in symbols],label_visibility='collapsed',key='terminal_watch')
  for code in watch:
   r=snapshot[snapshot.symbol.eq(code)].iloc[0];v=r.change_pct;cls='positive' if v>0 else 'negative' if v<0 else 'neutral'
   st.markdown(f'<div class="watch-row"><span class="watch-symbol">{code}</span><span>{r.close:,.1f}</span><span class="{cls}">{v:+.1f}%</span></div>',unsafe_allow_html=True)
  st.caption('Danh sách theo dõi lưu trong phiên làm việc. Mã ngừng giao dịch có thể có ngày giá cũ.')
  foreign_path=Path('outputs/additional_data/foreign_daily_available.csv')
  if foreign_path.exists():
   foreign=pd.read_csv(foreign_path);foreign=foreign[foreign.symbol.eq(symbol)].sort_values('date')
   if len(foreign):
    row=foreign.iloc[-1];net=row.totalBuyVolume-row.totalSellVolume;cls='positive' if net>=0 else 'negative'
    st.markdown(f'<div class="panel-label">KHỐI NGOẠI · {row.date}</div><div class="watch-row"><span>Mua / bán ròng</span><span class="{cls}">{net:+,.0f} CP</span></div>',unsafe_allow_html=True)
