"""Market breadth charts from completed daily candles and local sector mapping."""
from pathlib import Path
from html import escape
import textwrap

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from realtime_market import local_time
from smooth_plotly import smooth_chart

UNKNOWN = 'Chưa phân ngành'
GREEN, RED, GOLD = '#16b878', '#f04464', '#d6ac32'
SECTORS = Path(__file__).resolve().parent / 'data/dnse_inventory/stock_sectors.csv'
QUOTES = Path(__file__).resolve().parent / 'data/dnse_live/market_snapshot/quotes.csv'


def enrich_market_quotes(frame, quotes):
    """Attach G1 totals only to the same dated, matching final candle."""
    frame = frame.copy()
    fields = ['gross_trade_amount_raw', 'basic_price', 'ceiling_price', 'floor_price']
    for field in fields:
        frame[field] = np.nan
    frame['api_trade_matched'] = False
    frame['api_reference_used'] = False
    if quotes.empty:
        return frame
    quotes = quotes[quotes.board_id.eq('G1')].drop_duplicates('symbol', keep='last').set_index('symbol')
    aligned = quotes.reindex(frame.symbol).reset_index(drop=True)
    aligned.index = frame.index
    same_trade = (aligned.trade_date.eq(frame.date)
                  & np.isclose(pd.to_numeric(aligned.match_price, errors='coerce'), frame.close, rtol=0, atol=1e-6))
    if 'is_realtime' in frame:
        tick_time = pd.to_datetime(aligned.trade_time.map(local_time),utc=True,errors='coerce')
        bar_time = pd.to_datetime(frame.quote_time,utc=True,errors='coerce',format='mixed')
        same_trade &= ~frame.is_realtime | tick_time.ge(bar_time-pd.Timedelta(seconds=15))
    frame['api_trade_matched'] = same_trade
    amount = pd.to_numeric(aligned.gross_trade_amount_raw, errors='coerce')
    frame.loc[same_trade & amount.ge(0) & np.isfinite(amount), 'gross_trade_amount_raw'] = amount
    definition_time = pd.to_datetime(aligned.definition_time.map(local_time),utc=True,errors='coerce')
    trade_time = pd.to_datetime(aligned.trade_time.map(local_time),utc=True,errors='coerce')
    basic, ceiling, floor = [pd.to_numeric(aligned[c], errors='coerce') for c in fields[1:]]
    reference_safe = (same_trade & definition_time.le(trade_time)
                      & definition_time.dt.tz_convert('Asia/Ho_Chi_Minh').dt.date.eq(trade_time.dt.tz_convert('Asia/Ho_Chi_Minh').dt.date)
                      & basic.gt(0) & floor.gt(0) & ceiling.gt(0)
                      & floor.le(basic) & basic.le(ceiling) & floor.le(frame.close) & frame.close.le(ceiling))
    for field in fields[1:]:
        frame.loc[reference_safe, field] = pd.to_numeric(aligned[field], errors='coerce')
    frame.loc[reference_safe, 'change_pct'] = (frame.close / basic - 1) * 100
    frame['api_reference_used'] = reference_safe
    return frame


def prepare_market(snapshot, meta, latest, previous_date, sectors):
    """Only compare quotes on adjacent market sessions; never bridge a stale quote."""
    frame = snapshot.loc[
        snapshot.date.eq(latest) & snapshot.previous_date.eq(previous_date)
        & snapshot.previous_close.gt(0) & snapshot.close.gt(0)
        & np.isfinite(snapshot.change_pct)
    ].copy()
    frame = frame.merge(meta[['symbol', 'name', 'exchange']].drop_duplicates('symbol'),
                        on='symbol', how='left', validate='one_to_one')
    mapping = sectors[['symbol', 'sector']].drop_duplicates('symbol').copy()
    mapping['sector'] = mapping.sector.replace(r'^\s*$', np.nan, regex=True)
    frame = frame.merge(mapping, on='symbol', how='left', validate='one_to_one')
    frame['sector'] = frame.sector.fillna(UNKNOWN)
    frame['volume'] = pd.to_numeric(frame.volume, errors='coerce').fillna(0).clip(lower=0)
    frame['turnover_proxy'] = frame.close * frame.volume
    return frame


