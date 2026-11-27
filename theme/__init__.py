"""Sumi: the Shoji-flavoured look for Anki's own screens (deck list, overview, review, toolbars).
CSS, a data-sumi key on <html> so the stylesheet knows which screen it is on, the deck list chart
and its stats view (drawn in the deck list's own page). Everything here reads the collection; nothing writes to it."""
import json

import aqt
from aqt import gui_hooks, mw
from aqt.deckbrowser import DeckBrowser
from aqt.operations import QueryOp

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
    if screen in ("decks", "overview"):
        web.js.append(JS)
    web.head += (f"<script>document.documentElement.dataset.sumi='{screen}';"
                 f"document.documentElement.dataset.state='{_key(mw.state)}'</script>")
    if screen in ("decks", "overview", "review"):
        # fade in only when arriving from another screen or deck, not when the same page redraws (a deck collapsed)
        page = f"{screen}:{mw.col.decks.current()['id']}" if screen == "overview" and mw.col else screen
        web.head += (f"<script>(function(){{var l=sessionStorage.sumiPage;if(l&&l!=='{page}')"
                     f"document.documentElement.dataset.arrive='';sessionStorage.sumiPage='{page}'}})()</script>")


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
    # the chart goes under the deck list
    try:
        data = _json(_history())
    except Exception as e:  # a bad query must never take the deck list down with it
        print("sumi ridge:", e)
        return
    content.stats += (f'<div id="sumi-ridge"></div>'
                      f'<script>sumiRidge(document.getElementById("sumi-ridge"), {data})</script>')


def on_overview(_overview, content):
    # a small Days chart under the due counts: this deck and its subdecks
    try:
        did = mw.col.decks.current()["id"]
        data = _json(_history([did] + [c[1] for c in mw.col.decks.children(did)]))
    except Exception as e:
        print("sumi overview:", e)
        return
    content.table = content.table.replace(":</td>", "</td>")  # "New" not "New:" in the ledger rows
    content.table += (f'<div id="sumi-ridge" class="mini"></div>'
                      f'<script>sumiRidge(document.getElementById("sumi-ridge"), {data}, true)</script>')


# ---- the stats view ----

def _groups():
    """Top-level decks with their subdecks, as (name, [deck ids])."""
    out = []
    for d in mw.col.decks.all_names_and_ids(skip_empty_default=True, include_filtered=False):
        if "::" not in d.name:
            out.append((d.name, [d.id] + [c[1] for c in mw.col.decks.children(d.id)]))
    return out


def _payload(dids=None):
    return {"h": _history(dids), "x": ridge.extras(mw.col.db, mw.col.sched.day_cutoff, dids)}


_seen = []  # the deck picker's decks, as last sent to a stats view


def _full():
    groups = _groups()
    _seen[:] = groups
    s = mw.col.sched
    data = _payload()
    data["decks"] = ridge.decks(mw.col.db, s.day_cutoff, s.today, groups)
    data["names"] = [n for n, _ in groups]
    return data


BROWSE = {"today": "rated:1", "again": "rated:1:1"}  # today's reviews, and the ones you got wrong


def on_js(handled, msg, ctx):
    # sumi:stats:full opens the view; sumi:stats:<i> is its deck picker (-1 = all decks, else an index into _seen)
    # sumi:browse:today / :again opens the Browse window on today's cards (read only)
    if type(ctx).__name__ != "DeckBrowser":
        return handled
    if msg.startswith("sumi:browse:") and msg[12:] in BROWSE:
        aqt.dialogs.open("Browser", mw).search_for(BROWSE[msg[12:]])
        return True, None
    if not msg.startswith("sumi:stats:"):
        return handled
    try:
        arg = msg.rsplit(":", 1)[1]
        if arg == "full":
            return True, _full()
        i = int(arg)
        return True, _payload(None if i < 0 else _seen[i][1])
    except Exception as e:  # the page gets None and stays where it is
        print("sumi stats:", e)
        return True, None


# ---- speed and the deck list tree ----

class _Box:  # stands in for the page content while Study Stats builds its table off the main thread
    table = stats = ""


def _later(fn):
    """Study Stats' deck page table, built in the background and dropped into a slot (it read every review on the main thread)."""
    def run(overview, content):
        content.table += '<div id="sts-slot"></div>'

        def build(_col):
            box = _Box()
            fn(overview, box)
            return box.table

        def show(html):
            if html:
                overview.web.eval(f"(d=>d&&(d.outerHTML={_json(html)}))(document.getElementById('sts-slot'))")
        # start once the page is drawn: its query holds the collection lock, so starting now just stalls the next hook
        mw.progress.single_shot(0, lambda: QueryOp(parent=mw, op=build, success=show)
                                .failure(lambda e: print("sumi study stats:", e)).run_in_background())
    return run


def _study_stats():
    # the deck list table is hidden by sumi.css, so don't build it; the deck page one goes to the background
    for hook, name in ((gui_hooks.deck_browser_will_render_content, "append_to_browser"),
                       (gui_hooks.overview_will_render_content, "append_to_overview")):
        fns = getattr(hook, "_hooks", [])
        for i, fn in enumerate(fns):
            if getattr(fn, "__name__", "") == name and getattr(fn, "__module__", "").endswith("study_stats.src.overview"):
                if name == "append_to_browser":
                    del fns[i]
                else:
                    fns[i] = _later(fn)  # same place, so its table still sits above the chart
                break


_render_node = getattr(DeckBrowser, "_render_deck_node", None)


def _open_node(self, node, ctx):
    # subdecks always show. The tree is a fresh copy each draw, so this never reaches the collection;
    # sumi.css hides the +/- link
    node.collapsed = False
    return _render_node(self, node, ctx)


if _render_node:
    DeckBrowser._render_deck_node = _open_node
_study_stats()

gui_hooks.webview_will_set_content.append(on_content)
gui_hooks.deck_browser_will_render_content.append(on_decks)
gui_hooks.overview_will_render_content.append(on_overview)
gui_hooks.state_did_change.append(on_state)
gui_hooks.webview_did_receive_js_message.append(on_js)
