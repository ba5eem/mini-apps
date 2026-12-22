// The idea form. It sends nothing itself: it opens GitHub's own form with the answers filled in.
// GitHub cuts off very long addresses, so the answers are kept short enough to fit.
const form = document.getElementById('idea');
form.addEventListener('submit', e => {
  e.preventDefault();
  const url = new URL(form.action);
  for (const [key, value] of new FormData(form)) {
    const text = String(value).trim();
    if (text) url.searchParams.set(key, key === 'title' ? `App idea: ${text}` : text);
  }
  location.href = url;
});
