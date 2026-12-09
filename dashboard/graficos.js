// ── Cargadores: cada dataset toma su tabla del archivo JSON exportado por src/10_exportar_dashboard.py ──
dash.loader('linea_tiempo', {
  description: 'Toma la tabla "linea_tiempo" de procedimiento.json',
  fn: ({answer}) => {
    const filas = answer.tablas['linea_tiempo'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('embudo', {
  description: 'Toma la tabla "embudo" de procedimiento.json',
  fn: ({answer}) => {
    const filas = answer.tablas['embudo'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('limpieza', {
  description: 'Toma la tabla "limpieza" de procedimiento.json',
  fn: ({answer}) => {
    const filas = answer.tablas['limpieza'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('decisiones', {
  description: 'Toma la tabla "decisiones" de procedimiento.json',
  fn: ({answer}) => {
    const filas = answer.tablas['decisiones'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('credito_anio', {
  description: 'Toma la tabla "credito_anio" de datos.json',
  fn: ({answer}) => {
    const filas = answer.tablas['credito_anio'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('credito_grupo', {
  description: 'Toma la tabla "credito_grupo" de datos.json',
  fn: ({answer}) => {
    const filas = answer.tablas['credito_grupo'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('credito_depto', {
  description: 'Toma la tabla "credito_depto" de datos.json',
  fn: ({answer}) => {
    const filas = answer.tablas['credito_depto'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('metricas', {
  description: 'Toma la tabla "metricas" de modelo.json',
  fn: ({answer}) => {
    const filas = answer.tablas['metricas'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('modelo_info', {
  description: 'Toma la tabla "modelo_info" de modelo.json',
  fn: ({answer}) => {
    const filas = answer.tablas['modelo_info'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('curva_roc', {
  description: 'Toma la tabla "curva_roc" de modelo.json',
  fn: ({answer}) => {
    const filas = answer.tablas['curva_roc'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('curva_pr', {
  description: 'Toma la tabla "curva_pr" de modelo.json',
  fn: ({answer}) => {
    const filas = answer.tablas['curva_pr'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('calibracion', {
  description: 'Toma la tabla "calibracion" de modelo.json',
  fn: ({answer}) => {
    const filas = answer.tablas['calibracion'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('confusion', {
  description: 'Toma la tabla "confusion" de modelo.json',
  fn: ({answer}) => {
    const filas = answer.tablas['confusion'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('metricas_grupo', {
  description: 'Toma la tabla "metricas_grupo" de modelo.json',
  fn: ({answer}) => {
    const filas = answer.tablas['metricas_grupo'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('seleccion_curva', {
  description: 'Toma la tabla "seleccion_curva" de modelo.json',
  fn: ({answer}) => {
    const filas = answer.tablas['seleccion_curva'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('variables', {
  description: 'Toma la tabla "variables" de modelo.json',
  fn: ({answer}) => {
    const filas = answer.tablas['variables'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('shap_importancia', {
  description: 'Toma la tabla "shap_importancia" de shap.json',
  fn: ({answer}) => {
    const filas = answer.tablas['shap_importancia'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('shap_efectos', {
  description: 'Toma la tabla "shap_efectos" de shap.json',
  fn: ({answer}) => {
    const filas = answer.tablas['shap_efectos'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('shap_depto', {
  description: 'Toma la tabla "shap_depto" de shap.json',
  fn: ({answer}) => {
    const filas = answer.tablas['shap_depto'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('shap_region', {
  description: 'Toma la tabla "shap_region" de shap.json',
  fn: ({answer}) => {
    const filas = answer.tablas['shap_region'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});
dash.loader('shap_dependencia', {
  description: 'Toma la tabla "shap_dependencia" de shap.json',
  fn: ({answer}) => {
    const filas = answer.tablas['shap_dependencia'];
    return {data: filas, columns: Object.keys(filas[0] || {}), meta: answer.meta};
  },
});

// ── Cálculo: total de registros originales (ENA 2014–2024 + ENA 2025) ──
dash.calc('registros_total', {
  inputs: ['embudo'],
  title: 'Registros originales procesados',
  description: 'Suma de las filas originales de la ENA 2014–2024 (SPSS) y de las 30 tablas de la ENA 2025.',
  fn: (embudo) => embudo.filter((r) => r.clave === 'hist' || r.clave === 'ena2025').reduce((s, r) => s + Number(r.registros), 0),
});

// ── Pestañas ──
(function () {
  const tabs = Array.from(document.querySelectorAll('.ena-tab'));
  const abrir = (id, enlazar) => {
    if (!document.getElementById(id)) return;
    tabs.forEach((t) => {
      const activo = t.dataset.tab === id;
      t.setAttribute('aria-selected', activo ? 'true' : 'false');
      const sec = document.getElementById(t.dataset.tab);
      if (sec) sec.hidden = !activo;
    });
    if (enlazar) dash.setLink(id);
  };
  tabs.forEach((t) => t.addEventListener('click', () => abrir(t.dataset.tab, true)));
  const h = (location.hash || '').slice(1);
  if (h && tabs.some((t) => t.dataset.tab === h)) abrir(h, false);
})();

// ── Utilidades de dibujo ──
window.ENA = (function () {
  const f = {
    int: d3.format(','),
    d1: d3.format('.1f'),
    d2: d3.format('.2f'),
    d3: d3.format('.3f'),
    pct: (v) => d3.format('.1f')(v) + ' %',
    pp: (v) => (v > 0 ? '+' : '') + d3.format('.1f')(v) + ' pp',
  };

  // Devuelve las filas de cada id, o null si algo no está listo (y deja el estado visible).
  function datos(el, ...ids) {
    const r = ids.map((id) => dash.data(id));
    if (r.some((d) => d.status === 'loading')) {
      el.classList.add('dash-skeleton');
      return null;
    }
    el.classList.remove('dash-skeleton');
    if (r.some((d) => d.status !== 'ok')) {
      if (r.some((d) => d.status === 'error' || d.status === 'missing' || d.status === 'declined')) {
        const p = document.createElement('p');
        p.className = 'ena-fallo';
        p.textContent = 'No se pudo cargar';
        el.replaceChildren(p);
      } else {
        el.replaceChildren();
      }
      return null;
    }
    return r.map((d) => d.data);
  }

  function texto(el, valor) {
    if (valor === null || valor === undefined) {
      el.textContent = '—';
      return;
    }
    el.textContent = valor;
  }

  function tooltip(el) {
    el.style.position = 'relative';
    const tt = document.createElement('div');
    tt.className = 'ena-tt';
    tt.hidden = true;
    el.appendChild(tt);
    return {
      show(event, lineas) {
        tt.replaceChildren(...lineas.map((l, i) => {
          const s = document.createElement('span');
          s.className = i === 0 ? 't1' : 't2';
          s.textContent = l;
          return s;
        }));
        tt.hidden = false;
        const [x, y] = d3.pointer(event, el);
        const w = el.clientWidth;
        const tw = tt.offsetWidth;
        tt.style.left = Math.max(0, Math.min(w - tw, x + 12)) + 'px';
        tt.style.top = Math.max(0, y - tt.offsetHeight - 10) + 'px';
      },
      hide() { tt.hidden = true; },
    };
  }

  function svg(el, w, h, etiqueta) {
    return d3.select(el).append('svg')
      .attr('viewBox', `0 0 ${w} ${h}`).attr('width', '100%').attr('height', h)
      .attr('role', 'img').attr('aria-label', etiqueta);
  }

  function anchoTexto(s, textos, clase) {
    const g = s.append('g').attr('class', clase || '');
    let m = 0;
    textos.forEach((t) => { m = Math.max(m, g.append('text').text(t).node().getComputedTextLength()); });
    g.remove();
    return m;
  }

  function recortar(nodo, max) {
    let t = nodo.textContent;
    if (nodo.getComputedTextLength() <= max) return;
    while (t.length > 3 && nodo.getComputedTextLength() > max) {
      t = t.slice(0, -1);
      nodo.textContent = t + '…';
    }
  }

  // Barras horizontales. o: {label, value, fmt, color, tip, aria, log, ref, refLabel, rowH}
  function barras(el, filas, o) {
    el.replaceChildren();
    const tip = tooltip(el);
    const w = Math.max(280, el.clientWidth);
    const rowH = o.rowH || 24;
    const h = filas.length * rowH + 34;
    const s = svg(el, w, h, o.aria);
    el.insertBefore(s.node(), el.firstChild);
    const vals = filas.map(o.value);
    const etiquetas = filas.map(o.label);
    const lw = Math.min(anchoTexto(s, etiquetas, 'ena-lbl'), w * (w < 560 ? 0.56 : 0.42));
    const vw = anchoTexto(s, vals.map(o.fmt)) + 10;
    const neg = d3.min(vals) < 0;
    const m = {l: lw + 10, r: vw + 4, t: 4, b: 26};
    let x;
    if (o.log) {
      x = d3.scaleLog().domain([o.logMin, d3.max(vals) * 1.05]).range([m.l, w - m.r]);
    } else {
      const dom = [Math.min(0, d3.min(vals)), Math.max(0, d3.max(vals), o.ref || 0)];
      x = d3.scaleLinear().domain(dom).nice().range([m.l + (neg ? vw : 0), w - m.r]);
    }
    const base = o.log ? x.range()[0] : x(0);
    const y = d3.scaleBand().domain(d3.range(filas.length)).range([m.t, h - m.b]).padding(0.3);
    const nt = Math.max(2, Math.floor((w - m.l - m.r) / 90));
    s.append('g').attr('class', 'ena-grid').attr('transform', `translate(0,${h - m.b})`)
      .call(o.log ? d3.axisBottom(x).ticks(nt, '~s').tickSize(-(h - m.b - m.t)) : d3.axisBottom(x).ticks(nt).tickSize(-(h - m.b - m.t)))
      .call((g) => g.selectAll('text').remove());
    s.append('g').attr('class', 'ena-axis').attr('transform', `translate(0,${h - m.b})`)
      .call(o.log ? d3.axisBottom(x).ticks(nt, '~s').tickSizeOuter(0) : d3.axisBottom(x).ticks(nt, o.tickFmt).tickSizeOuter(0));
    if (!o.log && neg) s.append('line').attr('class', 'ena-ref').attr('x1', x(0)).attr('x2', x(0)).attr('y1', m.t).attr('y2', h - m.b).style('stroke-dasharray', 'none');
    if (o.ref !== undefined) {
      s.append('line').attr('class', 'ena-ref').attr('x1', x(o.ref)).attr('x2', x(o.ref)).attr('y1', m.t).attr('y2', h - m.b);
    }
    s.append('g').selectAll('text').data(filas).join('text')
      .attr('class', 'ena-lbl').attr('x', m.l - 8).attr('y', (d, i) => y(i) + y.bandwidth() / 2)
      .attr('dy', '0.35em').attr('text-anchor', 'end').text(o.label)
      .each(function () { recortar(this, lw); });
    s.append('g').selectAll('rect').data(filas).join('rect')
      .attr('x', (d) => Math.min(base, x(o.value(d)))).attr('y', (d, i) => y(i))
      .attr('width', (d) => Math.max(1, Math.abs(x(o.value(d)) - base))).attr('height', y.bandwidth())
      .attr('rx', 3).style('fill', (d) => o.color(d));
    s.append('g').selectAll('text').data(filas).join('text')
      .attr('class', 'ena-val')
      .attr('x', (d) => (o.value(d) < 0 ? x(o.value(d)) - 5 : x(o.value(d)) + 5))
      .attr('y', (d, i) => y(i) + y.bandwidth() / 2).attr('dy', '0.35em')
      .attr('text-anchor', (d) => (o.value(d) < 0 ? 'end' : 'start')).text((d) => o.fmt(o.value(d)));
    s.append('g').selectAll('rect').data(filas).join('rect')
      .attr('x', 0).attr('width', w).attr('y', (d, i) => y(i) - y.step() * y.paddingInner() / 2).attr('height', y.step())
      .style('fill', 'transparent')
      .on('mousemove', (e, d) => tip.show(e, o.tip(d))).on('mouseleave', tip.hide);
  }

  // Líneas. series: [{nombre, color, puntos:[{x,y,...}], ancho}], o: {x:{dom,tipo,ticks,fmt,label}, y:{dom,fmt,label}, aria, tip, refs, banda, marca, h}
  function lineas(el, series, o) {
    el.replaceChildren();
    const tip = tooltip(el);
    const w = Math.max(260, el.clientWidth);
    const h = o.h || 240;
    const s = svg(el, w, h, o.aria);
    el.insertBefore(s.node(), el.firstChild);
    const yTicks = o.y.ticks || 5;
    const ys = d3.scaleLinear().domain(o.y.dom).nice(yTicks);
    const yw = anchoTexto(s, ys.ticks(yTicks).map(o.y.fmt || String));
    const m = {l: yw + 14 + (o.y.label ? 14 : 0), r: 16, t: 10, b: 30 + (o.x.label ? 14 : 0)};
    let x = o.x.tipo === 'symlog' ? d3.scaleSymlog().constant(o.x.constante || 0.1) : d3.scaleLinear();
    x = x.domain(o.x.dom).range([m.l, w - m.r]);
    const y = ys.range([h - m.b, m.t]);
    const ejeX = d3.axisBottom(x).tickSizeOuter(0);
    if (o.x.valores) ejeX.tickValues(o.x.valores);
    else ejeX.ticks(Math.max(2, Math.floor((w - m.l - m.r) / 70)));
    if (o.x.fmt) ejeX.tickFormat(o.x.fmt);
    s.append('g').attr('class', 'ena-grid').attr('transform', `translate(${m.l},0)`)
      .call(d3.axisLeft(y).ticks(yTicks).tickSize(-(w - m.l - m.r)).tickFormat('')).call((g) => g.select('.domain').remove());
    s.append('g').attr('class', 'ena-axis').attr('transform', `translate(0,${h - m.b})`).call(ejeX);
    s.append('g').attr('class', 'ena-axis').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(yTicks).tickFormat(o.y.fmt || null).tickSizeOuter(0));
    if (o.x.label) s.append('text').attr('x', (m.l + w - m.r) / 2).attr('y', h - 4).attr('text-anchor', 'middle').text(o.x.label);
    if (o.y.label) s.append('text').attr('transform', `translate(10,${(m.t + h - m.b) / 2}) rotate(-90)`).attr('text-anchor', 'middle').text(o.y.label);
    (o.refs || []).forEach((r) => {
      s.append('line').attr('class', 'ena-ref').attr('x1', x(r.x1)).attr('x2', x(r.x2)).attr('y1', y(r.y1)).attr('y2', y(r.y2));
      if (r.texto) s.append('text').attr('x', x(r.tx)).attr('y', y(r.ty) - 5).attr('text-anchor', r.anchor || 'end').text(r.texto);
    });
    if (o.vertical) {
      s.append('line').attr('class', 'ena-ref').attr('x1', x(o.vertical.x)).attr('x2', x(o.vertical.x)).attr('y1', m.t).attr('y2', h - m.b);
      s.append('text').attr('x', x(o.vertical.x) + 4).attr('y', m.t + 10).text(o.vertical.texto);
    }
    if (o.banda) {
      s.append('path').datum(o.banda.puntos).style('fill', o.banda.color).style('opacity', 0.15)
        .attr('d', d3.area().x((d) => x(d.x)).y0((d) => y(d.lo)).y1((d) => y(d.hi)));
    }
    series.forEach((se) => {
      s.append('path').datum(se.puntos).style('fill', 'none').style('stroke', se.color).style('stroke-width', se.ancho || 2)
        .attr('d', d3.line().x((d) => x(d.x)).y((d) => y(d.y)));
      if (se.marcadores) {
        s.append('g').selectAll('circle').data(se.puntos).join('circle')
          .attr('cx', (d) => x(d.x)).attr('cy', (d) => y(d.y)).attr('r', 4).style('fill', se.color)
          .style('stroke', 'var(--color-panel)').style('stroke-width', 2);
      }
      if (se.etiquetas) {
        s.append('g').selectAll('text').data(se.puntos).join('text').attr('class', 'ena-val')
          .attr('x', (d) => x(d.x)).attr('y', (d) => y(d.y) - 9).attr('text-anchor', 'middle').text((d) => se.etiquetas(d));
      }
    });
    if (o.marca) {
      s.append('circle').attr('cx', x(o.marca.x)).attr('cy', y(o.marca.y)).attr('r', 5.5).style('fill', o.marca.color)
        .style('stroke', 'var(--color-panel)').style('stroke-width', 2);
      s.append('text').attr('class', 'ena-val').attr('x', x(o.marca.x) + 9).attr('y', y(o.marca.y) + 14).text(o.marca.texto);
    }
    const todos = series.flatMap((se) => se.puntos.map((p) => ({p, se})));
    const guia = s.append('circle').attr('r', 5).style('fill', 'none').style('stroke', 'var(--color-fg)').style('stroke-width', 1.5).attr('visibility', 'hidden');
    s.append('rect').attr('x', m.l).attr('y', m.t).attr('width', w - m.l - m.r).attr('height', h - m.t - m.b).style('fill', 'transparent')
      .on('mousemove', (e) => {
        const [mx, my] = d3.pointer(e);
        const c = d3.least(todos, (d) => (x(d.p.x) - mx) ** 2 + (y(d.p.y) - my) ** 2);
        if (!c) return;
        guia.attr('cx', x(c.p.x)).attr('cy', y(c.p.y)).attr('visibility', 'visible');
        tip.show(e, o.tip(c.p, c.se));
      })
      .on('mouseleave', () => { guia.attr('visibility', 'hidden'); tip.hide(); });
  }

  function filaTabla(tbody, filas, clave, columnas) {
    tbody.replaceChildren(...filas.map((r) => {
      const tr = document.createElement('tr');
      tr.dataset.key = encodeURIComponent(String(r[clave]));
      columnas.forEach((c) => {
        const td = document.createElement('td');
        if (c.num) td.className = 'num';
        if (c.clase) td.className += ' ' + c.clase(r);
        const v = r[c.campo];
        if (c.nodo) td.appendChild(c.nodo(r));
        else td.textContent = v === null || v === undefined ? '—' : (c.fmt ? c.fmt(v, r) : String(v));
        tr.appendChild(td);
      });
      return tr;
    }));
  }

  return {f, datos, texto, barras, lineas, filaTabla};
})();

// ── Cabecera y KPIs ──
(function () {
  const {f, texto} = window.ENA;
  const fila = (filas, k, v) => filas.find((r) => r[k] === v);
  // Números dentro del texto: esqueleto mientras carga, '—' si falla
  const leer = (el, id) => {
    const r = dash.data(id);
    if (r.status === 'loading') { el.classList.add('dash-skeleton'); return null; }
    el.classList.remove('dash-skeleton');
    if (r.status !== 'ok') { texto(el, null); return null; }
    return r.data;
  };
  const kpi = (nombre, id, clave, campo, fmt) => dash.draw(nombre, (el) => {
    const filas = leer(el, id);
    if (!filas) return;
    const r = fila(filas, 'clave', clave);
    texto(el, r ? fmt(r[campo]) : null);
  });
  kpi('lead-n', 'embudo', 'muestra', 'registros', f.int);
  kpi('kpi-muestra', 'embudo', 'muestra', 'registros', f.int);
  kpi('lead-vars', 'modelo_info', 'n_variables', 'valor', String);
  kpi('lead-auc', 'metricas', 'auc_roc', 'v2', f.d3);
  kpi('kpi-auc', 'metricas', 'auc_roc', 'v2', f.d3);
  kpi('kpi-auc-v1', 'metricas', 'auc_roc', 'v1', f.d3);
  kpi('kpi-aucpr', 'metricas', 'auc_pr', 'v2', f.d3);
  kpi('kpi-aucpr-azar', 'metricas', 'auc_pr', 'trivial_v2', f.d3);
  kpi('umbral', 'modelo_info', 'umbral', 'valor', f.d3);
  dash.draw('lead-factor', (el) => {
    const filas = leer(el, 'shap_importancia');
    if (!filas) return;
    const e = filas[0] && filas[0].etiqueta;
    texto(el, e ? e.charAt(0).toLowerCase() + e.slice(1) : null);
  });
  dash.draw('kpi-registros', (el) => {
    const r = dash.data('registros_total');
    if (r.status === 'loading') { el.classList.add('dash-skeleton'); return; }
    el.classList.remove('dash-skeleton');
    texto(el, r.status === 'ok' && r.data !== null ? f.int(r.data) : null);
  });
})();

// ── Gráficos ──
(function () {
  const {f, datos, barras, lineas, filaTabla} = window.ENA;
  const c0 = () => dash.colors[0];
  const c1 = () => dash.colors[1] || dash.colors[0];

  function efectos(el, filas) {
    barras(el, filas, {
      label: (d) => d.factor, value: (d) => d.efecto_pp, fmt: f.pp,
      color: (d) => (d.efecto_pp >= 0 ? c1() : c0()),
      tip: (d) => [d.factor, f.pp(d.efecto_pp) + ' en la probabilidad de crédito', d.tipo],
      aria: 'Barras horizontales: cambio en la probabilidad de crédito, en puntos porcentuales, por factor',
    });
  }
  dash.draw('efectos-top', (el) => {
    const d = datos(el, 'shap_efectos');
    if (!d) return;
    efectos(el, d[0].slice().sort((a, b) => Math.abs(b.efecto_pp) - Math.abs(a.efecto_pp)).slice(0, 7));
  });
  dash.draw('efectos', (el) => {
    const d = datos(el, 'shap_efectos');
    if (!d) return;
    efectos(el, d[0].slice().sort((a, b) => b.efecto_pp - a.efecto_pp));
  });

  dash.draw('credito-anio', (el) => {
    const d = datos(el, 'credito_anio');
    if (!d) return;
    const filas = d[0].map((r) => ({...r, x: +r.ANIO, y: +r.tasa_credito}));
    lineas(el, [{nombre: 'Acceso a crédito', color: c0(), puntos: filas, marcadores: true, etiquetas: (p) => f.pct(p.y)}], {
      x: {dom: [d3.min(filas, (p) => p.x) - 0.5, d3.max(filas, (p) => p.x) + 0.5], valores: filas.map((p) => p.x), fmt: d3.format('d')},
      y: {dom: [0, d3.max(filas, (p) => p.y) * 1.25], fmt: (v) => v + ' %', ticks: 4},
      vertical: {x: 2022.5, texto: 'nuevo diseño'},
      aria: 'Línea: porcentaje de productores con acceso a crédito por año, de 2016 a 2025',
      tip: (p) => [String(p.ANIO), f.pct(p.tasa_credito) + ' con crédito (ponderado)', f.int(p.n_muestra) + ' productores en la muestra', f.int(p.productores_expandidos) + ' productores representados'],
    });
  });

  dash.draw('timeline', (ol) => {
    const d = datos(ol, 'linea_tiempo');
    if (!d) return;
    ol.replaceChildren(...d[0].map((r) => {
      const li = document.createElement('li');
      li.id = 'paso-' + r.id;
      const cuerpo = document.createElement('div');
      cuerpo.className = 'ena-tl-cuerpo';
      const marca = (tag, campo, clase, txt) => {
        const e = document.createElement(tag);
        if (clase) e.className = clase;
        e.dataset.source = 'linea_tiempo';
        e.dataset.field = campo;
        e.dataset.where = 'id=' + encodeURIComponent(r.id);
        e.textContent = txt !== undefined ? txt : (r[campo] ?? '');
        return e;
      };
      const meta = document.createElement('div');
      meta.className = 'ena-tl-meta';
      meta.append(marca('span', 'fase', ''), marca('span', 'inicio', ''));
      if (r.script && r.script !== '—') meta.append(marca('code', 'script', ''));
      cuerpo.append(meta, marca('h3', 'paso', ''), marca('p', 'proceso', ''));
      const flujo = document.createElement('div');
      flujo.className = 'ena-tl-flujo';
      flujo.append(marca('span', 'entrada', ''), document.createTextNode(' → '), marca('span', 'salida', ''));
      cuerpo.append(flujo);
      if (r.filas_entrada !== null || r.filas_salida !== null) {
        const n = document.createElement('div');
        n.className = 'ena-tl-flujo';
        if (r.filas_entrada !== null) n.append(marca('b', 'filas_entrada', '', f.int(r.filas_entrada)));
        n.append(document.createTextNode(r.filas_entrada !== null && r.filas_salida !== null ? ' → ' : ''));
        if (r.filas_salida !== null) n.append(marca('b', 'filas_salida', '', f.int(r.filas_salida)));
        n.append(document.createTextNode(' registros'));
        cuerpo.append(n);
      }
      if (r.verificacion) cuerpo.append(marca('p', 'verificacion', 'ena-tl-ver', '✓ ' + r.verificacion));
      if (r.hallazgo) cuerpo.append(marca('p', 'hallazgo', 'ena-tl-hal'));
      li.append(cuerpo);
      return li;
    }));
  });

  dash.draw('embudo', (el) => {
    const d = datos(el, 'embudo');
    if (!d) return;
    barras(el, d[0], {
      label: (r) => r.paso, value: (r) => r.registros, fmt: f.int, log: true, logMin: 1000,
      color: (r) => (r.clave === 'muestra' ? c1() : c0()), rowH: 30,
      tip: (r) => [r.paso, f.int(r.registros) + ' registros', r.nota],
      aria: 'Barras en escala logarítmica: registros que quedan en cada paso del procesamiento',
    });
  });

  dash.draw('tabla-limpieza', (tb) => {
    const d = datos(tb, 'limpieza');
    if (!d) return;
    filaTabla(tb, d[0], 'codigo', [
      {campo: 'codigo'}, {campo: 'regla'},
      {campo: 'eliminados', num: true, fmt: f.int}, {campo: 'eliminados_con_credito', num: true, fmt: f.int},
      {campo: 'quedan', num: true, fmt: f.int},
    ]);
  });

  dash.draw('tabla-decisiones', (tb) => {
    const d = datos(tb, 'decisiones');
    if (!d) return;
    filaTabla(tb, d[0], 'codigo', [{campo: 'codigo'}, {campo: 'decision'}, {campo: 'alternativas'}, {campo: 'motivo'}]);
  });

  dash.draw('grupos', (cont) => {
    const d = datos(cont, 'credito_grupo');
    if (!d) return;
    const grupos = d3.groups(d[0], (r) => r.variable);
    cont.replaceChildren(...grupos.map(([variable, filas]) => {
      const div = document.createElement('div');
      const h = document.createElement('h4');
      h.textContent = variable;
      const ch = document.createElement('div');
      ch.className = 'ena-chart';
      ch.style.minHeight = '0';
      ch.dataset.source = 'credito_grupo';
      div.append(h, ch);
      return div;
    }));
    grupos.forEach(([variable, filas], i) => {
      const ch = cont.children[i].lastChild;
      const prom = d3.sum(filas, (r) => r.tasa_credito * r.pct_poblacion) / d3.sum(filas, (r) => r.pct_poblacion);
      barras(ch, filas, {
        label: (r) => r.categoria, value: (r) => r.tasa_credito, fmt: f.pct, color: () => c0(), ref: prom, rowH: 26,
        tip: (r) => [variable + ': ' + r.categoria, f.pct(r.tasa_credito) + ' con crédito', f.pct(r.pct_poblacion) + ' de los productores', f.int(r.n_muestra) + ' en la muestra'],
        aria: 'Barras: porcentaje con crédito según ' + variable,
      });
    });
  });

  dash.draw('depto', (el) => {
    const d = datos(el, 'credito_depto');
    if (!d) return;
    const filas = d[0].slice().sort((a, b) => b.tasa_credito - a.tasa_credito);
    barras(el, filas, {
      label: (r) => r.departamento, value: (r) => r.tasa_credito, fmt: f.pct,
      color: (r) => (r.codigo === '21' ? c1() : c0()), rowH: 20,
      tip: (r) => [r.departamento, f.pct(r.tasa_credito) + ' con crédito (ponderado)', f.int(r.n_muestra) + ' productores en la muestra'],
      aria: 'Barras: porcentaje de productores con crédito por departamento, Puno resaltado',
    });
  });

  dash.draw('tabla-metricas', (tb) => {
    const d = datos(tb, 'metricas');
    if (!d) return;
    filaTabla(tb, d[0], 'clave', [
      {campo: 'metrica'}, {campo: 'v1', num: true, fmt: f.d3},
      {campo: 'v2', num: true, fmt: f.d3, clase: () => 'resalta'}, {campo: 'trivial_v2', num: true, fmt: f.d3},
    ]);
  });

  function curva(el, filas, xk, yk, umbral, o) {
    const pts = filas.map((r) => ({...r, x: +r[xk], y: +r[yk]}));
    const m = d3.least(pts, (p) => Math.abs(p.umbral - umbral));
    lineas(el, [{nombre: o.nombre, color: c0(), puntos: pts}], {
      x: {dom: [0, 1], fmt: d3.format('.1f'), label: o.xl},
      y: {dom: [0, 1], fmt: d3.format('.1f'), label: o.yl, ticks: 5},
      refs: o.refs, aria: o.aria,
      marca: m ? {x: m.x, y: m.y, color: c1(), texto: 'umbral ' + f.d3(umbral)} : null,
      tip: (p) => ['Umbral ' + f.d3(p.umbral), o.xl + ': ' + f.d3(p.x), o.yl + ': ' + f.d3(p.y)],
      h: 260,
    });
  }
  dash.draw('roc', (el) => {
    const d = datos(el, 'curva_roc', 'metricas', 'modelo_info');
    if (!d) return;
    const u = d[2].find((r) => r.clave === 'umbral');
    curva(el, d[0], 'fpr', 'tpr', u ? u.valor : 0.5, {
      nombre: 'ROC', xl: 'Falsos positivos', yl: 'Sensibilidad',
      refs: [{x1: 0, y1: 0, x2: 1, y2: 1, texto: 'azar', tx: 0.95, ty: 0.9}],
      aria: 'Curva ROC del modelo final en el conjunto de prueba',
    });
  });
  dash.draw('pr', (el) => {
    const d = datos(el, 'curva_pr', 'metricas', 'modelo_info');
    if (!d) return;
    const u = d[2].find((r) => r.clave === 'umbral');
    const azar = d[1].find((r) => r.clave === 'auc_pr');
    const a = azar ? azar.trivial_v2 : 0;
    curva(el, d[0], 'recall', 'precision', u ? u.valor : 0.5, {
      nombre: 'Precisión–recall', xl: 'Recall', yl: 'Precisión',
      refs: [{x1: 0, y1: a, x2: 1, y2: a, texto: 'azar ' + f.d3(a), tx: 1, ty: a}],
      aria: 'Curva de precisión y recall del modelo final en el conjunto de prueba',
    });
  });

  dash.draw('calibracion', (el) => {
    const d = datos(el, 'calibracion');
    if (!d) return;
    const pts = d[0].map((r) => ({...r, x: +r.prob_media, y: +r.observado}));
    const top = Math.ceil(d3.max(pts, (p) => Math.max(p.x, p.y)) / 10) * 10;
    lineas(el, [{nombre: 'Modelo', color: c0(), puntos: pts, marcadores: true}], {
      x: {dom: [0, top], fmt: (v) => v + ' %', label: 'Probabilidad predicha'},
      y: {dom: [0, top], fmt: (v) => v + ' %', label: 'Con crédito (real)', ticks: 4},
      refs: [{x1: 0, y1: 0, x2: top, y2: top, texto: 'calibración perfecta', tx: top, ty: top}],
      aria: 'Calibración por deciles: probabilidad predicha frente a la proporción real con crédito',
      tip: (p) => ['Decil ' + p.decil, 'Predicha: ' + f.pct(p.prob_media), 'Real: ' + f.pct(p.observado), f.int(p.n) + ' productores'],
      h: 260,
    });
  });

  dash.draw('confusion', (el) => {
    const d = datos(el, 'confusion');
    if (!d) return;
    const filas = d[0];
    const cab = (t) => { const s = document.createElement('div'); s.className = 'cab'; s.textContent = t; return s; };
    const celda = (r) => {
      const c = document.createElement('div');
      c.className = 'celda' + (r.real === r.prediccion ? ' ok' : '');
      const n = document.createElement('span');
      n.className = 'n';
      n.dataset.source = 'confusion'; n.dataset.field = 'n'; n.dataset.where = 'clave=' + r.clave;
      n.textContent = f.int(r.n);
      const p = document.createElement('span');
      p.className = 'ena-muted';
      p.dataset.source = 'confusion'; p.dataset.field = 'pct_fila'; p.dataset.where = 'clave=' + r.clave;
      p.textContent = f.pct(r.pct_fila);
      c.append(n, p);
      return c;
    };
    const get = (a, b) => filas.find((r) => r.real === a && r.prediccion === b);
    el.replaceChildren(
      cab(''), cab('Predice sin crédito'), cab('Predice con crédito'),
      cab('Real sin crédito'), celda(get(0, 0)), celda(get(0, 1)),
      cab('Real con crédito'), celda(get(1, 0)), celda(get(1, 1)),
    );
  });

  dash.draw('tabla-grupo', (tb) => {
    const d = datos(tb, 'metricas_grupo');
    if (!d) return;
    filaTabla(tb, d[0], 'clave', [
      {campo: 'valor', fmt: (v, r) => (r.grupo === 'REGION' ? v : 'Año ' + v)}, {campo: 'n', num: true, fmt: f.int},
      {campo: 'prevalencia', num: true, fmt: f.pct}, {campo: 'auc_roc', num: true, fmt: f.d3}, {campo: 'auc_pr', num: true, fmt: f.d3},
      {campo: 'bal_acc', num: true, fmt: f.d3}, {campo: 'f1', num: true, fmt: f.d3}, {campo: 'mcc', num: true, fmt: f.d3},
    ]);
  });

  dash.draw('seleccion', (el) => {
    const d = datos(el, 'seleccion_curva');
    if (!d) return;
    const todas = d[0].find((r) => r.k === 35);
    const pts = d[0].filter((r) => r.k !== 35).map((r) => ({...r, x: r.k, y: r.auc_pr_cv}));
    const lo = d3.min(pts, (p) => p.y - p.auc_pr_sd), hi = d3.max(pts, (p) => p.y + p.auc_pr_sd);
    lineas(el, [{nombre: 'AUC-PR', color: c0(), puntos: pts, marcadores: true}], {
      x: {dom: [d3.min(pts, (p) => p.x) - 1, d3.max(pts, (p) => p.x) + 1], valores: pts.map((p) => p.x), fmt: d3.format('d'), label: 'Número de predictores'},
      y: {dom: [lo - 0.005, Math.max(hi, todas ? todas.auc_pr_cv : hi) + 0.005], fmt: d3.format('.2f'), label: 'AUC-PR (CV)', ticks: 4},
      banda: {color: c0(), puntos: pts.map((p) => ({x: p.x, lo: p.y - p.auc_pr_sd, hi: p.y + p.auc_pr_sd}))},
      refs: todas ? [{x1: pts[0].x, y1: todas.auc_pr_cv, x2: pts[pts.length - 1].x, y2: todas.auc_pr_cv, texto: '35 variables: ' + f.d3(todas.auc_pr_cv), tx: pts[pts.length - 1].x, ty: todas.auc_pr_cv}] : [],
      marca: (() => { const s = pts.find((p) => p.k === 18); return s ? {x: s.x, y: s.y, color: c1(), texto: '18 elegidas'} : null; })(),
      aria: 'Línea: AUC-PR en validación cruzada según el número de predictores',
      tip: (p) => [p.k + ' predictores', 'AUC-PR ' + f.d3(p.auc_pr_cv) + ' ± ' + f.d3(p.auc_pr_sd), 'AUC-ROC ' + f.d3(p.auc_roc_cv)],
      h: 250,
    });
  });

  dash.draw('tabla-variables', (tb) => {
    const d = datos(tb, 'variables');
    if (!d) return;
    filaTabla(tb, d[0], 'variable', [
      {campo: 'puesto_shap', num: true}, {campo: 'variable'}, {campo: 'descripcion'},
      {campo: 'shap_medio_abs', num: true, fmt: f.d3},
      {campo: 'seleccionada', nodo: (r) => { const s = document.createElement('span'); s.className = 'ena-pill' + (r.seleccionada ? ' si' : ''); s.textContent = r.seleccionada ? 'Sí' : 'No'; return s; }},
      {campo: 'motivo'},
    ]);
  });

  dash.draw('importancia', (el) => {
    const d = datos(el, 'shap_importancia');
    if (!d) return;
    barras(el, d[0], {
      label: (r) => r.etiqueta, value: (r) => r.shap, fmt: f.d3, color: () => c0(),
      tip: (r) => [r.etiqueta, 'Importancia media |SHAP|: ' + f.d3(r.shap)],
      aria: 'Barras: importancia SHAP media de las 18 variables del modelo final',
    });
  });

  dash.draw('dependencia', (cont) => {
    const d = datos(cont, 'shap_dependencia');
    if (!d) return;
    const grupos = d3.groups(d[0], (r) => r.etiqueta);
    cont.replaceChildren(...grupos.map(([etq]) => {
      const div = document.createElement('div');
      const h = document.createElement('h4');
      h.textContent = etq;
      const ch = document.createElement('div');
      ch.className = 'ena-chart';
      ch.style.minHeight = '0';
      ch.dataset.source = 'shap_dependencia';
      div.append(h, ch);
      return div;
    }));
    const ymin = d3.min(d[0], (r) => r.shap), ymax = d3.max(d[0], (r) => r.shap);
    grupos.forEach(([etq, filas], i) => {
      const ch = cont.children[i].lastChild;
      const pts = filas.map((r) => ({...r, x: r.x, y: r.shap}));
      const esSup = filas[0].variable === 'SUP_COSECHADA_HA';
      const x0 = d3.min(pts, (p) => p.x), x1 = d3.max(pts, (p) => p.x);
      lineas(ch, [{nombre: etq, color: c0(), puntos: pts, marcadores: true}], {
        x: esSup ? {dom: [0, x1], tipo: 'symlog', constante: 0.05, valores: [0, 0.1, 1, 10].filter((v) => v <= x1), fmt: d3.format('~g'), label: 'hectáreas (escala logarítmica)'}
                 : {dom: [x0, x1], fmt: d3.format('~g')},
        y: {dom: [ymin, ymax], fmt: d3.format('.1f'), ticks: 4},
        refs: [{x1: esSup ? 0 : x0, y1: 0, x2: x1, y2: 0}],
        aria: 'Línea: aporte SHAP promedio según ' + etq,
        tip: (p) => [etq + ': ' + d3.format('~g')(p.x), 'Aporte SHAP medio: ' + f.d2(p.shap), f.int(p.n) + ' productores'],
        h: 190,
      });
    });
  });

  dash.draw('shap-depto', (el) => {
    const d = datos(el, 'shap_depto');
    if (!d) return;
    const filas = d[0].slice().sort((a, b) => b.shap - a.shap);
    barras(el, filas, {
      label: (r) => r.departamento, value: (r) => r.shap, fmt: (v) => (v > 0 ? '+' : '') + f.d2(v),
      color: (r) => (r.shap >= 0 ? c1() : c0()), rowH: 20,
      tip: (r) => [r.departamento, 'SHAP medio: ' + (r.shap > 0 ? '+' : '') + f.d2(r.shap), r.shap >= 0 ? 'Favorece el acceso a crédito' : 'Dificulta el acceso a crédito'],
      aria: 'Barras divergentes: efecto SHAP medio de cada departamento',
    });
  });

  dash.draw('tabla-region', (tb) => {
    const d = datos(tb, 'shap_region');
    if (!d) return;
    filaTabla(tb, d[0], 'etiqueta', [
      {campo: 'etiqueta'}, {campo: 'Costa', num: true, fmt: f.d3}, {campo: 'Sierra', num: true, fmt: f.d3}, {campo: 'Selva', num: true, fmt: f.d3},
    ]);
  });
})();
