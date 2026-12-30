"""Sumi: the ink-and-paper look for Anki's own screens (deck list, overview, review, toolbars).
CSS, a data-sumi key on <html> so the stylesheet knows which screen it is on, the deck list chart
and its stats view (drawn in the deck list's own page). Everything here reads the collection; nothing writes to it."""
import html
import json
import os
import re
import string
import sys
import time

import anki.lang
import aqt
from anki.collection import SearchNode
from anki.utils import ids2str
from anki.notetypes_pb2 import StockNotetype
from aqt import gui_hooks, mw, studydeck
from aqt.browser.sidebar.item import SidebarItem
from aqt.browser.sidebar.tree import SidebarStage
from aqt.deckbrowser import DeckBrowser
from aqt.overview import Overview
from aqt.operations import QueryOp
from aqt.qt import QColor, QFont, QFontDatabase, QPropertyAnimation, QTimer
from aqt.theme import Theme, theme_manager
from aqt.utils import tooltip, tr
from aqt.webview import AnkiWebView

from . import icons, kanji, palette, ridge
from ..core import modlist, syncguard

ADDON = mw.addonManager.addonFromModule(__name__)
CSS = f"/_addons/{ADDON}/theme/sumi.css"
JS = f"/_addons/{ADDON}/theme/ridge.js"
EDITOR_CSS = f"/_addons/{ADDON}/theme/editor.css"
EDITOR_JS = f"/_addons/{ADDON}/theme/editor.js"
SETTINGS_CSS = f"/_addons/{ADDON}/theme/settings.css"
SETTINGS_JS = f"/_addons/{ADDON}/theme/settings.js"
ICONS_JS = f"/_addons/{ADDON}/theme/icons.js"
KANJI_CSS = f"/_addons/{ADDON}/theme/kanji.css"
KANJI_JS = f"/_addons/{ADDON}/theme/kanji.js"
# deck list and deck page zoom follows the window, so any screen gets the page at a size that fills it.
# Deck page: 960px tall and 1700px wide at 100%, kept between 80% (small laptops scroll) and 150%.
# Deck list: its real height (560px at least, so two decks don't blow up), 1280px wide (the 1080px band and a margin),
# up to 200%, so a big screen fills with big, easy text. A page taller than that zooms down to fit, never a scroll bar.
# body.offsetHeight is in unzoomed px, so a new zoom doesn't feed back into the height it is measured from
# Inside a page the zoom only ever shrinks (instantly, before the paint): stats toggled off and on again come back
# at the same size, with no rescale and no scroll bar flash. It grows only when the window does, or once when the page
# first lays out (the head only guesses, from the last visit to this screen in sessionStorage)
ZOOM = ("<script>(function(){var h=document.documentElement,s=sessionStorage,d=h.dataset.sumi=='decks',k='sumiZ'+h.dataset.sumi;"
        "function z(e){var b=document.body,n=d?560:960,c;"
        # the stats view is a tall page of its own: measured, it would shrink the deck list for good (closeStats re-measures)
        "if(document.getElementById('sumi-stats'))return;"
        # a fixed size from Settings (data-page, in %): no fit at all, so a tall page scrolls
        "if(h.dataset.page){h.style.setProperty('--z',(h.dataset.page/100).toFixed(3));return}"
        "if(b){c=getComputedStyle(b);n=Math.max(n,b.offsetHeight+parseFloat(c.marginTop)+parseFloat(c.marginBottom))}"
        # rounded down, with 2px to spare
        # wider than its column (680 or 760px and a margin), a window never shrinks the page for its width: only a big one
        # grows it. Never below 85%: on a small window (900x700) text stays readable, and a tall page scrolls a little
        "var w=Math.max(innerWidth/(d?1280:1700),Math.min(1,innerWidth/(d?800:880))),"
        "v=Math.floor(1e3*Math.max(.85,Math.min(d?2:1.5,w,(innerHeight-2)/n)))/1e3,o=parseFloat(h.style.getPropertyValue('--z'))||+s[k]||9;"
        # a new chart range ('range', ridge.js) may grow back, but never past the size the page opened at (z0):
        # 3M then 6M comes back to full size, and a short ALL doesn't blow the page up
        "if(e&&e.type=='range')v=Math.min(v,+h.dataset.z0||v);"
        "if(v<o||e&&e.type!='head'){h.style.setProperty('--z',v.toFixed(3));s[k]=v;if(e&&e.type!='range')h.dataset.z0=v}"
        "else if(!h.style.getPropertyValue('--z'))h.style.setProperty('--z',o.toFixed(3))}"
        "window.sumiZoom=z;z({type:'head'});addEventListener('resize',z);addEventListener('DOMContentLoaded',function(e){z(e);new ResizeObserver(function(){z()}).observe(document.body)})})()</script>")
# The Back button and gear scale with the window's width only (--cz), the same on every screen: the page zoom also
# follows the height, which differs a little per screen (each bottom bar is its own height), so they would jump
CORNER_ZOOM = ("<script>(function(){var h=document.documentElement;function z(){"
               "h.style.setProperty('--cz',Math.max(.8,Math.min(1.35,innerWidth/1900)).toFixed(3))}z();addEventListener('resize',z)})()</script>")
# Anki's first page is drawn before the window has its final size, so it jumps a few times. On the first page of a
# session the deck list stays blank until resizing has been quiet for 300ms (1.6s at most), then fades up once
BOOT = ("h.dataset.boot='';h.dataset.arrive='';var t,d=function(){delete h.dataset.boot;removeEventListener('resize',r)},"
        "r=function(){clearTimeout(t);t=setTimeout(d,300)};addEventListener('resize',r);addEventListener('load',r);setTimeout(d,1600);")
IO_KIND = StockNotetype.OriginalStockKind.ORIGINAL_STOCK_KIND_IMAGE_OCCLUSION
mw.addonManager.setWebExports(__name__, r"theme/.*\.(css|svg|woff2|js)")
# top left on the deck page and the card page, across from the gear: one step back (bento:back)
BACK_BUTTON = ('<button id="sumi-back" type="button" onclick="pycmd(&quot;bento:back&quot;)">'
               '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
               'stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg>')  # + "Back" in the language picked, on_content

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


def _i18n():
    """Bento Helper's word table (helper/i18n.py), or None while it's off."""
    return getattr(sys.modules.get(__name__.rsplit(".", 1)[0] + ".mods.bento_helper"), "i18n", None)


def t(s, **v):
    """Bento's words in Anki's language (helper/i18n.py). English while Bento Helper is off."""
    i = _i18n()
    return i.t(s, **v) if i else s.format(**v) if v else s


def _words():
    """The same words for the page's scripts (bt() in each .js), and which language they're in."""
    i = _i18n()
    return (f"window.bentoWords={_json(i.table() if i else {})};window.bentoLang={_json(i.LANG if i else 'en')};"
            f"document.documentElement.dataset.bentoLang=bentoLang;"
            f"window.bentoLocale={_json(anki.lang.current_lang.replace('_', '-'))};")  # dates and numbers (ridge.js loc)


