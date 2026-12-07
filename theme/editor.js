// Anki writes `anki-editable { color: black }` inside each field's shadow root when Anki is light, where editor.css
// can't reach: black text on Bento's dark fields. Each shadow root gets Bento's ink as it's made.
(function () {
  // Kanji in Japanese shapes: without a language, Windows fills a field font's missing kanji from a Chinese font
  // (Microsoft YaHei), so 入 and others look wrong. Japanese first, like the Qt windows (palette.han_fallback)
  if (!document.documentElement.lang) document.documentElement.lang = 'ja';
  var attach = Element.prototype.attachShadow;
  Element.prototype.attachShadow = function (o) {
    var root = attach.call(this, o), s = document.createElement('style');
    s.textContent = 'anki-editable { color: var(--b-ink) !important; }';
    root.appendChild(s);
    return root;
  };
})();
