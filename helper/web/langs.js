// The languages Bento offers, shared by the welcome (setup.js) and the language button on the deck page (lang.js).
// kind: ja = everything, zh = Chinese-only look-up, sp = words with spaces between them, other = typed in
window.AH_LANGS = [['Japanese', '日本語', 'ja'], ['Chinese', '中文', 'zh'], ['Korean', '한국어', 'sp'], ['Spanish', 'Español', 'sp'],
  ['French', 'Français', 'sp'], ['German', 'Deutsch', 'sp'], ['Italian', 'Italiano', 'sp'], ['Portuguese', 'Português', 'sp'],
  ['Russian', 'Русский', 'sp'], ['Dutch', 'Nederlands', 'sp'], ['Swedish', 'Svenska', 'sp'], ['Vietnamese', 'Tiếng Việt', 'sp'],
  ['Indonesian', 'Bahasa Indonesia', 'sp'], ['Turkish', 'Türkçe', 'sp'], ['Polish', 'Polski', 'sp'], ['Something else', '', 'other'],
].map(([en, nat, kind]) => ({ en, nat, kind }));