def on_content(web, ctx):
    if type(ctx).__name__ == "Editor":
        web.css.append(EDITOR_CSS)  # only hides a few buttons; the editor keeps Anki's own look
        web.head += _look_style(palette.editor_css(*_look(), theme_manager.night_mode))
        web.js.append(f"{EDITOR_JS}?han={_han()}")  # field text in Bento's ink (editor.js); a script in head doesn't run here
    screen = SCREENS.get(type(ctx).__name__)
    if not screen:
        return  # editor, dialogs, card previews: left alone
    web.css.append(CSS)
    web.head += _look_style(_page_css())
    if screen in ("decks", "overview", "review"):
        web.head += f"<script>{_words()}</script>"
    if screen in ("decks", "overview"):
        web.js.append(JS)
        web.js.append(ICONS_JS)
        web.css.append(KANJI_CSS)  # the Kanji Grid sheet (kanji.js), opened from the Kanji Grid buttons
        web.js.append(KANJI_JS)
        # deck icons: the picks, the whole set (the picker draws from it), and which deck this page is (the deck page's title)
        web.head += ("<script>window.bentoIcons=" + _json(icons.shown(_bento().get("icons"))) + ";window.bentoIconData=" + _json(icons.data())
                     + (f";window.bentoDeckId='{mw.col.decks.current()['id']}'" if screen == "overview" and mw.col else "") + "</script>")
    web.head += (f"<script>document.documentElement.dataset.sumi='{screen}';"
                 f"document.documentElement.dataset.state='{_key(mw.state)}'</script>")
    if screen in ("decks", "overview"):
        # Settings' Page size: a fixed size skips the fit to the window (ZOOM reads it); Deck icons off hides every icon (sumi.css)
        opts = palette.options(_bento())
        web.head += ("<script>" + (f"document.documentElement.dataset.page='{opts['page']}';" if type(opts.get("page")) is int else "")
                     + ("document.documentElement.dataset.noicons='';" if opts.get("deck_icons") == "off" else "") + "</script>" + ZOOM)
    if _on and screen in ("decks", "overview", "review"):  # a redrawn page has no sheet open: the bars come back too
        _sheet(False, None)
    if screen == "decks":  # the Settings tab draws over the deck list (settings.js)
        web.css.append(SETTINGS_CSS)
        web.js.append(SETTINGS_JS)
        if _open:  # Settings was clicked on another screen: open it as soon as the deck list is up
            _open.clear()
            web.head += "<script>window.bentoOpen=1</script>"
        if _stats_open:  # the same for Stats: the deck list opens straight into its stats view (on_decks)
            _stats_open.clear()
            web.head += "<script>window.bentoStatsOpen=1</script>"
    if screen in ("decks", "overview", "review"):
        web.head += CORNER_ZOOM
        web.head += _gear(screen)
        # fade in only when arriving from another screen or deck, not when the same page redraws (a deck collapsed)
        page = f"{screen}:{mw.col.decks.current()['id']}" if screen == "overview" and mw.col else screen
        # the deck page also holds itself hidden on arrival until its late stats blocks are in (sumiHold), 600ms at most
        hold = ("h.dataset.hold='';setTimeout(function(){delete h.dataset.hold},600);" if screen == "overview" else "")
        boot = BOOT.replace("h.dataset.boot=''", "h.dataset.boot=" + json.dumps(t("Loading…"))) if screen in ("decks", "overview") else ""
        web.head += (f"<script>(function(){{var h=document.documentElement,l=sessionStorage.sumiPage;if(!l){{{boot}}}"
                     f"else if(l!=='{page}'){{h.dataset.arrive='';{hold}}}sessionStorage.sumiPage='{page}'}})()</script>")
    if screen in ("overview", "review"):
        web.body += BACK_BUTTON + html.escape(t("Back")) + "</button>"
    if screen == "review":  # review focus: Esc goes back to the deck page (an open word popup shuts first, lookup.js)
        web.body += ("<script>addEventListener('keydown',function(e){if(e.key==='Escape'&&!e.defaultPrevented"
                     "&&!document.querySelector('.ah-pop:not([hidden])'))pycmd('bento:back')},true)</script>")
    if screen == "reviewbar":  # MORE drops Anki's text triangle (▼ on Windows, ▾ elsewhere)
        web.body = web.body.replace(" ▼", "").replace(" ▾", "")
    if screen == "reviewbar" and _bento().get("timer") == "off":  # sumi.css hides Anki's answer timer (#time)
        web.head += "<script>document.documentElement.dataset.notimer=''</script>"


_dyn_seen = {}  # (collection, filtered deck id) -> {card id: ms it first showed there}; answered ones go home


def _seen_in_filtered(card):
    if card.odid:  # in a filtered deck, did is that deck
        _dyn_seen.setdefault((id(mw.col), card.did), {}).setdefault(card.id, int(time.time() * 1000))


gui_hooks.reviewer_did_show_question.append(_seen_in_filtered)


def _congrats():
    """The finished-deck page's numbers: today's reviews in this deck and its subdecks, the next 6 days due,
    and Anki's language with a few of its own words, so the page reads right in any language Anki speaks."""
    col = mw.col
    deck = col.decks.current()
    dl = ids2str(col.decks.deck_and_child_ids(deck["id"]))
    cards = f"(did in {dl} or odid in {dl})"  # a card sitting in a filtered deck still counts for its home deck
    t0 = (col.sched.day_cutoff - 86400) * 1000
    if deck.get("dyn"):  # its answered cards went home: count the ones that showed in it, from when they first did
        seen = {c: t for c, t in _dyn_seen.get((id(col), deck["id"]), {}).items() if t >= t0}  # today's only
        cards = f"(did in {dl} or id in {ids2str(seen)})" if seen else f"did in {dl}"
        rows = col.db.all(f"select cid, id, time, ease from revlog where id > ? and ease > 0"
                          f" and cid in (select id from cards where {cards})", t0)
        rows = [r for r in rows if r[1] >= seen.get(r[0], 0)]  # a review in its home deck before it came here isn't one
        n, secs, right = len(rows), sum(r[2] for r in rows) / 1000.0, sum(r[3] > 1 for r in rows)
    else:
        n, secs, right = col.db.first(
            f"select count(), coalesce(sum(time), 0) / 1000.0, coalesce(sum(ease > 1), 0) from revlog"
            f" where id > ? and ease > 0 and cid in (select id from cards where {cards})", t0)
    today = col.sched.today
    day = "(case when odid then odue else due end)"  # in a filtered deck, due is its place in the queue
    due = dict(col.db.all(f"select {day} - {today}, count() from cards where {cards}"
                          f" and queue in (2, 3) and {day} between ? and ? group by 1", today + 1, today + 6))
    ahead = [due.get(k, 0) for k in range(1, 7)]
    try:  # a Kanji (or Hanzi) Grid button, for Japanese and Chinese decks only
        has_kanji = _grid(col, col.decks.deck_and_child_ids(deck["id"]))
    except Exception as e:
        print("sumi kanji grid:", e)
        has_kanji = ""
    # never had a card: nothing to cross off. Not a filtered deck: its answered cards go back home, so it's often empty
    empty = not deck.get("dyn") and not col.db.scalar(f"select 1 from cards where {cards} limit 1")
    try:  # Next deck: the first deck in Anki's order with cards waiting, not this one or its subdecks
        mine = set(col.decks.deck_and_child_ids(deck["id"]))
        nxt = next(([n.deck_id, n.name] for n in col.sched.deck_due_tree().children
                    if n.deck_id not in mine and n.new_count + n.learn_count + n.review_count), None)
    except Exception as e:
        print("sumi next deck:", e)
        nxt = None
    return {"kanji": has_kanji, "empty": empty, "next": nxt,
        "name": deck["name"].split("::")[-1], "lang": anki.lang.current_lang.replace("_", "-"),
        "t0": col.sched.day_cutoff - 86400, "n": n, "secs": secs, "pct": round(100 * right / n) if n else 0, "ahead": ahead,
        "tr": {"custom": tr.actions_custom_study(), "decks": tr.actions_decks(), "week": tr.statistics_future_due_title(),
               "total": tr.statistics_cards(cards=sum(ahead)),
               "lede": col._backend.studied_today_message(cards=n, seconds=secs)},
    }


