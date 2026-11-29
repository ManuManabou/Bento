# Deck list: sections menu and Momentum back (29/11/2026)

**Intent.** The Momentum section vanished in the hairline build (d12c49c). Manu wants it back, and wants every stats section on the deck list to be switchable, with a plain line saying what each one is.

**Approaches.** Mockups in `anki-mockup/toggles/`.
- A: a header line on each section with `?` and hide. Clear, but adds three more control rows to a page we just calmed down.
- B: one menu off the controls row. One icon, nothing new on the page. **Manu picked B.**

**Design.**
- The eye icon in the controls row becomes a sliders icon (my call: an eye reads as "hide", sliders read as "choose what's shown").
- The icon opens a small panel with three sections: Chart, Stats row, Momentum. Each has one line of explanation and a Shown/Hidden button (accent border when shown).
- The panel ends with "Hide all stats", which keeps the old behaviour (one "Show stats" button left).
- A press outside the panel, or Escape, closes it.
- Choices are kept in `sumi:sections`. Everything defaults to shown, Momentum included (my call: Manu asked where it went).
- Hiding the chart also hides the view and range buttons; the sliders and All stats icons stay.
- Momentum: the dial, four rows and the nudge, as before d12c49c, under a plain "Momentum" caption with the one-line summary. It reads from the full history, not the picked range. Clicking the dial shows the Momentum chart.

**Not touching.** The deck overview's mini chart, the All stats page.
