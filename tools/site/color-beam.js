// Plays the animated codes on the colour codes page. The frames are one picture, laid out in rows, and this
// draws one of them at a time. Nothing moves until Start is pressed.
const stops = [];
document.querySelectorAll('.beam').forEach(box => {
  const canvas = box.querySelector('canvas'), ctx = canvas.getContext('2d'), status = box.querySelector('[data-status]');
  const [play, slower, faster] = ['play', 'slower', 'faster'].map(k => box.querySelector(`[data-${k}]`));
  const { sheet, side, across, frames } = box.dataset, speeds = [2, 3, 4, 6, 8, 10, 12, 15];
  let picture, running = false, started = 0, shown = -1, speed = speeds.indexOf(+box.dataset.speed);

  const say = () => {
    status.textContent = running ? `Frame ${shown + 1} of ${frames}, ${speeds[speed]} a second` : `Stopped. ${speeds[speed]} frames a second.`;
    play.textContent = running ? 'Stop' : 'Start';
    play.setAttribute('aria-pressed', running);
    slower.disabled = speed === 0;
    faster.disabled = speed === speeds.length - 1;
  };
  const draw = f => {
    shown = f;
    ctx.drawImage(picture, (f % across) * side, (f / across | 0) * side, side, side, 0, 0, side, side);
  };
  const tick = now => {
    if (!running) return;
    const f = Math.floor((now - started) * speeds[speed] / 1000) % frames;
    if (f !== shown) { draw(f); say(); }
    requestAnimationFrame(tick);
  };
  const start = () => {
    // One plays at a time, so the camera never has two in view.
    stops.forEach(f => f());
    running = true;
    // Carry on from the frame that is showing.
    started = performance.now() - Math.max(shown, 0) * 1000 / speeds[speed];
    say();
    requestAnimationFrame(tick);
  };
  const stop = () => { running = false; say(); };
  stops.push(stop);

  play.onclick = () => {
    if (running) return stop();
    if (picture) return start();
    // The frames are only downloaded once someone asks for them.
    status.textContent = 'Getting the frames…';
    picture = new Image();
    picture.onload = start;
    picture.onerror = () => { picture = null; status.textContent = 'The frames didn’t load. Try again.'; };
    picture.src = sheet;
  };
  const change = by => () => {
    speed = Math.max(0, Math.min(speeds.length - 1, speed + by));
    if (running) started = performance.now() - shown * 1000 / speeds[speed];
    say();
  };
  slower.onclick = change(-1);
  faster.onclick = change(1);
  // A hidden tab stops, so it isn't flickering away unseen.
  document.addEventListener('visibilitychange', () => { if (document.hidden && running) stop(); });
  // For tests: show one frame and wait until it is on screen.
  box.show = f => { draw(f); return new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); };
  box.hidden = false;
  say();
});
