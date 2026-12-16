const root = document.documentElement;

function strip(a) {
  if (!a.hasAttribute('href')) return;
  a.dataset.href = a.getAttribute('href');
  a.removeAttribute('href');
}

function scan(node) {
  if (!(node instanceof Element)) return;
  if (node.matches('a')) strip(node);
  node.querySelectorAll('a[href]').forEach(strip);
}

new MutationObserver(mutations => {
  for (const m of mutations) {
    if (m.type === 'attributes') scan(m.target);
    else m.addedNodes.forEach(scan);
  }
}).observe(root, { subtree: true, childList: true, attributes: true, attributeFilter: ['href'] });

scan(root);

const style = document.createElement('style');
style.textContent = 'a[data-href] { cursor: pointer; }';
root.append(style);

function open(e) {
  const a = e.target.closest('a[data-href]');
  if (!a || e.defaultPrevented || e.button > 1) return;
  const url = new URL(a.dataset.href, location.href);
  if (!['http:', 'https:', 'mailto:'].includes(url.protocol)) return;
  if (a.target === '_blank' || e.button === 1 || e.ctrlKey || e.metaKey) {
    window.open(url.href, '_blank', 'noopener');
  } else {
    location.assign(url.href);
  }
}

window.addEventListener('click', open);
window.addEventListener('auxclick', open);
