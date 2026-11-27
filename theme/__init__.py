"""Sumi: the Shoji-flavoured look for Anki's own screens (deck list, overview, review, toolbars).
CSS, a data-sumi key on <html> so the stylesheet knows which screen it is on, the deck list chart
and its All stats window. Everything here reads the collection; nothing writes to it."""
import json

from aqt import gui_hooks, mw
from aqt.qt import QDialog, QTimer, QVBoxLayout
from aqt.utils import restoreGeom, saveGeom, tooltip
from aqt.webview import AnkiWebView

from . import ridge

ADDON = mw.addonManager.addonFromModule(__name__)
CSS = f"/_addons/{ADDON}/theme/sumi.css"
JS = f"/_addons/{ADDON}/theme/ridge.js"
mw.addonManager.setWebExports(__name__, r"theme/.*\.(css|svg|woff2|js)")

# context class -> screen key the CSS uses
SCREENS = {
    "DeckBrowser": "decks", "Overview": "overview", "Reviewer": "review",
    "Toolbar": "toolbar", "TopToolbar": "toolbar",
    "DeckBrowserBottomBar": "decksbar", "OverviewBottomBar": "overviewbar", "ReviewerBottomBar": "reviewbar",
}


def _key(state):
    return {"deckBrowser": "decks", "overview": "overview", "review": "review"}.get(state, "")


def _json(data):
    return json.dumps(data).replace("</", "<\\/")  # a deck called "</script>" can't end the script early


def on_content(web, ctx):
    screen = SCREENS.get(type(ctx).__name__)
    if not screen:
        return  # editor, dialogs, card previews: left alone
    web.css.append(CSS)
    if screen == "decks":
        web.js.append(JS)
    web.head += (f"<script>document.documentElement.dataset.sumi='{screen}';"
                 f"document.documentElement.dataset.state='{_key(mw.state)}'</script>")


def on_state(new, _old):
    # the toolbar isn't redrawn between screens, so tell it where we are (for the active-link dash)
    try:
        mw.toolbar.web.eval(f"document.documentElement.dataset.state='{_key(new)}'")
    except Exception:
        pass


def _history(dids=None):
    s = mw.col.sched
    return ridge.history(mw.col.db, s.day_cutoff, s.today, dids)


def on_decks(_browser, content):
    # the chart goes under the deck list; the CSS hides the heatmap grid it replaces
    try:
        data = _json(_history())
    except Exception as e:  # a bad query must never take the deck list down with it
        print("sumi ridge:", e)
        return
    content.stats += (f'<div id="sumi-ridge"></div>'
                      f'<script>sumiRidge(document.getElementById("sumi-ridge"), {data})</script>')


# ---- the All stats window ----

def _groups():
    """Top-level decks with their subdecks, as (name, [deck ids])."""
    out = []
    for d in mw.col.decks.all_names_and_ids(skip_empty_default=True, include_filtered=False):
        if "::" not in d.name:
            out.append((d.name, [d.id] + [c[1] for c in mw.col.decks.children(d.id)]))
    return out


def _payload(dids=None):
    return {"h": _history(dids), "x": ridge.extras(mw.col.db, mw.col.sched.day_cutoff, dids)}


class SumiStats(QDialog):
    def __init__(self):
        super().__init__(mw)
        self.setWindowTitle("Stats")
        self.groups = _groups()
        s = mw.col.sched
        data = _payload()
        data["decks"] = ridge.decks(mw.col.db, s.day_cutoff, s.today, self.groups)
        data["names"] = [n for n, _ in self.groups]
        self.web = AnkiWebView(parent=self, title="sumi stats")
        self.web.set_bridge_command(lambda _cmd: None, self)  # pycmd messages go through on_js below
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.web)
        self.resize(820, 900)
        restoreGeom(self, "sumiStats")
        self.web.stdHtml(f'<main class="sumi-stats" id="sumi-stats"></main>'
                         f'<script>sumiStats(document.getElementById("sumi-stats"), {_json(data)})</script>',
                         css=[CSS], js=[JS], head="<script>document.documentElement.dataset.sumi='stats'</script>",
                         context=self)

    def done(self, r):
        saveGeom(self, "sumiStats")
        self.web.cleanup()
        mw._sumi_stats = None
        super().done(r)


def show_stats():
    d = getattr(mw, "_sumi_stats", None)
    if d is None:
        try:
            d = mw._sumi_stats = SumiStats()
        except Exception as e:
            print("sumi stats:", e)
            return tooltip("Couldn't open the stats.")
    d.show()
    d.raise_()
    d.activateWindow()


def on_js(handled, msg, ctx):
    if msg == "sumi:stats":
        QTimer.singleShot(0, show_stats)  # open it after the click returns, not inside it
        return True, None
    if msg.startswith("sumi:stats:") and isinstance(ctx, SumiStats):
        try:  # the deck picker: -1 = all decks, else an index into the window's groups
            i = int(msg.rsplit(":", 1)[1])
            return True, _payload(None if i < 0 else ctx.groups[i][1])
        except Exception as e:
            print("sumi stats:", e)
            return True, None
    return handled


gui_hooks.webview_will_set_content.append(on_content)
gui_hooks.deck_browser_will_render_content.append(on_decks)
gui_hooks.state_did_change.append(on_state)
gui_hooks.webview_did_receive_js_message.append(on_js)
