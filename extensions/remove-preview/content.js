const SAVED_HREF = 'data-no-preview-href';

function getAnchor(target) {
  return target instanceof Element ? target.closest('a') : null;
}

function isInternal(anchor) {
  const url = new URL(anchor.getAttribute('href'), document.baseURI);
  return url.origin === location.origin || url.protocol === 'javascript:';
}

function suppress(anchor) {
  if (!anchor || !anchor.hasAttribute('href') ||
      anchor.hasAttribute(SAVED_HREF) || !isInternal(anchor)) return;

  anchor.setAttribute(SAVED_HREF, anchor.getAttribute('href'));
  anchor.removeAttribute('href');
}

function restore(anchor) {
  if (!anchor || !anchor.hasAttribute(SAVED_HREF)) return;

  anchor.setAttribute('href', anchor.getAttribute(SAVED_HREF));
  anchor.removeAttribute(SAVED_HREF);
}

function onLeave(e) {
  const anchor = getAnchor(e.target);
  if (!anchor) return;

  // Don't restore when moving between children of the same link.
  if (e.relatedTarget instanceof Node &&
      anchor.contains(e.relatedTarget)) return;

  restore(anchor);
}

function onActivate(e) {
  const anchor = getAnchor(e.target);
  if (!anchor || !anchor.hasAttribute(SAVED_HREF)) return;

  // Restore for the site's click handler and native navigation.
  restore(anchor);

  // Hide the URL again while the pointer remains over the link.
  queueMicrotask(() => {
    if (anchor.isConnected && anchor.matches(':hover')) {
      suppress(anchor);
    }
  });
}

document.addEventListener('pointerover', e =>
  suppress(getAnchor(e.target)), true);

document.addEventListener('mouseover', e =>
  suppress(getAnchor(e.target)), true);

document.addEventListener('pointerout', onLeave, true);
document.addEventListener('mouseout', onLeave, true);

document.addEventListener('click', onActivate, true);

document.addEventListener('auxclick', e => {
  if (e.button === 1) onActivate(e);
}, true);

document.addEventListener('contextmenu', e =>
  restore(getAnchor(e.target)), true);
