// The languages Bento offers, shared by the welcome (setup.js).
// kind: ja = everything, zh = Chinese-only look-up, sp = words with spaces between them, other = typed in
// help: py = pinyin, ro = romanisation (both over words not known yet), g = gender, ipa = pronunciation (both in the pop-up)
window.AH_LANGS = [['Japanese', '日本語', 'ja'], ['Chinese', '中文', 'zh', 'py'], ['English', 'English', 'sp', 'ipa'],['Korean', '한국어', 'sp', 'ro ipa'], ['Spanish', 'Español', 'sp', 'g ipa'],
  ['French', 'Français', 'sp', 'g ipa'], ['German', 'Deutsch', 'sp', 'g ipa'], ['Italian', 'Italiano', 'sp', 'g ipa'], ['Portuguese', 'Português', 'sp', 'g ipa'],
  ['Russian', 'Русский', 'sp', 'ro g ipa'], ['Dutch', 'Nederlands', 'sp', 'g ipa'], ['Swedish', 'Svenska', 'sp', 'g ipa'], ['Vietnamese', 'Tiếng Việt', 'sp', 'ipa'],
  ['Indonesian', 'Bahasa Indonesia', 'sp', 'ipa'], ['Turkish', 'Türkçe', 'sp', 'ipa'], ['Polish', 'Polski', 'sp', 'g ipa'], ['Something else', '', 'other'],
].map(([en, nat, kind, help = '']) => ({ en, nat, kind, help: help.split(' ') }));