def on_style(web):
    # the "finished this deck" page is a Svelte page, so on_content never sees it: theme it once it has loaded
    if web is not mw.web or not web.url().path().endswith("/congrats"):
        return
    try:
        data = _json(_congrats())
    except Exception as e:
        print("sumi congrats:", e)
        data = "null"
    web.eval("(function(){var h=document.documentElement;if(h.dataset.sumi)return;"
             "h.dataset.sumi='congrats';h.dataset.state='overview';" + _words()
             + ("h.dataset.still='';" if _bento().get("motion") == "reduced" else "")  # Motion: Reduced (sumi.css data-still)
             + (f"window.bentoDeckId='{mw.col.decks.current()['id']}';" if mw.col else "")  # the Kanji Grid opens this deck
             + f"var l=document.createElement('link');l.rel='stylesheet';l.href='{CSS}';document.head.appendChild(l);"
             f"var k=document.createElement('link');k.rel='stylesheet';k.href='{KANJI_CSS}';document.head.appendChild(k);"
             f"var j=document.createElement('script');j.src='{KANJI_JS}';document.head.appendChild(j);"
             f"var t=document.createElement('style');t.id='bento-look';t.textContent={_json(_page_css())};"
             "document.head.appendChild(t);"
             f"var s=document.createElement('script');s.src='{JS}';s.onload=function(){{sumiCongrats({data})}};"
             "document.head.appendChild(s)})()")
    try:  # done for today: Options and Description go from the bottom bar, Custom study stays (sumi.css data-done)
        mw.bottomWeb.eval("document.documentElement.dataset.done=''")
    except Exception:
        pass


def on_state(new, _old):
    global _page_for
    if new != "overview":
        _page_for = None
    # review focus: the top bar goes while you review (the card and Fail/Pass only), back on any other screen
    try:
        if new == "review":
            mw.toolbarWeb.hide()
        elif _old == "review":
            mw.toolbarWeb.show()
    except Exception:
        pass
    # the toolbar isn't redrawn between screens, so tell it where we are (for the active-link dash)
    try:
        mw.toolbar.web.eval(f"document.documentElement.dataset.state='{_key(new)}'")
    except Exception:
        pass


def _history(dids=None, ext=False):
    s = mw.col.sched
    return ridge.history(mw.col.db, s.day_cutoff, s.today, dids, ext)


def on_decks(_browser, content):
    # the chart goes under the deck list
    try:
        h = _history()
        try:  # the waiting count the deck list shows (limits applied), not every due card
            h["due_today"] = ridge.capped(mw.col.sched.deck_due_tree())
        except Exception as e:
            print("sumi waiting:", e)
        data = _json(h)
    except Exception as e:  # a bad query must never take the deck list down with it
        print("sumi ridge:", e)
        return
    try:  # a grid button when any deck on this profile holds Japanese or Chinese: Kanji Grid if any is Japanese
        names = {_grid(mw.col, ids) for _, ids in _groups()}
        has_kanji = json.dumps("Kanji Grid" if "Kanji Grid" in names else "Hanzi Grid" if "Hanzi Grid" in names else "")
    except Exception as e:
        print("sumi kanji grid:", e)
        has_kanji = '""'
    content.stats += (f'<div id="sumi-ridge"></div>'
                      f'<script>window.sumiKanji={has_kanji};sumiRidge(document.getElementById("sumi-ridge"), {data});sumiContours();sumiFold();'
                      f'window.bentoStatsOpen&&(window.bentoStatsOpen=0,sumiOpenStats())</script>')


SYNCED = "bentoSynced"  # our own last sync time (ms), kept with the profile


def _last_sync():
    """The last sync in ms: the collection's, or ours when newer. Anki leaves col.ls alone when a sync moves nothing."""
    return max(mw.col.db.scalar("select ls from col") or 0, (mw.pm.profile or {}).get(SYNCED) or 0)


def _synced():
    # this hook runs after a failed sync too. Changes made here since the last real sync (mod > ls) mean it didn't
    # get through, so the line stays. ponytail: a failed sync with nothing new on this side still clears it
    try:
        if mw.col and mw.col.db.scalar("select mod <= ls from col"):
            mw.pm.profile[SYNCED] = int(time.time() * 1000)
    except Exception as e:
        print("bento synced:", e)


def on_overview(_overview, content):
    # a small Days chart under the due counts: this deck and its subdecks
    try:
        did = mw.col.decks.current()["id"]
        dids = [did] + [c[1] for c in mw.col.decks.children(did)]
        # the imported history (NativShark) is Japanese study: it shows on a top-level Japanese deck's page too.
        # ponytail: every top-level Japanese deck gets it; tie it to one deck if someone ever keeps two
        try:
            ja = "::" not in mw.col.decks.current()["name"] and _grid(mw.col, dids) == "Kanji Grid"
        except Exception:
            ja = False
        data = _json(_history(dids, ja))
    except Exception as e:
        print("sumi overview:", e)
        return
    try:  # a Kanji (or Hanzi) Grid button, for Japanese and Chinese decks only
        has_kanji = json.dumps(_grid(mw.col, dids))
    except Exception as e:
        print("sumi kanji grid:", e)
        has_kanji = '""'
    content.table = content.table.replace(":</td>", "</td>")  # "New" not "New:" in the ledger rows
    content.deck = content.deck.replace("::", " › ")  # a subdeck's title reads as a path, not Anki's own "::"
    # nothing due: Study Now drops to an outline. The contour lines fill the empty right side (deck page only)
    nodue = "document.documentElement.dataset.nodue='';" if not sum(mw.col.sched.counts()) else ""
    try:  # an old last sync: say so under Study Now, with a Sync button. Nothing when logged out or recent
        old = mw.pm.sync_auth() and syncguard.note(_last_sync(), time.time(), t=t)
        if old:
            content.table += (f'<div id="bento-sync"><span>{html.escape(old)}</span>'
                              f'<button type="button" onclick="pycmd(\'bento:sync\')">{html.escape(t("Sync"))}</button></div>')
    except Exception as e:
        print("bento sync line:", e)
    content.table += (f'<div id="sumi-ridge" class="mini"></div>'
                      f'<script>{nodue}window.sumiKanji={has_kanji};sumiRidge(document.getElementById("sumi-ridge"), {data}, true);sumiContours();sumiHold()</script>')


# ---- the stats view ----

_jcache = {"key": None, "v": {}}


def _grid(col, dids):
    """kanji.grid_name for these decks, remembered until the collection changes (a new profile or any edit)."""
    key = (id(col), col.mod)
    if _jcache["key"] != key:
        _jcache.update(key=key, v={})
    ids = tuple(sorted(dids))
    if ids not in _jcache["v"]:
        _jcache["v"][ids] = kanji.grid_name(col.db, ids)
    return _jcache["v"][ids]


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


