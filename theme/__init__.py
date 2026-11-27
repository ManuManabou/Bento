"""Sumi: the Shoji-flavoured look for Anki's own screens (deck list, overview, review, toolbars).
CSS only, plus a data-sumi key on <html> so the stylesheet knows which screen it is on."""
from aqt import gui_hooks, mw

ADDON = mw.addonManager.addonFromModule(__name__)
CSS = f"/_addons/{ADDON}/theme/sumi.css"
mw.addonManager.setWebExports(__name__, r"theme/.*\.(css|svg|woff2)")

# context class -> screen key the CSS uses
SCREENS = {
    "DeckBrowser": "decks", "Overview": "overview", "Reviewer": "review",
    "Toolbar": "toolbar", "TopToolbar": "toolbar",
    "DeckBrowserBottomBar": "decksbar", "OverviewBottomBar": "overviewbar", "ReviewerBottomBar": "reviewbar",
}


def _key(state):
    return {"deckBrowser": "decks", "overview": "overview", "review": "review"}.get(state, "")


def on_content(web, ctx):
    screen = SCREENS.get(type(ctx).__name__)
    if not screen:
        return  # editor, dialogs, card previews: left alone
    web.css.append(CSS)
    web.head += (f"<script>document.documentElement.dataset.sumi='{screen}';"
                 f"document.documentElement.dataset.state='{_key(mw.state)}'</script>")


def on_state(new, _old):
    # the toolbar isn't redrawn between screens, so tell it where we are (for the active-link dash)
    try:
        mw.toolbar.web.eval(f"document.documentElement.dataset.state='{_key(new)}'")
    except Exception:
        pass


gui_hooks.webview_will_set_content.append(on_content)
gui_hooks.state_did_change.append(on_state)
