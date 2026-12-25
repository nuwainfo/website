(() => {
    const list = document.getElementById('client-list');
    if (!list) return;
    const controls = list.previousElementSibling;
    const [prev, next] = controls.querySelectorAll('button');
    function refresh() {
        const end = list.scrollWidth - list.clientWidth;
        controls.hidden = end < 2;
        prev.disabled = list.scrollLeft < 1;
        next.disabled = list.scrollLeft >= end - 1;
    }
    function move(direction) {
        const gap = parseFloat(getComputedStyle(list).columnGap);
        list.scrollBy({left: direction * (list.clientWidth + gap)});
    }
    prev.addEventListener('click', () => move(-1));
    next.addEventListener('click', () => move(1));
    list.addEventListener('scroll', refresh, {passive: true});
    window.addEventListener('resize', refresh);
    refresh();
})();