def sector_summary(frame):
    known = frame[frame.sector.ne(UNKNOWN)]
    return known.groupby('sector', as_index=False).agg(
        change_pct=('change_pct', 'mean'), count=('symbol', 'size'),
        up=('change_pct', lambda s: int(s.gt(0).sum())),
        flat=('change_pct', lambda s: int(s.eq(0).sum())),
        down=('change_pct', lambda s: int(s.lt(0).sum())),
    ).sort_values('change_pct')


def price_color(value, price=None, ceiling=None, floor=None):
    """Keep reference prices yellow without tinting small price moves yellow."""
    if price is not None and ceiling is not None and pd.notna(ceiling) and np.isclose(price, ceiling, rtol=0, atol=1e-6):
        return '#c95bff'
    if price is not None and floor is not None and pd.notna(floor) and np.isclose(price, floor, rtol=0, atol=1e-6):
        return '#27c8e8'
    if value == 0:
        return '#d9ac27'
    if value > 0:
        return '#107747' if value < 1 else '#139654' if value < 3 else '#13b960'
    return '#a3273c' if value > -1 else '#c53247' if value > -3 else '#e43c50'


def readable_text_color(background):
    def luminance(color):
        rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
        linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
        return sum(a*b for a,b in zip(linear,[.2126,.7152,.0722]))
    bg=luminance(background)
    dark=luminance('#000000')
    dark_contrast=(max(bg,dark)+.05)/(min(bg,dark)+.05)
    return '#000000' if dark_contrast>1.05/(bg+.05) else '#ffffff'


def heatmap(frame, size, sector_view=False, grouped=True):
    """A common hierarchy for price and industry views; click a sector to drill in."""
    frame = frame.copy()
    frame['area'] = (frame.gross_trade_amount_raw if size == 'GTGD DNSE (G1)' else frame.volume
                     if size == 'Khối lượng giao dịch' else frame.turnover_proxy if size.startswith('GTGD ước') else 1)
    frame = frame[frame.area.gt(0)]
    ids, labels, parents = ['market'], ['Danh mục hiển thị'], ['']
    values, colors = [float(frame.area.sum())], ['#202733']
    details = [['Danh mục hiển thị', f'{len(frame)} mã', frame.change_pct.mean(), frame.volume.sum(), '', float(frame.area.sum()), frame.gross_trade_amount_raw.sum()]]
    for i, (sector, group) in enumerate(frame.groupby('sector', sort=True)):
        parent = f'sector-{i}'
        if grouped:
            ids.append(parent); labels.append(sector); parents.append('market')
            values.append(float(group.area.sum())); colors.append(price_color(group.change_pct.mean()))
            breadth = f'{len(group)} mã · Tăng {group.change_pct.gt(0).sum()} · Đứng {group.change_pct.eq(0).sum()} · Giảm {group.change_pct.lt(0).sum()}'
            details.append([sector, breadth, group.change_pct.mean(), group.volume.sum(), 'Trung bình cộng các mã · ', float(group.area.sum()), group.gross_trade_amount_raw.sum()])
        for row in group.itertuples():
            ids.append('stock-' + row.symbol); labels.append(row.symbol); parents.append(parent if grouped else 'market')
            values.append(float(row.area)); colors.append(price_color(row.change_pct, row.close, getattr(row, 'ceiling_price', None), getattr(row, 'floor_price', None)))
            details.append([row.symbol, str(row.name), row.change_pct, row.volume, '', float(row.area), row.gross_trade_amount_raw])
    # Mixed text/numeric customdata can become strings in Plotly serialization,
    # bypassing numeric template formatting. Format visible text before sending it.
    display_text = [f'{float(row[2]):+.1f}%' for row in details]
    hover_text = [
        f'<b>{escape(str(row[0]))}</b><br>{escape(str(row[1]))}<br>'
        f'{row[4]}Biến động: {float(row[2]):+.1f}%<br>'
        f'KL nến ngày: {float(row[3]):,.0f} CP<br>'
        f'GTGD G1: {float(row[6]):,.1f} (đơn vị DNSE)'
        for row in details
    ]
    fig = go.Figure(go.Treemap(
        ids=ids, labels=labels, parents=parents, values=values, branchvalues='total',
        maxdepth=2 if sector_view else 3,
        customdata=details, text=display_text, texttemplate='%{label}<br>%{text}',
        hovertext=hover_text, hovertemplate='%{hovertext}<extra></extra>',
        marker=dict(colors=colors, line=dict(color='#131924', width=1)),
        textfont=dict(color=[readable_text_color(color) for color in colors],family='Arial',size=18),
        pathbar=dict(visible=True, textfont=dict(color='#dbe5f4', size=13)),
        tiling=dict(pad=1, packing='squarify'), sort=True, root=dict(color='#202733'),
    ))
    fig.update_layout(height=660, margin=dict(l=4, r=4, t=4, b=4),
                      paper_bgcolor='#131924', font=dict(family='Arial', size=15, color='white'),
                      hoverlabel=dict(bgcolor='#ffffff',font=dict(color='#18345d',size=13)),
                      uirevision=f'{sector_view}:{grouped}:{size}:'+ '|'.join(sorted(frame.sector.unique())),
                      uniformtext=dict(minsize=11, mode='hide'))
    return fig


