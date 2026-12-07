// Anki writes `anki-editable { color: black }` inside each field's shadow root when Anki is light, where editor.css
// can't reach: black text on Bento's dark fields. Each shadow root gets Bento's ink as it's made.
(function () {
  var attach = Element.prototype.attachShadow;
  Element.prototype.attachShadow = function (o) {
    var root = attach.call(this, o), s = document.createElement('style');
    s.textContent = 'anki-editable { color: var(--b-ink) !important; }';
    root.appendChild(s);
    return root;
  };
})();
