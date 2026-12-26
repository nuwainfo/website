class LocaleSwitcher {
    static rememberChoice(cookieName) {
        if (!cookieName) {
            return;
        }

        for (const link of document.querySelectorAll('[data-locale-link]')) {
            link.addEventListener('click', () => {
                const secure = location.protocol === 'https:' ? '; Secure' : '';
                document.cookie = cookieName + '=' + link.dataset.localeLink
                    + '; Path=/; Max-Age=31536000; SameSite=Lax' + secure;
            });
        }
    }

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
LocaleSwitcher.rememberChoice(document.currentScript?.dataset.languageCookie);
window.addEventListener('hashchange', () => LocaleSwitcher.preserveLocation());