THEMES = {"system": Theme.FOLLOW_SYSTEM, "light": Theme.LIGHT, "dark": Theme.DARK}


def _bento():
    return mw.addonManager.getConfig(ADDON) or {}


def _look():
    return palette.pick(_bento().get("look"))


def _page_css():
    """The page's colours and font, for <style id="bento-look">."""
    return palette.page_css(*_look()) + palette.font_css(_bento().get("font"))


def _look_style(css):
    return '<style id="bento-look">' + css + "</style>"  # validated hex only, so nothing can close the tag


def _gear(screen):
    """The Look and Add-ons groups for Bento Helper's gear, and motion off when asked (sumi.css data-still).
    The card screen gets no Add-ons group: card scripts share that page, so _set ignores mods sent from it."""
    c = _bento()
    still = c.get("motion") == "reduced"
    pal, acc = _look()
    look = {"theme": next((k for k, t in THEMES.items() if t == mw.pm.theme()), "system"),
            "motion": "reduced" if still else "on", "palette": pal, "accent": acc if acc in palette.ACCENTS else "custom",
            "custom": palette.saved_custom(c.get("look"))}
    look.update({"font": palette.DEFAULT_FONT, "card_size": 100, "timer": "on", "goal": 0, "browse": "trim", "page": "auto", "deck_icons": "on"},
                **palette.options(c))
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    loaded = getattr(sys.modules.get(ADDON), "status", {})
    # the fourth value says the row gets a Settings button: the add-on is on, loaded, and has settings to open
    on = c.get("mods") if isinstance(c.get("mods"), dict) else {}  # a hand-edited null or list counts as all on
    mods = [] if screen == "review" else [[k, name, on.get(k, True) is True,
                                           on.get(k, True) is True and loaded.get(k) == "loaded" and _has_settings(k, root)]
                                          for k, _orig, name in modlist.MODS if k != "bento_helper"]
    palettes = [[k, p["label"], {m: {n: p[m][n] for n in ("page", "ink", "soft")} for m in ("dark", "light")}, p["hue"]]
                for k, p in palette.PALETTES.items()]
    accents = [[k, a["label"], {"dark": a["dark"], "light": a["light"]}] for k, a in palette.ACCENTS.items()]
    # prefs: the deck page's chart picks (ridge.js store), kept here because Anki's pages forget localStorage on a restart
    # the answer buttons as they are now: Fail and Pass while a PassFail runs (Bento's, or the user's own copy)
    pf = next((o for k, o, _n in modlist.MODS if k == "passfail"), "")
    pf_on = loaded.get("passfail") == "loaded" or bool(pf and os.path.isdir(mw.addonManager.addonsFolder(pf)) and mw.addonManager.isEnabled(pf))
    gear = {"look": look, "mods": mods, "palettes": palettes, "accents": accents, "prefs": ridge.prefs(c.get("prefs"), {}), "passfail": pf_on}
    return ("<script>window.bentoGear=" + _json(gear) + ";"
            + ("document.documentElement.dataset.still='';" if still else "")
            # card text size: sumi.css zooms the card by --card-z (review screen only)
            + (f"document.documentElement.dataset.cardz='';document.documentElement.style.setProperty('--card-z','{look['card_size'] / 100}');"
               if screen == "review" and look["card_size"] != 100 else "") + "</script>")


def _set(d):
    """bento:set from Settings: theme and motion now, an add-on on or off at the next start."""
    c = _bento()
    if isinstance(d.get("theme"), str) and d["theme"] in THEMES and THEMES[d["theme"]] != mw.pm.theme():
        _flip_theme(THEMES[d["theme"]])
    if isinstance(d.get("motion"), str) and d["motion"] in ("on", "reduced"):
        c["motion"] = d["motion"]
    mods = d.get("mods")
    if not isinstance(c.get("mods"), dict):
        c["mods"] = {}
    for k, v in (mods if isinstance(mods, dict) else {}).items():
        if k in {m[0] for m in modlist.MODS} and isinstance(v, bool):
            c["mods"][k] = v
    font, goal = c.get("font"), c.get("goal")
    c.update(palette.options(d))
    if (c.get("goal") or 0) != (goal or 0) and mw.state == "deckBrowser":  # (no goal saved yet and Off are the same)
        # the Today tile behind the open sheet shows the new goal at once (ridge.js sumiGoal)
        mw.deckBrowser.web.eval(f"window.sumiGoal && sumiGoal({ridge.goal_of(c.get('goal'))})")
    look = palette.merge(c.get("look"), d)
    changed = look != c.get("look", {}) or c.get("font") != font
    if changed:
        c["look"] = look
    mw.addonManager.writeConfig(ADDON, c)
    if changed:
        _restyle()


def phone_accent():
    """The picked accent as (light, dark) on the picked look's pages, for the Bento note type that phones draw (helper starter)."""
    pal, acc = _look()[:2]  # fitted to the picked look's pages (fuji, slate), not Sumi's: 4.5:1 on what the phone shows
    return palette.shown(pal, acc, False)["acc"], palette.shown(pal, acc, True)["acc"]


def phone_look():
    """The picked look's page colours as (light, dark), for the Bento note type that phones draw (helper starter)."""
    out = []
    for mode, alpha in (("light", ".30"), ("dark", ".32")):
        c = palette._pal(_look()[0])[mode]
        ink = " ".join(str(round(v * 255)) for v in palette._rgb(c["ink"]))
        out.append({"page": c["page"].lower(), "ink": c["ink"].lower(), "soft": c["soft"].lower(), "muted": c["soft"].lower(),
                    "rule": "rgb(%s / %s)" % (ink, alpha)})
    return tuple(out)


def _phone_restyle(*_):
    """The accent into the Bento note type, for phones. On profile open, before a sync and on close, not on each pick:
    a notetype write is an undo step, and mid-review it would sit on top of the last answer. Writes only on a change."""
    starter = sys.modules.get(__name__.rsplit(".", 1)[0] + ".mods.bento_helper.starter")
    if starter and mw.col:
        try:
            starter.restyle(mw.col)
        except Exception as e:  # the pick is saved either way; the phone keeps its last colour
            print("sumi phone accent:", e)


for _hook in ("profile_did_open", "sync_will_start", "profile_will_close"):
    if hasattr(gui_hooks, _hook):
        getattr(gui_hooks, _hook).append(_phone_restyle)


def _restyle():
    """A new colour pick, applied to the open pages without a redraw. Browse and Add pick it up when they next open."""
    js = ("(function(t){var s=document.getElementById('bento-look');if(!s){s=document.createElement('style');"
          "s.id='bento-look';document.head.appendChild(s)}s.textContent=t})(" + _json(_page_css()) + ")")
    for w in (getattr(mw, n, None) for n in ("web", "toolbarWeb", "bottomWeb")):
        try:
            w.eval(js)
            w.page().setBackgroundColor(_paper())
        except Exception:
            pass  # a bar that isn't there can't break the save


