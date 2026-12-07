// Measures every cropped photo on a page as a reader sees it: the photo file, the slot's size, the object-position the
// browser computes, and where words sit on top of the photo. Used by `check.py --page`; needs Node and Playwright.
//   node measure.js page.html [1440 390 ...]     prints JSON: { "1440": [ {src, file, w, h, pos, zones}, ... ], ... }
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const [target, ...ws] = process.argv.slice(2);
  const url = /^https?:|^file:/.test(target) ? target : 'file://' + path.resolve(target);
  const widths = ws.length ? ws.map(Number) : [1440, 390];
  const browser = await chromium.launch();
  const out = {};
  for (const w of widths) {
    const page = await (await browser.newContext({ viewport: { width: w, height: 900 } })).newPage();
    await page.goto(url);
    // lazy photos below the fold would never load, and the wait below would never end
    await page.evaluate(() => Promise.all([...document.images].map(i => { i.loading = 'eager'; return i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; }); })));
    out[w] = await page.evaluate(() => {
      const res = [];
      for (const img of document.images) {
        const cs = getComputedStyle(img), box = img.getBoundingClientRect();
        // a photo that failed to load is reported, not skipped: skipping it would read as a pass
        if (!img.naturalWidth) { if (img.currentSrc || img.getAttribute('src')) res.push({ src: img.currentSrc || img.src, broken: true }); continue; }
        if (box.width < 40 || box.height < 40 || cs.objectFit !== 'cover') continue;
        // what the reader sees: the image box cut by any ancestor that clips it (a zoomed photo overflows its slot)
        let clip = { left: 0, top: -1e9, right: innerWidth, bottom: 1e9 };
        for (let p = img.parentElement; p; p = p.parentElement) {
          const o = getComputedStyle(p);
          if (o.overflowX !== 'visible' || o.overflowY !== 'visible') {
            const r = p.getBoundingClientRect();
            clip = { left: Math.max(clip.left, r.left), top: Math.max(clip.top, r.top),
                     right: Math.min(clip.right, r.right), bottom: Math.min(clip.bottom, r.bottom) };
          }
        }
        const V = { left: Math.max(box.left, clip.left), top: Math.max(box.top, clip.top),
                    right: Math.min(box.right, clip.right), bottom: Math.min(box.bottom, clip.bottom) };
        V.w = V.right - V.left; V.h = V.bottom - V.top;
        if (V.w < 40 || V.h < 40) continue;
        const scale = Math.max(box.width / img.naturalWidth, box.height / img.naturalHeight);
        const rw = img.naturalWidth * scale, rh = img.naturalHeight * scale;
        const [px, py] = cs.objectPosition.split(' ');
        const zoom = box.width / (img.offsetWidth || box.width);   // a CSS transform scales px offsets too
        const off = (v, free) => v.endsWith('%') ? free * parseFloat(v) / 100 : parseFloat(v) * zoom;
        const dx = box.left + off(px, box.width - rw), dy = box.top + off(py, box.height - rh);
        const crop = [(V.left - dx) / rw, (V.top - dy) / rh, V.w / rw, V.h / rh];
        const zones = [];
        // every line of words that sits over the visible photo (line by line: a headline's box is wider than its words)
        const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
        for (let n = walker.nextNode(); n; n = walker.nextNode()) {
          if (!n.textContent.trim() || n.parentElement.closest('script,style,noscript')) continue;
          const range = document.createRange(); range.selectNodeContents(n);
          for (const r of range.getClientRects()) {
            const x0 = Math.max(r.left - 16, V.left), y0 = Math.max(r.top - 16, V.top);
            const x1 = Math.min(r.right + 16, V.right), y1 = Math.min(r.bottom + 16, V.bottom);
            if (x1 - x0 > 4 && y1 - y0 > 4) zones.push([(x0 - V.left) / V.w, (y0 - V.top) / V.h,
              (x1 - V.left) / V.w, (y1 - V.top) / V.h]);
          }
        }
        res.push({ src: img.currentSrc, w: V.w, h: V.h, objectPosition: cs.objectPosition, crop,
          scale: rw / img.naturalWidth, zones });
      }
      return res;
    });
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(String(e)); process.exit(1); });
