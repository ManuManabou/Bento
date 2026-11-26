# Subdeck routing — design (short)

**Why:** Manu wants new cards for beginner stuff (particles) and grammar to land in their own subdecks, so they can be studied or ignored as a group. Particles are what you learn first, so routing them is opt-in.

**Goals**
- New card on a particle goes to `<top deck>::Particles` when that setting is on (default **off**).
- Grammar items in the popup get a **New card** button. Those cards go to `<top deck>::Grammar` when that setting is on (default **on**); off means the card's own deck.
- The subdeck is made by itself the first time it's needed.

**Non-goals:** picking a deck per card; routing ordinary words; moving existing cards.

**Anti-goals:** changing scheduling. A new subdeck copies the options preset of the deck the card would otherwise have gone to, never Anki's default preset.

## Approaches
| | Approach | Trade-off |
|---|---|---|
| A ✅ | Automatic routing with two toggles on the deck screen | No extra clicks per card; one place to set it |
| B | Ask which deck each time | Flexible, but a click on every card |
| C | Raw JSON add-on config only | No UI to build, but Manu would have to edit JSON |

Manu picked A.

## Design
- **Settings:** `addon/config.json` — `particle_sub` (false), `particle_name` ("Particles"), `grammar_sub` (true), `grammar_name` ("Grammar"). Shown under the tiles on the deck-screen panel as two checkboxes with editable names. Changes save on change via `ah:cfg:`.
- **Target deck:** always hangs off the top-level deck (`日本語一般で::Particles`, never `…::Particles::Particles`). Names are trimmed; blank falls back to the default; `::` inside a name is allowed (nested).
- **Particles:** detected from Jisho `parts_of_speech` containing "Particle". Button reads "New card → Particles" when routed.
- **Grammar card:** Front = the sentence with the matched grammar text bolded. Back = `～せいで ＝ because of (blame)` plus the old Back's media lines. Same note type, Audio/Screenshot copied, tag `anki-helper`.
- **Edge cases:** if the target name is a filtered deck, use the card's own deck.

**Left to the builder:** where the pure name helper lives; how the matched text is carried to the button.