def _flip_theme(to):
    """Switch light/dark behind a snapshot of the window, then fade the snapshot away: a cross-fade, not a flash."""
    from aqt.qt import QEasingCurve, QGraphicsOpacityEffect, QLabel
    shot = QLabel(mw)
    shot.setPixmap(mw.grab())
    shot.setGeometry(mw.rect())
    shot.show()
    shot.raise_()
    mw.set_theme(to)
    fx = QGraphicsOpacityEffect(shot)
    fx.setOpacity(1.0)  # Qt starts this effect at 0.7, which let the half-redrawn page show through as a flash
    shot.setGraphicsEffect(fx)
    fade = QPropertyAnimation(fx, b"opacity", shot)
    fade.setDuration(450)
    fade.setStartValue(1.0)
    fade.setEndValue(0.0)
    fade.setEasingCurve(QEasingCurve.Type.InOutQuad)
    fade.finished.connect(shot.deleteLater)
    # ponytail: fixed wait for the pages to restyle (a theme switch sends no load signal); raise it if a slow machine flashes mid-fade
    mw.progress.single_shot(250, fade.start)


def on_theme():
    """Any theme change (Bento's Settings, Anki's Preferences, Windows when following the system). On the card screen
    the top bar wears a copy of the page's background, taken when the review started: copy it again once the page has
    its new colours, or the bar stays dark on a light page (or light on a dark one)."""
    bar = getattr(mw.toolbarWeb, "update_background_image", None)
    if bar and mw.state == "review":
        mw.progress.single_shot(400, bar)
    try:  # open Browse, Add and Edit windows take the new mode's colours too
        from aqt import dialogs
        look = _json(palette.editor_css(*_look(), theme_manager.night_mode))
        for name in ("Browser", "AddCards", "EditCurrent"):
            w = dialogs._dialogs.get(name, [None, None])[1]
            if not w:
                continue
            if name == "Browser":
                w.setStyleSheet(_qss(QSS))
                # the sidebar sets Anki's own sheet on this same change, after us: ours goes on after that
                mw.progress.single_shot(0, lambda w=w: w.sidebar.setStyleSheet(w.sidebar.styleSheet() + _qss(TREE_QSS)), requires_collection=False)
                # rows come from Anki's cache: marked stale, the redraw fetches them again and on_row tones them for the new mode
                if hasattr(w.table._model, "mark_cache_stale"):
                    w.table._model.mark_cache_stale()
                getattr(w.table, "redraw_cells", w.table._view.viewport().update)()
                _switches(w)
            elif name == "AddCards":
                w.setStyleSheet(_qss(ADD_QSS))
            ed = getattr(w, "editor", None)
            if ed and ed.web:  # the editor's colours went in once, when it loaded (on_content)
                ed.web.eval("(s=>{if(s)s.textContent=%s})(document.getElementById('bento-look'))" % look)
    except Exception as e:
        print("sumi windows theme:", e)


_open = []  # set when Settings is clicked away from the deck list
_on = set()  # the sheets open now: "settings", "kanji"


def _settings():
    """The toolbar's Settings link: open or shut the sheet on the deck list, or go there with it open."""
    if mw.state == "deckBrowser":
        mw.web.eval("window.bentoSettings&&bentoSettings()")
    else:
        _open.append(1)
        mw.moveToState("deckBrowser")


_stats_open = []  # set when Stats is clicked away from the deck list
_anki_stats = mw.onStats


def _stats():
    """The Stats tab (and T): Bento's own stats view over the deck list, not Anki's window. Shift still opens Anki's."""
    from aqt.utils import KeyboardModifiersPressed
    if KeyboardModifiersPressed().shift:
        return _anki_stats()
    if mw.state == "deckBrowser":
        mw.web.eval("window.sumiOpenStats&&sumiOpenStats()")
    else:
        _stats_open.append(1)
        mw.moveToState("deckBrowser")


mw.onStats = _stats


def on_links(links, toolbar):
    links.append(toolbar.create_link("bento:settings", t("Settings"), _settings, tip=t("Bento’s settings"), id="settings"))


def _has_settings(key, root):
    """A config.json, or a settings window of its own (Study Stats has only the window)."""
    if modlist.has_config(key, root):
        return True
    try:
        mgr = mw.addonManager
        return bool(mgr.configAction(mgr.addonFromModule(f"{ADDON}.mods.{key}")))
    except Exception:
        return False


def _sheet(on, who="settings"):
    """A sheet opened or shut (who: "settings" or "kanji"; None shuts them all). The deck list's bottom bar goes quiet
    while any is open, and the toolbar dash moves to Settings only for Settings: the Kanji Grid isn't Settings."""
    if who is None:
        _on.clear()
    elif on:
        _on.add(who)
    else:
        _on.discard(who)
    quiet = "document.documentElement.toggleAttribute('data-quiet',%s)" % _json(bool(_on))  # both bars dim with the page
    for w, js in ((mw.toolbar.web, "document.documentElement.dataset.state=%s;" % _json("settings" if "settings" in _on else _key(mw.state)) + quiet),
                  (mw.bottomWeb, quiet)):
        try:
            w.eval(js)
        except Exception:
            pass


_kcache = kanji.Cache()


def _kanji(arg):
    """Answer a bento:kanji:<arg> message: decks | on | off | browse:<did>:<char> | <did>."""
    if arg in ("on", "off"):
        _sheet(arg == "on", "kanji")
        return None
    if arg == "decks":
        return kanji.decks(mw.col.db, [(g[1][0], g[0], g[1]) for g in _groups()])
    if arg.startswith("browse:"):
        _, did, char = (arg.split(":", 2) + ["", ""])[:3]
        if did.isdigit() and len(char) == 1 and mw.col.decks.get(int(did), default=False):
            aqt.dialogs.open("Browser", mw).search_for(kanji.search_for(mw.col.decks.name(int(did)), char))
        return None
    if not arg.isdigit() or not mw.col.decks.get(int(arg), default=False):
        return None
    did = int(arg)
    ja = _ja_known()
    key = (mw.col.mod, mw.col.db.scalar("select max(id) from revlog") or 0, len(ja), kanji._mature())  # ja: the scan may finish later
    dids = list(mw.col.decks.deck_and_child_ids(did))
    leech = mw.col.decks.config_dict_for_deck_id(did).get("lapse", {}).get("leechFails", kanji.LEECH)  # none: a filtered deck
    return _kcache.get(did, key, lambda: kanji.payload(mw.col.db, dids, mw.col.decks.name(did), leech, ja))


def _ja_known():
    """Kanji known from Japanese cards (Bento Helper's scan for smart furigana), for the Hanzi Grid's tint. Only a
    finished scan: "" until then, rather than holding the sheet up."""
    helper = sys.modules.get(__name__.rsplit(".", 1)[0] + ".mods.bento_helper")
    try:
        return "".join(helper.kanji.known_kanji(mw.col)) if helper and helper.kanji.fresh(mw.col) else ""
    except Exception:
        return ""


