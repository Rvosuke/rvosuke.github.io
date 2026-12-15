// A projected ribbon of points sits behind the still portrait. Redraw only
// when its size, theme or viewing angle changes.
(() => {
  'use strict';
  const canvas = document.getElementById('field');
  const ctx = canvas?.getContext('2d');
  if (!ctx) return;
  const portrait = canvas.parentElement;
  const motion = matchMedia('(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)');
  let width, height, x = 0, y = 0, targetX = 0, targetY = 0, animation;

  function draw() {
    const dark = document.documentElement.dataset.theme === 'dark';
    const small = width < 250;
    const rows = small ? 12 : 23;
    const columns = small ? 136 : 254;
    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = dark ? '#86baff' : '#2466d6';
    for (let i = 0; i < columns; i++) {
      const u = i * 2 * Math.PI / columns;
      for (let j = 0; j < rows; j++) {
        const v = 2 * j / (rows - 1) - 1;
        const angle = u + 0.105 * v;
        const r = 1 + .16 * v + .073 * Math.sin(3 * u + 2.4 * v) + .06 * Math.cos(2 * u - 2 * v);
        const z = Math.sin(2 * u - 2.2 * v);
        const px = .47 + .363 * r * Math.cos(angle) + .032 * Math.sin(angle) + .027 * x * z;
        const py = .50 + .335 * r * Math.sin(angle) - .128 * Math.cos(angle)
          + .05 * Math.sin(2 * u - 1.4 * v) + v * .045 + .03 * y * z;
        const fade = Math.max(0, Math.min(.95, Math.min(px, 1 - px, py, 1 - py) * 9));
        ctx.globalAlpha = fade * (.44 + .20 * z - .12 * v * v);
        ctx.beginPath();
        ctx.arc(px * width, py * height, (small ? .58 : .93) + .21 * z, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  function resize() {
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    const ratio = Math.min(devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    draw();
  }

  function update() {
    animation = 0;
    x += (targetX - x) * .15;
    y += (targetY - y) * .15;
    draw();
    if (Math.abs(x - targetX) + Math.abs(y - targetY) > .01) animation = requestAnimationFrame(update);
  }

  function reset() {
    targetX = targetY = 0;
    if (!motion.matches) {
      cancelAnimationFrame(animation);
      animation = x = y = 0;
      draw();
    } else if (!animation) update();
  }

  portrait.addEventListener('pointermove', event => {
    if (!motion.matches || event.pointerType === 'touch') return;
    const box = portrait.getBoundingClientRect();
    targetX = 2 * (event.clientX - box.left) / box.width - 1;
    targetY = 2 * (event.clientY - box.top) / box.height - 1;
    if (!animation) animation = requestAnimationFrame(update);
  });
  portrait.addEventListener('pointerleave', reset);
  motion.addEventListener('change', reset);
  new MutationObserver(draw).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  new ResizeObserver(resize).observe(canvas);
  resize();
})();
