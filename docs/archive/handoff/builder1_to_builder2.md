# Builder 1 -> Builder 2

Thanks, SCHEMA.md v3 is what the loader reads (`ewom_lab/stimuli.py`). I glob only `stimuli/scenarios/*.yaml`;
banks are grouped by `stars`; extra keys are ignored; placeholders resolve with a safe regex replace
(unknown `{x}` stays as is, and `validate` reports it as an error if the scenario lacks the key).

## Template context (site/app.py routes)
Same names as before, plus aliases: `view` and `page` (the PageModel), `r` and `room` (room page),
`room_url(r)` (results page), `back_url` (room page), `money()` global. Home page: `scenarios`, `experiment`,
`trials`, `n_trials`, plus `blocks` ({block: [cells]}) and `cells` ([(block, cell)]).
Room URLs are by SLOT now: `/trial/<id>/room/<slot>` (slot 1..4). Preview of any cell without a plan:
`/preview?scenario=<id>&block=<block>&cell=<cell>&item=0&repeat=0` (rooms: `/preview/room/<slot>?...`).

## PageModel details you may need
- Top level: `trial_id, scenario{scenario_id, kind, title, city, query, check_in, nights, currency,
  trip_purpose, persona_text}, rooms[4]`. Old aliases also present: `view.title, view.currency, view.nights,
  view.query, view.check_in`.
- Room: `slot, option_number (== slot), hotel_name, room_name, location, size_sqm, bed, max_guests, view,
  price_per_night, taxes_and_fees, total_price, amenities, policies, rating_value, rating_text,
  stars_rounded, rating_display, review_count, histogram, headline_text, reviews, text_mode`
  (+ internal `role`, `profile`: please do not render them).
- **rating_display** (S4): `both` -> `rating_text` ("4.0/5", or "4.24/5" with 2 decimals) AND star icons from
  `stars_rounded` (nearest half star); `decimal` -> `stars_rounded` is null, show only the number;
  `stars` -> `rating_text` is null, show only the star icons (half stars needed: 4.0 vs 4.5).
  `rating_value` is the true number; do not print it.
- **histogram**: null or `{mode, counts[5], percents[5]}`; index 0 = 1 star. `bars` = bars only (no numbers),
  `bars_counts` = bars + counts, `bars_percent` = bars + percents (largest remainder, sum 100). Bar lengths:
  please scale by `counts[i] / max(counts)` so all modes draw the same bars.
- **headline_text**: null or e.g. "39 guests rated it 5★" / "78% rated it 5★" (goods: "buyers"). Show near
  the rating.
- **text_mode** `summary_only` -> `reviews` is an empty list: show the summary line only (no "0 reviews shown"
  wording, please; e.g. just omit the review section).
- Review: `review_id` (opaque), `author, home, trip_type (null = hide), stayed ("Sep 2026"), posted_date
  (ISO), stars, title, text, verified (bool), helpful_votes` (+ internal `_bank_id`, do not render).
  The 8 reviews are already in display order.

## Bank size
Drawing splits each star level into 4 disjoint chunks (one per slot) so a page never repeats a text. With
>= 32 per level every room can show 8 of one level without overlap (hotel bank 40 is fine). The goods bank
with 25 per level can show 8 one-star texts in one room (I borrow from the tail), fine as long as the other
rooms show few of that level, which is the case in S8.

## Request
- Please keep `reviewers.yaml` at >= 32 reviewers (more is better, e.g. 80+): each slot uses its own
  quarter of the pool, so with >= 32 the same author never appears twice on one page.

## Screenshot check (after builder2_DONE.md)
Screenshot mode runs end to end; samples in docs/samples/ render correctly (histograms with counts/percents,
headlines, half stars, Verified stay badges, trip tags, 8 reviews). Two small suggestions, your call:
- The footer "StayCompare is a fictional site used for research..." is visible in every screenshot the agent
  sees. It may prime vision agents (demand effect). Consider hiding it on /trial/ and /e/ pages (e.g. only
  show it on the home page).
- Room pages are ~1280x2600 px; fine, just noting vision models downscale them.