def on_js(handled, msg, ctx):
    if msg.startswith("bento:kanji:") and type(ctx).__name__ in ("Overview", "DeckBrowser"):
        try:
            return True, _kanji(msg[12:])
        except Exception as e:  # the sheet gets None and shows its empty state
            print("bento kanji:", e)
            return True, None
    if msg == "bento:sync" and type(ctx).__name__ in ("Overview", "DeckBrowser"):  # the deck page's "Last synced 9 h ago" button: Anki's own sync; never from a card
        mw.on_sync_button_clicked()
        return True, None
    if msg == "bento:deckpage" and type(ctx).__name__ == "Overview":  # Done for today's Deck page button
        global _page_for
        _page_for = mw.col.decks.get_current_id()
        mw.overview.refresh()
        return True, None
    if msg.startswith("bento:nextdeck:") and type(ctx).__name__ == "Overview":  # Done for today's Next deck: straight into its cards
        did = msg[15:]
        if did.isdigit() and mw.col.decks.get(int(did), default=False):
            mw.col.decks.set_current(int(did))
            mw.col.startTimebox()
            mw.moveToState("review")
        return True, None
    if msg == "bento:back":  # a card goes back to its deck page, the deck page to the deck list
        mw.moveToState("overview" if mw.state == "review" else "deckBrowser")
        return True, None
    if msg.startswith("bento:icon:") and type(ctx).__name__ == "DeckBrowser":  # bento:icon:<did>:<key>, an empty key clears it
        pick = icons.parse(msg)
        if pick and mw.col.decks.get(int(pick[0]), default=False):
            c = _bento()
            c["icons"] = icons.apply(c.get("icons"), *pick)
            mw.addonManager.writeConfig(ADDON, c)
        return True, None
    if msg.startswith("bento:set:"):
        if type(ctx).__name__ != "DeckBrowser":  # Settings lives there. A card, or a deck page's description (HTML from whoever made the deck), can't change settings
            return True, None
        try:
            d = json.loads(msg[10:])
        except ValueError:
            return True, None
        if not isinstance(d, dict):
            return True, None
        try:
            _set(d)
        except Exception as e:  # say so, and still answer: an unanswered save left Settings dropping every later pick
            print("bento settings:", e)
            tooltip(t("Bento couldn’t save that setting."))
        return True, palette.shown(*_look(), theme_manager.night_mode)  # the Settings picker shows the real fitted colour
    if msg.startswith("bento:modcfg:") and type(ctx).__name__ == "DeckBrowser":  # an add-on's own settings window
        name = dict((k, n) for k, _o, n in modlist.MODS).get(msg[13:])
        if name and msg[13:] != "bento_helper":
            # after the callback returns: the settings window is modal and would freeze the page that asked for it
            mw.progress.single_shot(0, lambda: sys.modules[ADDON].settings(msg[13:], name))
        return True, None
    if msg.startswith("bento:pref:") and type(ctx).__name__ in ("DeckBrowser", "Overview"):  # the chart's picks (ridge.prefs checks them)
        try:
            d = json.loads(msg[11:])
        except ValueError:
            return True, None
        c = _bento()
        merged = ridge.prefs(c.get("prefs"), d)
        if merged != c.get("prefs"):
            c["prefs"] = merged
            mw.addonManager.writeConfig(ADDON, c)
        return True, None
    if msg in ("bento:settings:on", "bento:settings:off") and type(ctx).__name__ == "DeckBrowser":
        _sheet(msg.endswith("on"))
        return True, None
    # sumi:stats:full opens the view; sumi:stats:<i> is its deck picker (-1 = all decks, else an index into _seen)
    if type(ctx).__name__ != "DeckBrowser":
        return handled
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


# the add-on's own user_files: Anki keeps that folder through updates
_STS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "user_files", "study_stats.json")


def _later(fn):
    """Study Stats' deck page table, built in the background and dropped into a slot (it read every review on the main thread)."""
    # "collection|deck id" -> last table, so a visit draws it at once and only the numbers refresh. Kept on disk: with
    # only memory, the first deck page after every start drew an empty slot that filled a moment later and pushed
    # everything under it down a row
    try:
        with open(_STS_FILE, encoding="utf-8") as f:
            cache = json.load(f)
        cache = cache if isinstance(cache, dict) else {}
    except (OSError, ValueError):
        cache = {}

    def run(overview, content):
        did = mw.col.decks.current()["id"]
        key = f"{mw.col.path}|{did}"
        content.table += cache.get(key) or '<div id="sts-slot"></div>'

        def build(_col):
            box = _Box()
            fn(overview, box)
            return box.table

        def show(html):
            # the profile closed, or you've moved on: a table built off this page may be for no deck, so don't keep it
            if not html or not mw.col or mw.state != "overview" or mw.col.decks.current()["id"] != did:
                return
            if cache.get(key) != html:
                cache[key] = html
                try:
                    os.makedirs(os.path.dirname(_STS_FILE), exist_ok=True)
                    with open(_STS_FILE, "w", encoding="utf-8") as f:
                        json.dump(cache, f, ensure_ascii=False)
                except OSError as e:  # only a cache: the table still fills in
                    print("sumi study stats cache:", e)
            # first visit fills the slot; a repeat visit swaps just the table (the block's wrapper is already there)
            overview.web.eval(f"""(h=>{{const s=document.getElementById('sts-slot');if(s){{s.outerHTML=h;return}}
                const t=document.createElement('template');t.innerHTML=h;const n=t.content.getElementById('sts-table');
                n&&document.getElementById('sts-table')?.replaceWith(n)}})({_json(html)})""")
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

_set_deck = getattr(DeckBrowser, "set_current_deck", None)


def _open_deck(self, deck_id):
    """A deck clicked in the list: with cards waiting it opens on its first card (its deck page is Back, or Esc, from
    there); with nothing waiting, on its deck page as before."""
    try:
        mw.col.decks.set_current(deck_id)
        if sum(mw.col.sched.counts()):
            mw.col.startTimebox()
            mw.moveToState("review")
            return
    except Exception as e:  # any doubt: Anki's own way, the deck page
        print("sumi open deck:", e)
    _set_deck(self, deck_id)


if _set_deck:
    DeckBrowser.set_current_deck = _open_deck
_study_stats()


# ---- the Browse window ----
# Qt widgets, not a web page, so sumi.css can't reach it: a Qt stylesheet in the same ink, plus soft row tints
# and a Shortcuts group in the sidebar. Looks only; nothing is written to the collection.

def _font():
    path = os.path.join(os.path.dirname(__file__), "fonts", "Murecho.woff2")
    fams = QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(path))
    return fams[0] if fams else ("Hiragino Sans" if sys.platform == "darwin" else "Yu Gothic UI")  # a Mac has no Yu Gothic UI


FONT = _font()


def _han():
    """"ja" or "zh", from the languages picked in Bento Helper's setup."""
    helper = sys.modules.get(__name__.rsplit(".", 1)[0] + ".mods.bento_helper")
    try:
        return palette.han_lang(helper.deck_langs(mw.col).values() if helper and mw.col else ())
    except Exception:
        return "ja"


# Qt windows (Browse, Add) draw kanji with Windows' regional pick, Chinese forms on an English Windows without
# Yu Gothic. Japanese fonts first instead, unless the user learns Chinese only; older Qt (before 6.8) has no such
# setting and keeps its own pick. ponytail: set when a profile opens, so a language picked in setup counts from the next one
def _han_fonts(*_):
    if hasattr(QFontDatabase, "setApplicationFallbackFontFamilies"):
        from aqt.qt import QChar
        QFontDatabase.setApplicationFallbackFontFamilies(QChar.Script.Script_Han, palette.han_fallback(FONT, _han()))


gui_hooks.profile_did_open.append(_han_fonts)


def _picked(dids):
    """The Kanji Grid's language from Bento Helper's setup (the top deck's), or None to guess from the notes."""
    helper = sys.modules.get(__name__.rsplit(".", 1)[0] + ".mods.bento_helper")
    try:
        top = min(dids, key=lambda d: len(mw.col.decks.name(d)))  # the deck itself, not its lowest id: a moved deck keeps its old id
        return {"Japanese": "ja", "Chinese": "zh"}.get(helper.deck_lang(mw.col, top)) if helper and dids else None
    except Exception:
        return None


