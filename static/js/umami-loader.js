(() => {
    const config = document.currentScript.dataset;
    if (location.hostname !== config.domain || navigator.doNotTrack === '1' || navigator.globalPrivacyControl === true) {
        return;
    }

    for (const source of ['script.js', 'recorder.js']) {
        const script = document.createElement('script');
        script.src = new URL(source, config.endpoint).href;
        script.async = false;
        script.dataset.websiteId = config.websiteId;
        script.dataset.domains = config.domain;
        script.dataset.doNotTrack = 'true';
        script.dataset.excludeSearch = 'true';
        script.dataset.excludeHash = 'true';
        document.head.append(script);
    }
})();