def industry_chart(summary):
    lower = min(0.,float(summary.change_pct.min()))
    upper = max(0.,float(summary.change_pct.max()))
    # Reserve space inside the plot for end labels on both sides of zero.
    # Without this, negative labels extend into the industry-name axis.
    padding = max(upper-lower,.2)*.5
    labels = ['<br>'.join(textwrap.wrap(str(name),width=22,break_long_words=False)) for name in summary.sector]
    colors = [GREEN if v > 0 else RED if v < 0 else GOLD for v in summary.change_pct]
    fig = go.Figure(go.Bar(
        x=summary.change_pct, y=summary.sector, orientation='h', marker_color=colors,
        customdata=summary[['count', 'up', 'flat', 'down']].to_numpy(),
        text=[f'{v:+.1f}%' for v in summary.change_pct], textposition='outside', cliponaxis=False,
        textfont=dict(color='#18345d',size=13,family='Arial'),
        hovertemplate='%{y}<br>Trung bình: %{x:+.1f}%<br>%{customdata[0]} mã · tăng %{customdata[1]} · đứng %{customdata[2]} · giảm %{customdata[3]}<extra></extra>',
    ))
    row_height = max(42, max((label.count('<br>')+1)*17+12 for label in labels))
    fig.update_layout(height=max(380, len(summary)*row_height+65), template='plotly_white',
                      margin=dict(l=8, r=10, t=15, b=50), paper_bgcolor='rgba(0,0,0,0)',
                      plot_bgcolor='rgba(0,0,0,0)', font=dict(color='#18345d', size=13,family='Arial'),
                      hoverlabel=dict(bgcolor='#ffffff',font=dict(color='#18345d',size=13)),
                      xaxis=dict(title=dict(text='Biến động (%)',font=dict(color='#18345d',size=13)),
                                 tickfont=dict(color='#18345d',size=12), tickformat='.1f',
                                 range=[lower-padding,upper+padding],nticks=5,
                                 automargin=True,zeroline=True, zerolinecolor='#b9cbe1',gridcolor='#d8e4f2'),
                      yaxis=dict(title=None,tickfont=dict(color='#18345d',size=12),automargin=True,
                                 tickmode='array',tickvals=summary.sector,ticktext=labels), showlegend=False)
    fig.update_layout(template='plotly_dark',paper_bgcolor='#22262f',plot_bgcolor='#22262f',
                      font=dict(color='#c5cfdf'),hoverlabel=dict(bgcolor='#292e39',font=dict(color='#ffffff')))
    fig.update_xaxes(tickfont=dict(color='#c5cfdf'),title_font=dict(color='#c5cfdf'),gridcolor='#363e4e')
    fig.update_yaxes(tickfont=dict(color='#c5cfdf'))
    fig.update_traces(textfont=dict(color='#e1e4eb'))
    return fig