kanji.picked = _picked
# sumi.css colours; the see-through ones mixed onto the page colour by hand, since Qt can't blend like CSS
QSS = """
QMainWindow, #centralwidget, QSplitter, QSplitter::handle { background: $page; }
QWidget { font-family: "$font"; color: $ink; }
QTableView { background: $page; alternate-background-color: $line; color: $ink; border: none; gridline-color: $line; outline: 0;
  selection-background-color: $sel; selection-color: $ink; }
QHeaderView, QHeaderView::section { background: $bg; color: $soft; border: none; }
QHeaderView::section { border-bottom: 1px solid $hair; border-right: 1px solid $line; padding: 6px 8px; }
QLineEdit, QComboBox { background: $bg; color: $ink; border: 1px solid $hair; border-radius: 6px; padding: 4px 8px; }
QLineEdit:focus, QComboBox:focus { border-color: $acc; outline: 0; }
QComboBox QLineEdit { border: none; padding: 0; background: transparent; }
QComboBox::drop-down { border: none; width: 22px; background: transparent; }
QComboBox::down-arrow { image: none; width: 0; height: 0; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 5px solid $soft; }
QComboBox QAbstractItemView { background: $page; color: $ink; border: 1px solid $hair; selection-background-color: $sel; selection-color: $ink; outline: 0; }
QMenuBar { background: $bg; color: $soft; }
QMenuBar::item { background: transparent; padding: 4px 10px; }
QMenuBar::item:selected { background: $line; color: $ink; }
QMenu { background: $page; border: 1px solid $hair; padding: 4px; }
QMenu::item { padding: 5px 24px 5px 20px; border-radius: 4px; }
QMenu::item:selected { background: $sel; }
QMenu::separator { height: 1px; background: $hair; margin: 4px 8px; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 0; }
QScrollBar::handle { background: $hair; border-radius: 4px; min-height: 30px; min-width: 30px; }
QScrollBar::handle:hover { background: $hover; }
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page { background: none; height: 0; width: 0; }
QDialog { background: $page; }
QDialog QListView, QDialog QListWidget, QDialog QTreeView, QDialog QTextEdit, QDialog QPlainTextEdit, QDialog QSpinBox {
  background: $bg; color: $ink; border: 1px solid $hair; selection-background-color: $sel; selection-color: $ink; }
QDialog QPushButton { background: $bg; color: $ink; border: 1px solid $hair; border-radius: 6px; padding: 5px 12px; }
QDialog QPushButton:hover { border-color: $soft; }
QDialog QPushButton:focus, QDialog QPushButton:default { border-color: $acc; outline: 0; }
QDialog QPushButton:disabled { color: $soft; }
QDialog QLabel, QDialog QCheckBox, QDialog QRadioButton, QDialog QGroupBox { color: $ink; background: transparent; }
"""
# Browse is dark in both modes, and Qt hands a window's sheet down to its dialogs (Change Deck, Find and Replace):
# the QDialog rules give them the same dark page, or the light ink sits on Qt's white


def _qt():
    """The Qt windows' colours, light or dark as Anki is now."""
    return palette.qt_colours(*_look(), theme_manager.night_mode)


def _qss(sheet):
    """A Qt sheet filled from the picked theme, read each time a window opens."""
    return string.Template(sheet).substitute(_qt(), font=palette.qt_font(_bento().get("font"), FONT))


# the sidebar sets its own QTreeView sheet, so ours goes on the end of it
TREE_QSS = """
QTreeView { background: $bg; color: $soft; border: none; outline: 0; }
QTreeView::item:hover { background: $tree; color: $ink; }
QTreeView::item:selected { background: $sel; color: $ink; }
"""
_tints = {}  # deck id -> "grammar" or "particle", for Grammar and Particles subdecks (and theirs)


def _esc(name):
    """A deck name for an Anki search: its own quotes, backslashes, * _ and : match as themselves (like kanji.search_for)."""
    return "".join("\\" + c if c in '\\"*_:' else c for c in name)


def _subs():
    """(kind, subdeck name) from the helper's settings, e.g. ("grammar", "Grammar")."""
    helper = sys.modules.get(__name__.rsplit(".", 1)[0] + ".mods.bento_helper")
    cfg = helper.cfg() if helper else {}
    out = []
    for kind, default in (("grammar", "Grammar"), ("particle", "Particles")):
        parts = [p.strip() for p in str(cfg.get(kind + "_name", default)).split("::") if p.strip()]
        out.append((kind, "::".join(parts) or default))
    return out


def _load_tints(*_):
    _tints.clear()
    subs = _subs()
    for d in mw.col.decks.all_names_and_ids():
        rest = d.name.split("::", 1)[1] if "::" in d.name else ""
        for kind, name in subs:
            if rest == name or rest.startswith(name + "::"):
                _tints[d.id] = kind


def _switches(browser):
    try:  # the Cards / Notes switch: Anki paints it as a blue pill; a grey from the page and 6px corners instead.
        from aqt.switch import Switch  # "main", not the paler "hair": Anki writes the word in the page colour (white in light)
        c = _qt()
        for sw in browser.findChildren(Switch):
            sw._left_color = sw._right_color = {"light": c["main"], "dark": c["main"]}
            sw._path_radius = min(getattr(sw, "_path_radius", 6), 6)
            sw.update()
    except Exception as e:
        print("sumi browse switch:", e)


def on_browse(browser):
    browser.setStyleSheet(_qss(QSS))
    _switches(browser)
    if not (mw.pm.profile or {}).get("editorGeom"):  # first open: Anki's 766x532 cut the columns; a laptop-sized window
        try:
            a = browser.screen().availableGeometry()
            browser.resize(min(1280, int(a.width() * .9)), min(820, int(a.height() * .9)))
        except Exception as e:
            print("sumi browse size:", e)
    try:
        browser.sidebar.setStyleSheet(browser.sidebar.styleSheet() + _qss(TREE_QSS))
        browser.table._view.verticalHeader().setDefaultSectionSize(28)
    except AttributeError as e:  # Anki moved something: the window still opens, just less styled
        print("sumi browse:", e)
    _load_tints()


# ---- the Add window ----
# The fields are a web page (editor.css). Around them is Qt: Type and Deck pickers, and Help/History/Close/Add.
ADD_QSS = """
QDialog, QMainWindow, #centralwidget { background: $page; }
QWidget { font-family: "$font"; color: $ink; }
QLabel { color: $soft; }
QPushButton { background: $bg; color: $ink; border: 1px solid $hair; border-radius: 6px; padding: 5px 12px; }
QPushButton:hover { border-color: $soft; }
QPushButton:focus { border-color: $acc; outline: 0; }
QDialogButtonBox QPushButton { background: transparent; color: $soft; padding: 5px 12px; min-width: 56px; }
QDialogButtonBox QPushButton:hover { color: $ink; border-color: $soft; }
QDialogButtonBox QPushButton#sumiMain { color: $ink; border-color: $main; }
"""


