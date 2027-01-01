
// Switch UI language and record the choice before navigating.
function switchLanguage(code) {
    if (typeof window.track === 'function') {
        window.track('language_switched', { lang: code });
    }

    window.location = '/lang/' + code + '?next=' + encodeURIComponent(window.location.pathname + window.location.search);
}

window.switchLanguage = switchLanguage;
