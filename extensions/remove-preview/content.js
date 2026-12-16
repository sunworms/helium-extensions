const style = document.createElement('style');
style.textContent = 'a[data-href] { cursor: pointer; }';
document.head.append(style);

document.addEventListener('mouseover', e => {
  const a = e.target.closest('a[href]');
  if (!a) return;
  a.dataset.href = a.getAttribute('href');
  a.removeAttribute('href');
}, true);

function restore(e) {
  const a = e.target.closest('a[data-href]');
  if (!a) return;
  a.setAttribute('href', a.dataset.href);
  delete a.dataset.href;
}

document.addEventListener('mouseout', restore, true);
document.addEventListener('mousedown', restore, true);
