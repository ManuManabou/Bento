"""Sumi: the Shoji-flavoured look for Anki's own screens (deck list, overview, review, toolbars).
CSS only, plus a data-sumi key on <html> so the stylesheet knows which screen it is on."""
import json

from aqt import gui_hooks, mw

from . import ridge

ADDON = mw.addonManager.addonFromModule(__name__)
CSS = f"/_addons/{ADDON}/theme/sumi.css"
mw.addonManager.setWebExports(__name__, r"theme/.*\.(css|svg|woff2|js)")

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
    if screen == "decks":
        web.js.append(f"/_addons/{ADDON}/theme/ridge.js")
    web.head += (f"<script>document.documentElement.dataset.sumi='{screen}';"
                 f"document.documentElement.dataset.state='{_key(mw.state)}'</script>")


def on_state(new, _old):
    # the toolbar isn't redrawn between screens, so tell it where we are (for the active-link dash)
    try:
        mw.toolbar.web.eval(f"document.documentElement.dataset.state='{_key(new)}'")
    except Exception:
        pass


def on_decks(_browser, content):
    # the ink ridge goes under the deck list; the CSS hides the heatmap grid it replaces
    try:
        data = json.dumps(ridge.history(mw.col.db, mw.col.sched.day_cutoff, mw.col.sched.today))
    except Exception as e:  # a bad query must never take the deck list down with it
        print("sumi ridge:", e)
        return
    content.stats += (f'<div id="sumi-ridge"></div>'
                      f'<script>sumiRidge(document.getElementById("sumi-ridge"), {data})</script>')


gui_hooks.webview_will_set_content.append(on_content)
gui_hooks.deck_browser_will_render_content.append(on_decks)
gui_hooks.state_did_change.append(on_state)
