const $$ = s => [...document.querySelectorAll(s)];
const press = (all, one) => all.forEach(b => b.setAttribute('aria-pressed', b === one));

// Home: switch the sample business.
const hero = document.querySelector('.hero');
$$('.pick button').forEach((b, i, all) => b.onclick = () => {
  press(all, b);
  hero.style.setProperty('--c', b.dataset.color);
  hero.style.setProperty('--ink', b.dataset.ink);
  document.querySelector('.say').textContent = b.dataset.say;
  $$('.demo').forEach((d, j) => d.hidden = j !== i);
});

// Library: filter, and copy a mini app to paste into Mini Reader.
$$('.kinds button').forEach((b, i, all) => b.onclick = () => {
  press(all, b);
  $$('.tile').forEach(t => t.hidden = b.dataset.show && !t.dataset.kind.split(' ').includes(b.dataset.show));
});
$$('.copy').forEach(b => b.onclick = async () => {
  try { await navigator.clipboard.writeText(b.previousElementSibling.getAttribute('href')); b.textContent = 'Copied'; }
  catch { b.textContent = 'Couldn’t copy'; }
  setTimeout(() => b.textContent = 'Copy', 2500);
});