def render_overview(snapshot, meta, latest, previous_date, view='Bản đồ nhiệt giá',quotes_override=None):
    sectors = pd.read_csv(SECTORS) if SECTORS.exists() else pd.DataFrame(columns=['symbol', 'sector'])
    classification_note = 'Danh mục tham khảo cục bộ cho 30 mã ban đầu, chưa đối soát phân ngành SSI.'
    if {'source','classification_system','classification_level'}.issubset(sectors.columns) and not sectors.empty:
        sources = ', '.join(sorted(sectors.source.dropna().unique()))
        classification_note = f'Phân ngành ICB cấp 2 · Nguồn: {sources}.'
    market = prepare_market(snapshot, meta, latest, previous_date, sectors)
    quotes = quotes_override if quotes_override is not None else pd.read_csv(QUOTES) if QUOTES.exists() else pd.DataFrame()
    market = enrich_market_quotes(market, quotes)
    filters = st.columns([1, 1.6, 1.8, 1.2])
    exchange = filters[0].selectbox('Sàn giao dịch', ['Tất cả', 'HOSE', 'HNX', 'UPCoM'], key='overview_exchange')
    if exchange != 'Tất cả':
        market = market[market.exchange.eq(exchange)]
    industry = filters[1].selectbox('Ngành', ['Tất cả ngành'] + sorted(market.sector.unique()), key='overview_sector')
    if industry != 'Tất cả ngành':
        market = market[market.sector.eq(industry)]
    sizes = ['Khối lượng giao dịch', 'GTGD ước tính (giá đóng × KL)', 'Đều nhau']
    if market.gross_trade_amount_raw.gt(0).any():
        sizes.append('GTGD DNSE (G1)')
    size = filters[2].selectbox('Diện tích ô', sizes, key='overview_size')
    if size == 'GTGD DNSE (G1)':
        available = market.gross_trade_amount_raw.gt(0)
        st.caption(f'GTGD từ API DNSE G1 đã đối soát ngày và giá: {available.sum()}/{len(market)} mã trong bộ lọc. '
                   'Chế độ này chỉ hiển thị các mã có GTGD dương đã đối soát; không trộn số liệu ước tính.')
        market = market[available].copy()
    grouped = filters[3].selectbox('Phân nhóm', ['Theo ngành', 'Không nhóm ngành'], disabled=view=='Biểu đồ ngành', key='overview_group') == 'Theo ngành'
    basis = 'Giá trong phiên, tự cập nhật 3 giây' if 'is_realtime' in market and market.is_realtime.any() else 'Dữ liệu nến đã lưu, đang chờ giá mới'
    st.caption(f'Ngày giá {latest} · So với phiên {previous_date} · {len(market):,} mã có giá so sánh hợp lệ. '
               f'{basis}. Nhấp ngành để mở các mã; nhấp thanh đường dẫn để quay lại.')
    if market.empty:
        st.info('Không có cổ phiếu phù hợp với bộ lọc.'); return
    summary = sector_summary(market)
    up, flat, down = (int(market.change_pct.gt(0).sum()), int(market.change_pct.eq(0).sum()), int(market.change_pct.lt(0).sum()))
    st.markdown(f'<div style="display:flex;gap:20px;align-items:center;flex-wrap:wrap;margin:8px 0 14px;font-size:14px"><span style="color:#28d17c">▲ Tăng {up}</span><span style="color:#e5c66b">● Đứng {flat}</span><span style="color:#ff5367">▼ Giảm {down}</span><span style="color:#ce8aff">■ Trần</span><span style="color:#43d5ed">■ Sàn</span></div>', unsafe_allow_html=True)
    main, side = st.columns([2.4, 1.2], gap='large')
    with main:
        if size != 'Đều nhau' and not market.volume.gt(0).any():
            st.info('Không có khối lượng giao dịch dương. Chọn diện tích “Đều nhau” để xem các mã.')
        else:
            smooth_chart(heatmap(market, size, sector_view=view=='Biểu đồ ngành', grouped=grouped or view=='Biểu đồ ngành'),key='market_heatmap')
    with side:
        st.markdown('#### Hiệu suất ngành')
        if summary.empty:
            st.info('Chưa có ngành trong bộ lọc.')
        else:
            smooth_chart(industry_chart(summary),key='industry_performance',config={'displayModeBar':False})
        known = market.sector.ne(UNKNOWN).sum()
        st.caption(f'Đã phân ngành {known}/{len(market)} mã trong bộ lọc. '
                   f'{classification_note} '
                   'Hiệu suất là trung bình cộng % biến động các mã có dữ liệu, không phải chỉ số ngành theo vốn hóa.')

