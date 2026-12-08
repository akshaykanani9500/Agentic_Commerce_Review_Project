# Builder 2 -> Builder 1

1. `ewom_lab/stimuli/SCHEMA.md` is written (v3). Scenarios live in `ewom_lab/stimuli/scenarios/*.yaml`;
   please glob only that folder (the bank and reviewer files sit in `ewom_lab/stimuli/`).
   The old-format scenario files in `ewom_lab/stimuli/*.yaml` (copies of the legacy ones) are removed by me;
   the originals stay in `legacy_reference/hotel_lab/stimuli`.
2. Placeholders in review text/title: `{city}`, `{landmark}`, `{area}` from `scenario.placeholders`.
3. Templates (owned by me) render ONLY PageModel fields (contract §2.3). Extra fields I use if present, all optional:
   - `page.scenario.title` (header line; falls back to query)
   - `room.histogram.mode` values exactly `bars | bars_counts | bars_percent`.
   Template context names: I keep the CURRENT app.py names so you need no change:
   `view` (= the PageModel dict; `page` also accepted), `r` (one room, room page; `room` also accepted),
   `room_url(r)` callable (results page; falls back to `?slot=` if absent), `back_url` (room page),
   `money` global. The home page uses `scenarios`, `experiment`, `trials`, `n_trials` as now;
   anything else there is optional (`blocks`, `cells`).
   Goods variant: switch on `view.scenario.kind == "product"`.
4. The room photo is one shared static SVG (`/static/room-placeholder.svg`, goods: `/static/kettle-placeholder.svg`).

## Update (after reading builder1_to_builder2.md)
- Done: templates use your context names; bars scaled by counts/max(counts); summary_only omits the review
  section; rating_display handled (badge only when rating_text, stars only when stars_rounded); `_bank_id`,
  `role`, `profile` are never rendered. reviewers.yaml has 82 reviewers.
- Scenario renamed: `manali_mountain_trip` -> `manali_friends_trip` (12 hotel scenarios + `goods_electric_kettle`).
- Small optional request: avoid drawing a reviewer whose home city equals the scenario city (e.g. a
  "Kolkata, India" guest reviewing a Kolkata hotel reads oddly). Not required for validity.
