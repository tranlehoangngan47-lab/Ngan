"""Keyed chart components that update the same Plotly DOM node in place."""
from functools import lru_cache
import hashlib
from pathlib import Path
from plotly.offline import get_plotlyjs
import plotly.io as pio
import streamlit as st
from streamlit.components.v2.get_bidi_component_manager import get_bidi_component_manager
from streamlit.components.v2.manifest_scanner import ComponentManifest,ComponentConfig


@lru_cache(maxsize=1)
def renderer_assets():
    assets=Path(__file__).resolve().parent/'outputs/runtime/chart_assets'
    assets.mkdir(parents=True,exist_ok=True)
    bundle=assets/'plotly_bundle.js'
    if not bundle.exists():bundle.write_text(get_plotlyjs(),encoding='utf-8')
    entry=assets/'renderer.js'
    source="import './plotly_bundle.js';\n"+Path(__file__).with_suffix('.js').read_text(encoding='utf-8')
    if not entry.exists() or entry.read_text(encoding='utf-8')!=source:
        entry.write_text(source,encoding='utf-8')
    return assets


@lru_cache(maxsize=8)
def renderer_for_manager(manager):
    renderer_assets()
    # Serve JS once as a local component asset, instead of sending its 5 MB
    # inline bundle on every chart's realtime delta.
    manager.register_from_manifest(ComponentManifest(name='dsc_charts',version='1.0',
        components=[ComponentConfig(name='plotly',asset_dir='outputs/runtime/chart_assets')]),Path(__file__).resolve().parent)
    return st.components.v2.component(
        name='dsc_charts.plotly',html='<div class="dsc-smooth-plot" aria-label="Biểu đồ thị trường"></div>',
        css='.dsc-smooth-plot{width:100%;height:100%;min-height:1px}',
        js='renderer.js',isolate_styles=False)


def renderer():
    # Register the large local JS bundle once per runtime, not every 3 seconds.
    # AppTest uses a fresh manager per run, hence the explicit cache key.
    return renderer_for_manager(get_bidi_component_manager())


def smooth_chart(fig, key, config=None, point_details=False):
    fig.update_layout(transition=dict(duration=0))
    if fig.layout.uirevision is None:
        fig.update_layout(uirevision=key)
    spec=pio.to_json(fig,validate=False)
    height=int(fig.layout.height or 450)
    # Width is handled by our observer; Plotly's global resize handler can
    # measure an off-screen Streamlit component as zero and collapse it.
    config={'displaylogo':False,**(config or {}),'responsive':False}
    return renderer()(key=key,data={'spec':spec,'digest':hashlib.sha256(spec.encode()).hexdigest(),
                                    'config':config,'height':height,'point_details':point_details},height=height,width='stretch')
