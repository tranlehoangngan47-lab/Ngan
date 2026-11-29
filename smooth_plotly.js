export default function ({parentElement, data}) {
  const graph = parentElement.querySelector('.dsc-smooth-plot');
  if (!graph || !data) return;
  const state = graph.__dscChart || (graph.__dscChart = {
    queue: Promise.resolve(), digest: null, renders: 0, width: null
  });
  const fixedHeight = Math.max(120, Number(data.height) || 450);
  const chartHeight = fixedHeight - (data.point_details ? 48 : 0);
  graph.style.height = `${chartHeight}px`;
  graph.style.minHeight = `${chartHeight}px`;
  parentElement.style.height = `${fixedHeight}px`;
  parentElement.style.minHeight = `${fixedHeight}px`;
  if (data.point_details && !state.details) {
    const details = document.createElement('div');
    details.setAttribute('role', 'status');
    details.setAttribute('aria-live', 'polite');
    details.style.cssText = 'color:#d7e2f3;font:11px/15px sans-serif;min-height:46px;padding:0 6px;white-space:pre-line;overflow-wrap:anywhere';
    details.textContent = 'Nhấn điểm trên đường để xem số liệu';
    parentElement.appendChild(details);
    state.details = details;
  }
  const signature = data.digest + JSON.stringify(data.config);
  // A quiet market does not require any redraw at all.
  if (signature !== state.digest) {
    state.digest = signature;
    const figure = JSON.parse(data.spec);
    state.queue = state.queue.catch(() => {}).then(async () => {
      if (!graph.isConnected) return;
      const width = Math.round(parentElement.getBoundingClientRect().width);
      if (width < 50) {
        state.digest = null;
        return;
      }
      // react reuses the existing SVG/canvas, including the user's zoom/pan.
      await window.Plotly.react(graph, figure.data,
        {...figure.layout, autosize:false, width, height:chartHeight}, data.config);
      if (data.point_details && !state.clickBound) {
        graph.on('plotly_click', event => {
          const point = event.points?.[0];
          if (point && state.details) state.details.textContent = String(point.customdata);
        });
        state.clickBound = true;
      }
      state.width = width;
      graph.dataset.updates = String(++state.renders);
    }).catch(error => {
      state.digest = null;
      console.error('DSC chart update failed', error);
    });
  }
  let resizeFrame;
  const observer = new ResizeObserver(() => {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(() => {
      if (!graph.isConnected || !graph._fullLayout) return;
      const width = Math.round(parentElement.getBoundingClientRect().width);
      // Ignore scroll/intersection/temporary zero-size measurements. React
      // keeps the fixed height; only a genuine width change needs relayout.
      if (width < 50 || width === state.width) return;
      state.width = width;
      state.queue = state.queue.catch(() => {}).then(() => {
        if (graph.isConnected) return window.Plotly.relayout(graph, {
          width, height:chartHeight, autosize:false
        });
      });
    });
  });
  observer.observe(parentElement);
  return () => {
    observer.disconnect();
    cancelAnimationFrame(resizeFrame);
    // Keep the chart for the next data update: no purge/newPlot/DOM replacement.
  };
}
