class LocaleSwitcher {
    static preserveLocation() {
        for (const link of document.querySelectorAll('[data-preserve-location]')) {
            const target = new URL(link.href);
            if (location.search) {
                target.search = location.search;
            }

            target.hash = location.hash;
            link.href = target.href;
        }
    }
}

LocaleSwitcher.preserveLocation();
window.addEventListener('hashchange', () => LocaleSwitcher.preserveLocation());
