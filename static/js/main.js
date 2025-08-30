window.PC = (function () {
  function qs(sel) { return document.querySelector(sel); }
  function qsa(sel) { return document.querySelectorAll(sel); }

  function countdown(el) {
    const end = parseInt(el.dataset.end, 10) * 1000;
    function tick() {
      const now = Date.now();
      const diff = Math.max(0, end - now);
      const s = Math.floor(diff / 1000);
      const d = Math.floor(s / 86400);
      const h = Math.floor((s % 86400) / 3600);
      const m = Math.floor((s % 3600) / 60);
      const sec = s % 60;
      el.textContent = `距离结束：${d}天 ${h}时 ${m}分 ${sec}秒`;
      if (diff <= 0) clearInterval(timer);
    }
    tick();
    const timer = setInterval(tick, 1000);
  }

  function initCountdownAll() {
    qsa('.countdown').forEach(countdown);
  }

  // Event delegation for like/detail buttons
  document.addEventListener('click', function (e) {
    const likeBtn = e.target.closest('.btn-like');
    if (likeBtn) {
      const id = likeBtn.dataset.id;
      if (id) vote(parseInt(id, 10));
      return;
    }
    const detailBtn = e.target.closest('.btn-detail');
    if (detailBtn) {
      const id = detailBtn.dataset.id;
      if (id) openDetail(parseInt(id, 10));
      return;
    }
  });

  async function vote(submissionId) {
    try {
      const resp = await fetch(`/vote/${submissionId}/`, {
        method: 'POST',
        headers: { 'X-CSRFToken': getCSRFToken() }
      });
      if (resp.status === 403) {
        const msg = await resp.text();
        alert(msg || '禁止操作');
        return;
      }
      const data = await resp.json();
      if (data.ok) {
        const el = qs(`#likes-${submissionId}`);
        if (el) el.textContent = data.likes;
      }
    } catch (e) {
      console.error(e);
      alert('网络异常，请稍后再试');
    }
  }

  function getCSRFToken() {
    const name = 'csrftoken';
    const cookies = document.cookie ? document.cookie.split('; ') : [];
    for (const c of cookies) {
      const [k, v] = c.split('=');
      if (k === name) return decodeURIComponent(v);
    }
    const meta = document.querySelector('input[name=csrfmiddlewaretoken]');
    return meta ? meta.value : '';
  }

  async function openDetail(id) {
    try {
      const resp = await fetch(`/submission/${id}/`);
      const html = await resp.text();
      const body = qs('#drawer-body');
      body.innerHTML = html;
      const drawer = qs('#drawer');
      drawer.classList.remove('hidden');
      drawer.style.display = 'block';
    } catch (e) {
      console.error(e);
    }
  }

  function closeDrawer() {
    const drawer = qs('#drawer');
    drawer.classList.add('hidden');
    drawer.style.display = 'none';
    const body = qs('#drawer-body');
    if (body) body.innerHTML = '';
  }

  // Lightweight canvas cropper
  function initCropper(opts) {
    const input = qs(opts.inputSelector);
    const canvas = qs(opts.canvasSelector);
    if (!input || !canvas) return;
    const hiddenX = qs('#' + opts.hiddenFields.x);
    const hiddenY = qs('#' + opts.hiddenFields.y);
    const hiddenW = qs('#' + opts.hiddenFields.w);
    const hiddenH = qs('#' + opts.hiddenFields.h);

    const maxSide = parseInt(canvas.dataset.maxSide || '2048', 10);
    const wrapper = qs('#cropper');
    const ctx = canvas.getContext('2d');
    let img = new Image();
    let imgW = 0, imgH = 0;
    // crop rect in source image coordinates
    let crop = { x: 0, y: 0, w: 0, h: 0 };
    let dragging = false;
    let dragStart = { x: 0, y: 0 };

    input.addEventListener('change', function () {
      const file = this.files && this.files[0];
      if (!file) return;
      const url = URL.createObjectURL(file);
      img = new Image();
      img.onload = function () {
        imgW = img.naturalWidth; imgH = img.naturalHeight;
        // initial crop: centered square or full image
        const side = Math.min(imgW, imgH);
        crop.w = side; crop.h = side; crop.x = Math.floor((imgW - side) / 2); crop.y = Math.floor((imgH - side) / 2);
        draw();
        wrapper.classList.remove('hidden');
      };
      img.src = url;
    });

    function draw() {
      // scale image into canvas within maxSide for preview
      const scale = Math.min(maxSide / imgW, maxSide / imgH, 1);
      const cw = Math.floor(imgW * scale), ch = Math.floor(imgH * scale);
      canvas.width = cw; canvas.height = ch;
      ctx.drawImage(img, 0, 0, cw, ch);
      // draw crop rect overlay
      ctx.fillStyle = 'rgba(0,0,0,0.35)';
      ctx.fillRect(0, 0, cw, ch);
      const rx = Math.floor(crop.x * scale);
      const ry = Math.floor(crop.y * scale);
      const rw = Math.floor(crop.w * scale);
      const rh = Math.floor(crop.h * scale);
      ctx.clearRect(rx, ry, rw, rh);
      ctx.strokeStyle = '#0d6efd';
      ctx.lineWidth = 2;
      ctx.strokeRect(rx + 1, ry + 1, rw - 2, rh - 2);
      writeHidden();
    }

    function writeHidden() {
      if (hiddenX) hiddenX.value = Math.max(0, Math.min(Math.floor(crop.x), imgW - 1));
      if (hiddenY) hiddenY.value = Math.max(0, Math.min(Math.floor(crop.y), imgH - 1));
      if (hiddenW) hiddenW.value = Math.max(1, Math.min(Math.floor(crop.w), imgW - crop.x));
      if (hiddenH) hiddenH.value = Math.max(1, Math.min(Math.floor(crop.h), imgH - crop.y));
    }

    // Drag to move crop rect
    canvas.addEventListener('mousedown', (ev) => { dragging = true; dragStart = { x: ev.offsetX, y: ev.offsetY }; });
    canvas.addEventListener('mouseup', () => dragging = false);
    canvas.addEventListener('mouseleave', () => dragging = false);
    canvas.addEventListener('mousemove', (ev) => {
      if (!dragging) return;
      const dx = ev.offsetX - dragStart.x;
      const dy = ev.offsetY - dragStart.y;
      dragStart = { x: ev.offsetX, y: ev.offsetY };
      const scale = Math.min(maxSide / imgW, maxSide / imgH, 1);
      crop.x = Math.max(0, Math.min(crop.x + Math.round(dx / scale), imgW - crop.w));
      crop.y = Math.max(0, Math.min(crop.y + Math.round(dy / scale), imgH - crop.h));
      draw();
    });

    // Wheel to resize crop rect
    canvas.addEventListener('wheel', (ev) => {
      if (!imgW || !imgH) return;
      ev.preventDefault();
      const delta = Math.sign(ev.deltaY);
      const step = Math.round(Math.min(imgW, imgH) * 0.02);
      const newW = Math.max(50, Math.min(imgW, crop.w - delta * step));
      const newH = Math.max(50, Math.min(imgH, crop.h - delta * step));
      // keep square for simplicity
      const size = Math.min(newW, newH);
      // keep center while resizing
      const cx = crop.x + crop.w / 2;
      const cy = crop.y + crop.h / 2;
      crop.w = size; crop.h = size;
      crop.x = Math.max(0, Math.min(Math.round(cx - size / 2), imgW - size));
      crop.y = Math.max(0, Math.min(Math.round(cy - size / 2), imgH - size));
      draw();
    }, { passive: false });
  }

  return { initCountdownAll, vote, openDetail, closeDrawer, initCropper };
})();
window.PC = (function () {
  function qs(sel) { return document.querySelector(sel); }
  function qsa(sel) { return document.querySelectorAll(sel); }

  function countdown(el) {
    const end = parseInt(el.dataset.end, 10) * 1000;
    function tick() {
      const now = Date.now();
      const diff = Math.max(0, end - now);
      const s = Math.floor(diff / 1000);
      const d = Math.floor(s / 86400);
      const h = Math.floor((s % 86400) / 3600);
      const m = Math.floor((s % 3600) / 60);
      const sec = s % 60;
      el.textContent = `距离结束：${d}天 ${h}时 ${m}分 ${sec}秒`;
      if (diff <= 0) clearInterval(timer);
    }
    tick();
    const timer = setInterval(tick, 1000);
  }

  function initCountdownAll() {
    qsa('.countdown').forEach(countdown);
  }

  async function vote(submissionId) {
    try {
      const resp = await fetch(`/vote/${submissionId}/`, {
        method: 'POST',
        headers: { 'X-CSRFToken': getCSRFToken() }
      });
      if (resp.status === 403) {
        const msg = await resp.text();
        alert(msg || '禁止操作');
        return;
      }
      const data = await resp.json();
      if (data.ok) {
        const el = qs(`#likes-${submissionId}`);
        if (el) el.textContent = data.likes;
      }
    } catch (e) {
      console.error(e);
      alert('网络异常，请稍后再试');
    }
  }

  function getCSRFToken() {
    const name = 'csrftoken';
    const cookies = document.cookie ? document.cookie.split('; ') : [];
    for (const c of cookies) {
      const [k, v] = c.split('=');
      if (k === name) return decodeURIComponent(v);
    }
    const meta = document.querySelector('input[name=csrfmiddlewaretoken]');
    return meta ? meta.value : '';
  }

  async function openDetail(id) {
    try {
      const resp = await fetch(`/submission/${id}/`);
      const html = await resp.text();
      const body = qs('#drawer-body');
      body.innerHTML = html;
      const drawer = qs('#drawer');
      drawer.classList.remove('hidden');
      drawer.style.display = 'block';
    } catch (e) {
      console.error(e);
    }
  }

  function closeDrawer() {
    const drawer = qs('#drawer');
    drawer.classList.add('hidden');
    drawer.style.display = 'none';
    const body = qs('#drawer-body');
    if (body) body.innerHTML = '';
  }

  // 事件代理：避免内联 onclick
  document.addEventListener('click', function (e) {
    const t = e.target;
    if (t.closest('.btn-like')) {
      const id = t.closest('.btn-like').dataset.id;
      if (id) vote(id);
    }
    if (t.closest('.btn-detail')) {
      const id = t.closest('.btn-detail').dataset.id;
      if (id) openDetail(id);
    }
    if (t.closest('.drawer-close')) {
      closeDrawer();
    }
  });

  return { initCountdownAll, vote, openDetail, closeDrawer };
})();
