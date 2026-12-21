// The figures, tables and source notes are in the HTML with JS off.
(() => {
  'use strict';
  function inspect(fig) {
    const plot = fig.querySelector('.ec-trends,.ec-relative');
    if (!plot) return;
    const table = fig.querySelector('.ec-data table');
    const rows = Array.from(table.rows, row => Array.from(row.cells, c => c.dataset.reading || c.textContent));
    const names = rows.shift().slice(1);
    if (plot.classList.contains('ec-relative')) rows.reverse();
    const hair = document.createElement('div'), tip = document.createElement('div');
    hair.className = 'ec-hair';
    tip.className = 'ec-tip';
    const year = document.createElement('strong');
    tip.append(year);
    const labels = names.map((name, i) => {
      const line = document.createElement('div'), val = document.createElement('b');
      line.className = 's' + i;
      line.append(document.createElement('i'), document.createTextNode(name), val);
      tip.append(line);
      return val;
    });
    function clear() { hair.hidden = tip.hidden = true; }
    clear();
    plot.append(hair,tip);
    function show(e) {
      const box = plot.getBoundingClientRect();
      if (e.clientY > box.bottom || e.clientX < box.left || e.clientX > box.right) return clear();
      const i = Math.round((e.clientX-box.left)*(rows.length-1)/box.width);
      const x = i*box.width/(rows.length-1);
      year.textContent = rows[i][0];
      labels.forEach((v,j) => { v.textContent = rows[i][j+1]; });
      hair.style.left = x+'px';
      hair.hidden = tip.hidden = false;
      const width = tip.offsetWidth;
      tip.style.left = Math.max(-30, Math.min(box.width-width+7,x>box.width/2?x-width-12:x+12))+'px';
      tip.style.top = e.clientY-box.top < box.height/2 ? Math.max(0,box.height-tip.offsetHeight)+'px' : '0';
    }
    plot.addEventListener('pointermove', show);
    plot.addEventListener('pointerdown', show);
    plot.addEventListener('pointerleave', e => { if (e.pointerType !== 'touch') clear(); });
    plot.addEventListener('pointercancel', clear);
    const outside = e => { if (!plot.contains(e.target)) clear(); };
    const escape = e => { if (e.key === 'Escape') clear(); };
    document.addEventListener('pointerdown', outside);
    document.addEventListener('keydown', escape);
    return () => {
      document.removeEventListener('pointerdown', outside);
      document.removeEventListener('keydown', escape);
    };
  }
  for (const fig of document.querySelectorAll('figure.ec')) {
    const original = fig.cloneNode(true);
    inspect(fig);
    if (typeof HTMLDialogElement === 'undefined' || !HTMLDialogElement.prototype.showModal) continue;
    const button = fig.querySelector('.press-zoom');
    button.hidden = false;
    button.addEventListener('click', () => {
      const copy = original.cloneNode(true);
      copy.removeAttribute('id');
      copy.querySelector('.press-zoom').remove();
      const d = document.createElement('dialog');
      d.id = 'im-enlarged';
      d.className = 'ec-dialog';
      d.setAttribute('aria-label', fig.getAttribute('aria-label'));
      d.innerHTML = '<div class="ec-tools"><b>The Imbalance</b><button class="ec-close" type="button" autofocus>Close ×</button></div>';
      const pan = document.createElement('div'), hint = document.createElement('div');
      pan.className = 'ec-viewport';
      hint.className = 'ec-swipe';
      hint.textContent = 'Scroll sideways to see the full chart →';
      const graphic = copy.querySelector('.ec-plot');
      graphic.replaceWith(hint,pan);
      pan.append(graphic);
      d.append(copy);
      document.body.append(d);
      const dispose = inspect(copy);
      d.querySelector('button').onclick = () => d.close();
      d.addEventListener('click',e => {
        if (e.target !== d) return;
        const r = d.getBoundingClientRect();
        if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) d.close();
      });
      const ro = new ResizeObserver(() => {
        const wide = pan.scrollWidth > pan.clientWidth + 2;
        hint.hidden = !wide;
        pan.tabIndex = wide ? 0 : -1;
      });
      ro.observe(pan);
      d.onclose = () => { ro.disconnect(); dispose?.(); d.remove(); button.focus({preventScroll:true}); };
      d.showModal();
    });
  }
})();

