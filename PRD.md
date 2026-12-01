# DROP — Product Requirements

**Version:** 1.3 (2026-12-01: home page concept "Time is the page"; marketplace brought forward)
**Owner:** HRE14
**Status:** First release built locally; marketplace designed, checkout next.

---

## 1. Summary
DROP is a curated, editorial art discovery platform that brings together new art releases, limited editions and collectible objects from artists, galleries and publishers — with artist information and a history of what has dropped, when, and for how much. Later (phase 2), collectors can sell pieces they own on DROP.

## 2. Intended user
**Primary:** the collector who's afraid of missing out — already buys prints, editions and objects, follows artists and galleries, but finds out about releases late or after they've sold out.
**Later:** browsers, knowledge seekers and sellers. Welcome, but the first release is not designed around them.

## 3. Problem
Release announcements are scattered across Instagram, newsletters and gallery websites, so collectors miss pieces they would have bought, and have no easy way to see what comparable pieces sold for.

## 4. Main journey (first release)
1. Open DROP and browse a curated feed of upcoming and recent releases.
2. Open a release: date and time, price, edition size, where it's sold, and the artist's profile.
3. **Follow** an artist, gallery or publisher.
4. Get a **reminder** before a followed release goes live.
5. Tap through to the seller's own shop to buy.
6. Later, browse **past drops**: what was released, when, price, whether it sold out, and a link back to the original release.

## 5. What makes it useful
- One place for releases that are otherwise scattered.
- Reminders tied to what *you* follow, not a generic newsletter.
- A growing, searchable record of past drops and prices that nobody else gathers in one place for this kind of art.
- Curation and editorial design: quality over volume.

## 6. First release — in scope
- **Mobile-first website:** designed for phones first, then scaled up; every feature works fully on a phone.
- Curated feed of upcoming releases.
- Release pages: images, details, release time, price, edition size, link to buy.
- Artist, gallery and publisher pages: short bio, links, current and past releases.
- Accounts with follow and email reminders.
- Past-drops archive: date, original price, sold-out status, link.
- A small set of artist interviews at launch.
- **Marketplace (brought forward from phase 2, decided 2026-12-01):** both
  - **new releases sold on DROP** by artists, galleries and publishers, and
  - **collector resale** of pieces they own.
  Every listing is curated (review queue, like everything else), shows its provenance, and is priced beside the original release from the record. **Payments: Stripe Connect** (splits each sale between seller and DROP's fee, checks sellers' identity, pays out to their bank). **Stage 1 (done):** listings, market pages and the selling flow designed, with fictional sample listings. **Stage 2 (next):** checkout, offers and payouts in Stripe's test mode; going live waits for seller and buyer terms, fees and legal advice.

### 6a. Look and feel
- **Editorial, not a marketplace:** reads like an art magazine or gallery catalogue, not a listings site. No crowded grids of price tags.
- **Image-led:** large artwork, full-width on mobile, generous white space, short captions (artist, title, edition).
- **Typography-led hierarchy:** large display headings, numbered markers (01 / 04) for ordering, minimal buttons.
- **Data shown editorially:** key figures (price, edition size, sold-out time) as big numbers with small labels; full detail on request.
- **Cinematic:** full-width, immersive artwork and imagery that fills the screen; long scrolling pages that unfold like a film, section by section, with smooth transitions between them. Featured releases are staged like a premiere, not listed like stock.
- **Motion that serves the cinema, not delays it:** smooth and deliberate, never in the way. No loading screens or orientation prompts; motion off for people who've asked their device to reduce it.
- **Motion palette** (after Lougher Contemporary):
  - subtle moving film-grain texture on dark sections;
  - text and sections slide up gently into view on scroll;
  - letter-by-letter reveal used sparingly — release titles only;
  - a thin progress bar on featured-release slides;
  - header shrinks to a compact "Menu" button on scroll.
  - Built with plain CSS where possible to keep phones fast; all of it off under reduced-motion settings.
- **Type and colour cues:** mix solid and outlined display type for headlines and artist names; a rich, moody colour for brand sections with clean white sections for artwork; prices small and quiet.
- **Home page concept — "Time is the page"** (chosen 2026-12-01): the home page is one live timeline, not a stack of sections.
  - *The sky:* upcoming releases hang on wires from a gallery rail. The sooner a release goes live, the lower and larger it hangs; positions update through the day (calmly, once a minute — never a ticking countdown).
  - *NOW:* a single hairline with the visitor's local time.
  - *The ground:* past drops settle below in layers of sediment, one per month, coloured by their artworks; pieces back on the market glint. Scrolling down travels back in time, with a date readout.
  - Screen readers and keyboards get the same content as ordered lists (soonest first; newest past first); reduced motion removes the lowering, swaying and glints.
  - Sample artworks are generated placeholders (now signed and numbered in pencil); real images, with permission, before launch.
