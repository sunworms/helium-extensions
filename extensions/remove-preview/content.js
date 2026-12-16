const style = document.createElement('style');
style.textContent = 'a[data-href] { cursor: pointer; }';
document.head.append(style);

function getLink(e, selector) {
  return e.target instanceof Element
    ? e.target.closest(selector)
    : null;
}

function restore(a) {
  a.setAttribute('href', a.dataset.href);
  delete a.dataset.href;
}

document.addEventListener('mouseover', e => {
  const a = getLink(e, 'a[href]');
  if (!a || a.dataset.href !== undefined) return;

  a.dataset.href = a.getAttribute('href');
  a.removeAttribute('href');
}, true);

document.addEventListener('mouseout', e => {
  const a = getLink(e, 'a[data-href]');
  if (!a || a.contains(e.relatedTarget)) return;

  restore(a);
}, true);

// Restore only when a normal click is being activated.
document.addEventListener('click', e => {
  const a = getLink(e, 'a[data-href]');
  if (!a || e.altKey) return;

  restore(a);
}, true);

// Preserve middle-click navigation.
document.addEventListener('auxclick', e => {
  if (e.button !== 1) return;

  const a = getLink(e, 'a[data-href]');
  if (a) restore(a);
}, true);
