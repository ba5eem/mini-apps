const $$ = s => [...document.querySelectorAll(s)];
const press = (all, one) => all.forEach(b => b.setAttribute('aria-pressed', b === one));

// Library: filter, and copy a nano app to paste into Mini Reader.
$$('.kinds button').forEach((b, i, all) => b.onclick = () => {
  press(all, b);
  $$('.tile').forEach(t => t.hidden = b.dataset.show && !t.dataset.kind.split(' ').includes(b.dataset.show));
});
$$('.copy').forEach(b => b.onclick = async () => {
  try { await navigator.clipboard.writeText(b.previousElementSibling.getAttribute('href')); b.textContent = 'Copied'; }
  catch { b.textContent = 'Couldn’t copy'; }
  setTimeout(() => b.textContent = 'Copy', 2500);
});