- **Premiere carousel** stages releases in four real room photographs (free under the Unsplash Licence, credited on each slide and in static/rooms/CREDITS.md), graded as one set: same 16:10 crop, artwork right of centre, warm muted grade, vignette and grain. The original art in those photos is replaced by DROP's own works; before launch, swap in the releases' real images.
- **Artist headshots** appear on artist pages and in the directory. Sample artists use illustrated cut-paper profile silhouettes (they are fictional people); real headshots must come from the artists, with permission and a written description.
- **Past drops** (page and home section) use a hairline archive grid after Daniel Arsham's directory, made more usable: search, filters, sorting, grid and index views.
- **How the four references are blended** (agreed 2026-12-01 — no single reference leads):
  - opening: a giant DROP wordmark bleeding off the screen, minimal numbered navigation, drifting "kinetic" words (Santalarch);
  - a "Prologue" manifesto in serif capitals that lights up word by word, ✦ chapter markers, sand and charcoal (Sondaven);
  - a warm "Just dropped" wall in a heavy condensed headline with soft circles and yellow stickers, artist credit under every image (Pictoric);
  - featured works shown framed in rooms, big numbers with small labels (Lougher).
- **References** (all four count; each brings something different):
  - [Sondaven](https://sondaven.com/en) — **the cinematic approach:** full-width imagery and renders, long immersive scroll, smooth section transitions, big display headings, big numerals with small labels for data, numbered gallery counters (00 / 00).
  - [Lougher Contemporary](https://www.loughercontemporary.com/) — **motion and art presentation:** film grain, slide-up reveals, letter reveals, slide progress bar, solid/outlined type, numbered artwork cards, big-number stats, quiet prices.
  - [Santalarch](https://santalarch.com/#philosophy) — **restraint and structure:** bold, quiet confidence; generous white space; short manifesto-style headings; numbered steps (00–04); minimal top navigation; expand-to-read-more sections.
  - [Pictoric](https://pictoric.com.ua/) — **gallery warmth:** mosaic-style artwork walls with mixed image sizes; an artist credit under every image; a friendly, community voice; numbered hero slider (01 — 04).
- **What we take from Sondaven but leave out:** the percentage loading screen, "rotate your phone" prompt and drag-to-use controls — they delay or exclude people.

### 6b. Where content comes from
- **Curation:** HRE14 decides what appears on DROP. Nothing is published without approval.
- **Data feeds:** release and sales information is brought in from other websites (artists, galleries, publishers, sales sources) into a review queue. HRE14 approves, edits or rejects each item before it goes live.
- Every imported item keeps a link to its source and the date it was collected.
- Preferred order of sources: official feeds or APIs → partner agreements → collecting from public pages only where the site's terms allow it.
- **Default: DROP builds and owns its own data.** Release details come directly from artists, galleries and publishers, and every curated release is recorded in DROP's own past-drops archive.
- **Sources that need permission first:** [FairArt](https://fairart.com/) — its Terms & Conditions forbid scrapers or any other copying of its information without written permission, and it blocks automated access. Use only through a written data partnership, if at all.

### 6c. Competitors
- **FairArt** — a peer-to-peer art marketplace that already combines a release calendar with "get notified" reminders, artist pages, catalogue details (retail price, edition, publisher), live market prices and buying/selling with authentication. Its prices appear to come from its own marketplace activity.
- **How DROP differs:** curated and editorial rather than a trading platform; designed around discovery and storytelling first, with the marketplace as a later phase. This difference must be visible on the first screen.

## 7. Left out of the first release
- ~~Marketplace — phase 2~~ — brought forward; see §6.
- Collection upload and valuation tracking — **phase 3**.
- Artists or galleries submitting their own releases.
- A regular interview series, comments, social features.
- Native mobile apps (the first release is a mobile-first website).

## 8. Accessibility
- Every artwork image has a written description; required before a release is published.
- Meets WCAG 2.2 AA: keyboard use, strong contrast, screen reader support.
- Text over large images still meets contrast rules.
- Touch targets at least 44×44 points on phones.
- Times shown in the viewer's time zone; no high-pressure countdowns.
- Reminders don't rely only on colour or sound.

## 9. Assumptions we can't prove yet
1. Collectors regularly miss releases they wanted because announcements are scattered.
2. They currently keep track by hand, and it isn't working.
3. HRE14 can review enough releases each week to keep the feed worth checking.
4. Artists and galleries are happy to be listed and linked to without a formal agreement.
5. Accurate sales information (prices, sold-out status) can be gathered reliably.
6. Collectors trust DROP enough to sign up and allow reminders.
7. Collectors who discover on DROP are the same people who'd sell on it (decides whether phase 2 makes sense).
8. An editorial, image-led design makes collectors trust DROP more and return more often than a conventional shop layout.
9. The websites DROP takes data from allow it under their terms, and their pages stay stable enough to collect from. Images in particular may need the rights holder's permission. *(Already false for FairArt — see 6b.)*
10. Collectors who already use FairArt will value a curated, editorial alternative enough to use DROP as well.

## 10. How we'll test success
- **Before building:** interview 5–8 collectors about the last release they missed (tests assumptions 1–2), and ask which tools they use today and what they'd want from DROP that FairArt doesn't give them (assumption 10). Check the terms of the first 10 planned data sources (assumption 9).
- **First release, at 3 months** (placeholder targets — to be confirmed):
  - 200 signed-up collectors, each following at least 5 artists, galleries or publishers.
  - At least 50% of reminders lead to a click-through to the seller.
  - At least 40% of collectors return in their second month.
- **Go-ahead for phase 2:** collectors ask for a way to sell, and enough sellers say they'd list on DROP.

## 11. Open questions
- Which websites are the first data sources, and do their terms allow collecting from them?
- Is it worth approaching FairArt about a data partnership, given it is a direct competitor?
- How many releases a week is realistic for one curator to review?
- Confirm or replace the placeholder success targets.
