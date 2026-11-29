from pathlib import Path
import json
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
st.set_page_config(page_title='DSC | Phân tích cổ phiếu',layout='wide')
st.title('Dự báo xu hướng cổ phiếu Việt Nam')
st.caption('Bản mẫu nghiên cứu Công nghệ tài chính • DSC • Dữ liệu nghiên cứu kết thúc 30/06/2026')
@st.cache_data
def load(path):return pd.read_csv(path)
root=Path('data/dnse_market');out=Path('outputs')
if not (out/'latest_predictions.csv').exists():
 st.info('Đang chuẩn bị dữ liệu và huấn luyện mô hình. Chưa có kết quả dự báo.');st.stop()
prices=load(root/'prices_daily_all.csv');pred=load(out/'latest_predictions.csv');meta=load('data/dnse_inventory/stocks.csv')
pred=pred.merge(meta[['symbol','name','exchange']],on='symbol',how='left')
a,b,c=st.columns(3);a.metric('Mã có dữ liệu',prices.symbol.nunique());b.metric('Mã đủ điều kiện dự báo',len(pred));c.metric('Ngày dữ liệu cuối',prices.date.max())
st.warning('Kết quả minh họa từ dữ liệu lịch sử, chưa xác minh hoàn toàn cách điều chỉnh giá và độ đầy đủ của danh mục quá khứ. Xác suất do mô hình ước lượng, không phải mức chắc chắn của tín hiệu.')
tab1,tab2,tab3=st.tabs(['Toàn thị trường','Chi tiết cổ phiếu','Đánh giá mô hình'])
with tab1:
 exchange=st.multiselect('Sàn hiện tại',sorted(pred.exchange.dropna().unique()),default=sorted(pred.exchange.dropna().unique()))
 view=pred[pred.exchange.isin(exchange)].copy();view['probability_up']=view.probability_up.round(3)
 st.dataframe(view.rename(columns={'symbol':'Mã','date':'Ngày dữ liệu','name':'Doanh nghiệp','close':'Giá đóng cửa','volume':'Khối lượng','probability_up':'Xác suất tăng','direction':'Xu hướng','exchange':'Sàn'}),hide_index=True,use_container_width=True)
 st.download_button('Tải bảng dự báo CSV',view.to_csv(index=False).encode('utf-8-sig'),'du_bao_lich_su.csv','text/csv')
 st.caption('Dự báo cho phiên quan sát tiếp theo sau ngày dữ liệu của từng mã. Mã có dữ liệu cũ cần được kiểm tra trước khi sử dụng.')
with tab2:
 symbol=st.selectbox('Chọn cổ phiếu',sorted(prices.symbol.unique()),index=list(sorted(prices.symbol.unique())).index('FPT') if 'FPT' in prices.symbol.values else 0)
 g=prices[prices.symbol==symbol].sort_values('date').tail(180).copy();g['MA20']=g.close.rolling(20).mean()
 fig=go.Figure(go.Candlestick(x=g.date,open=g.open,high=g.high,low=g.low,close=g.close,name=symbol));fig.add_scatter(x=g.date,y=g.MA20,name='MA20');fig.update_layout(height=480,xaxis_rangeslider_visible=False)
 st.plotly_chart(fig,width='stretch');st.bar_chart(g.set_index('date').volume)
 p=pred[pred.symbol==symbol]
 if len(p):st.write('Xác suất tăng:',f'{p.iloc[0].probability_up:.1%}','• Ngày dữ liệu:',p.iloc[0].date)
 else:st.info('Mã chưa đạt điều kiện lịch sử hoặc chất lượng để phát hành dự báo.')
with tab3:
 st.dataframe(load(out/'metrics.csv'),hide_index=True,width='stretch')
 summary=json.loads((out/'training_summary.json').read_text(encoding='utf-8'));st.json(summary)
 st.caption('Huấn luyện: trước 2024. Kiểm định: 2024. Kiểm tra: 2025–30/06/2026. Phiên giá không đổi không nằm trong bài toán phân loại hai lớp.')