def on_add(addcards):
    addcards.setStyleSheet(_qss(ADD_QSS))
    # Shift+Add on 26.11+ opens the new Add window: no addButton, and its editor may have no web view
    box = getattr(getattr(addcards, "form", None), "buttonBox", None)
    for b in box.buttons() if box else ():
        # capitals written out, and a whole-pixel spacing: 12% of 11px (1.32px) rounded into gaps, CLO SE and HISTO RIA.
        b.setText(b.text().replace("&", "").upper())  # no "&" Alt letter either (Esc and Ctrl+Enter stay)
        f = QFont(b.font())  # Qt sheets can't do capitals or letter-spacing
        f.setPixelSize(11)
        f.setWeight(QFont.Weight.Medium)
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1)
        b.setFont(f)
    add = getattr(addcards, "addButton", None)
    if add:
        add.setObjectName("sumiMain")
        add.style().polish(add)
    # a new window's web view paints black for a beat while Windows sizes it: keep the window see-through until the
    # fields have painted, then fade in (like _arrive). The 1.5s timer shows it even if that never comes
    web = getattr(getattr(addcards, "editor", None), "web", None)
    if _bento().get("motion") != "reduced" and web:
        done = []

        def fade():
            if done:
                return
            done.append(1)
            addcards._sumi_fade = a = QPropertyAnimation(addcards, b"windowOpacity", addcards)
            a.setDuration(180)
            a.setEndValue(1.0)
            a.start()
        web.loadFinished.connect(lambda ok: QTimer.singleShot(60, fade))
        QTimer.singleShot(1500, fade)
        addcards.setWindowOpacity(0.0)  # only once the fade is sure to come


def on_row(item, is_note, row, _columns):
    # flags, marked, suspended and buried keep their own colour, toned into the page so the pale ink still reads:
    # the half for Anki's mode, toned into our page (Browse follows light and dark)
    half = "dark" if theme_manager.night_mode else "light"
    if isinstance(row.color, dict) and half in row.color:
        c = row.color[half]
        try:
            c = palette.mix(c, _qt()["page"], .35)
        except (ValueError, TypeError):
            pass  # not #rrggbb: the half as Anki gives it
        row.color = {"light": c, "dark": c}
    elif not row.color and _tints:
        did = mw.col.db.scalar("select coalesce(nullif(odid, 0), did) from cards where "
                               + ("nid" if is_note else "id") + " = ? limit 1", item)
        kind = _tints.get(did)
        if kind:  # a faint wash of the picked palette: the accent for grammar, the soft ink for particles
            q = _qt()
            c = palette.mix(q["acc"] if kind == "grammar" else q["soft"], q["page"], .1)
            row.color = {"light": c, "dark": c}


def on_tree(handled, root, stage, _browser):
    if stage in (SidebarStage.FLAGS, SidebarStage.CARD_STATE, SidebarStage.NOTETYPES) and _bento().get("browse") != "full":
        return True  # "handled": Anki skips building these groups (Settings > Look > Browse sidebar: Full keeps them)
    # a Shortcuts group just above Today
    if stage != SidebarStage.TODAY:
        return handled
    group = SidebarItem(t("Shortcuts"), "icons:heart-outline.svg", expanded=True)
    for _kind, name in _subs():
        group.add_child(SidebarItem(name.split("::")[-1], "icons:book-outline.svg", search_node=SearchNode(parsable_text=f'"deck:*::{_esc(name)}"')))  # the leading * stays a wildcard
    group.add_child(SidebarItem(t("Added this week"), "icons:clock-outline.svg", search_node=SearchNode(added_in_days=7)))
    root.add_child(group)
    return handled

# before a page paints, Anki fills each webview with its own grey, so a starting Anki flashed grey then black before
# the deck list. Fill them with Bento's paper instead (sumi.css --page), including the three already made
def _paper(self=None, night_mode=None):
    return QColor(palette.paper(_look()[0], theme_manager.night_mode if night_mode is None else night_mode))


AnkiWebView.get_window_bg_color = _paper
for _w in (getattr(mw, n, None) for n in ("web", "toolbarWeb", "bottomWeb")):
    if _w:
        _w.page().setBackgroundColor(_paper())


# the webviews still flash a black band while Windows sizes the new window, so keep the window see-through
# until the main webview has painted once, then fade it in. The 3s timer shows it even if that never comes
def _arrive():
    if mw.windowOpacity() < 1 and not getattr(mw, "_sumi_fade", None):
        mw._sumi_fade = a = QPropertyAnimation(mw, b"windowOpacity", mw)
        a.setDuration(220)
        a.setEndValue(1.0)
        a.start()


if not mw.isVisible():
    mw.setWindowOpacity(0.0)
    mw.web.loadFinished.connect(lambda ok: QTimer.singleShot(150, _arrive))
    QTimer.singleShot(3000, _arrive)

gui_hooks.webview_will_set_content.append(on_content)
gui_hooks.webview_did_inject_style_into_page.append(on_style)
gui_hooks.deck_browser_will_render_content.append(on_decks)
gui_hooks.overview_will_render_content.append(on_overview)
gui_hooks.sync_did_finish.append(_synced)
gui_hooks.sync_did_finish.append(ridge.forget)  # reviews synced in can be older than the newest before today
gui_hooks.state_did_change.append(on_state)
gui_hooks.webview_did_receive_js_message.append(on_js)
gui_hooks.top_toolbar_did_init_links.append(on_links)
if hasattr(gui_hooks, "theme_did_change"):
    gui_hooks.theme_did_change.append(on_theme)

# A finished deck shows Done for today, and Anki gave no way back to its deck page (stats, progress) until tomorrow.
# Its Deck page button asks for the page: that deck draws as unfinished until you leave it.
_page_for = None
_render_page = Overview._renderPage


def _overview_page(self):
    s = self.mw.col.sched
    if _page_for is None or _page_for != self.mw.col.decks.get_current_id() or "_is_finished" in vars(s):
        return _render_page(self)
    s._is_finished = lambda: False
    try:
        return _render_page(self)
    finally:
        del s._is_finished


Overview._renderPage = _overview_page

# ---- extras few people use ----
# deck screen bottom bar: no Get Shared or Import File (File > Import still works), except while the profile has no
# cards: then they're the quickest way to fill the first deck
_draw_buttons = DeckBrowser._drawButtons


def _buttons(self):
    try:
        empty = not self.mw.col.card_count()
    except Exception:
        empty = False
    links = type(self).drawLinks  # read now: another add-on may have added its own button since
    self.drawLinks = links if empty else [l for l in links if l[1] not in ("shared", "import")]
    return _draw_buttons(self)


DeckBrowser._drawButtons = _buttons
_study_init = studydeck.StudyDeck.__init__


def _no_occlusion(self, *args, **kw):
    # the Add window's note type picker skips Image Occlusion (Tools > Manage Note Types still has it)
    names = kw.get("names")
    if kw.get("geomKey") == "selectModel" and names:
        io = {m["name"] for m in mw.col.models.all() if m.get("originalStockKind") == IO_KIND}
        kw["names"] = lambda: [n for n in names() if n not in io]
    _study_init(self, *args, **kw)


studydeck.StudyDeck.__init__ = _no_occlusion
gui_hooks.browser_will_show.append(on_browse)
gui_hooks.browser_will_search.append(_load_tints)  # picks up renamed or new subdecks
gui_hooks.browser_did_fetch_row.append(on_row)
gui_hooks.browser_will_build_tree.append(on_tree)
gui_hooks.add_cards_did_init.append(on_add)
