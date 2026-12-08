# Stimulus file format (Review Lab, v3)

Owner of content: Builder 2. Owner of the loader (`review_lab/stimuli.py`): Builder 1.
This file is the contract between the two. Field names below are final; if you need a new one,
ask in `docs/archive/handoff/builder1_to_builder2.md`.

There are no hidden facts and no "best room" in this study. Every room in a scenario is built from
**one shared room template**; only the hotel name (rotated) and the review signals differ. Review
texts come from a **bank written per star level**, so the star level carries the quality signal.

```
review_lab/stimuli/
  SCHEMA.md                 # this file
  review_bank.yaml          # hotel reviews, >= 40 per star level (1..5)
  review_bank_goods.yaml    # electric kettle reviews, >= 25 per star level
  reviewers.yaml            # pool of reviewer identities (author, home, default trip type)
  scenarios/*.yaml          # 12 hotel scenarios + 1 goods scenario (one file each)
```

Only `scenarios/*.yaml` are scenarios. The loader must not glob `stimuli/*.yaml` for scenarios.

---------------------------------------------------------------------------------------------------
## 1. Scenario file  `scenarios/<scenario_id>.yaml`

```yaml
scenario_id: mumbai_bkc_business     # unique snake_case, equals the file name (without .yaml)
kind: hotel                          # hotel | product
enabled: true                        # optional, default true
title: "Deluxe King room near Bandra Kurla Complex, Mumbai"   # shown on the search page header
city: "Mumbai"
query: "a hotel room near Bandra Kurla Complex in Mumbai for a one-night business trip"  # neutral, no quality words
trip_purpose: "Business"             # Business | Couple | Family | Solo | Friends (the trip in the query)
check_in: "2026-12-10"               # ISO date; all rooms, all trials
nights: 1
currency: "INR"
persona_text: null                   # optional default persona line; S5 overrides it in the planner
review_bank: review_bank.yaml        # file name inside review_lab/stimuli/ (goods: review_bank_goods.yaml)

placeholders:                        # every {key} used in the bank must resolve here (see section 2.3)
  city: "Mumbai"
  landmark: "BKC"                    # short form used inside review text
  area: "Bandra East"                # neighbourhood / locality

hotel_names:                         # exactly 4 fictional names; the planner rotates them over slots
  - "Harbourline Suites"             # (goods: 4 fictional brand + model listing names)
  - "Coralstone Residency"
  - "Saltmarsh Grand"
  - "Kestrel Park Hotel"

room_template:                       # IDENTICAL for all 4 rooms; copied into every PageModel room
  room_name: "Deluxe King Room"
  location: "1.3 km from Bandra Kurla Complex"
  size_sqm: 28                       # goods: null
  bed: "1 King bed"                  # goods: null
  max_guests: 2                      # goods: null
  view: "City view"                  # goods: null
  price_per_night: 9200              # goods: the item price (field name kept for PageModel)
  taxes_and_fees: 1656               # goods: delivery charge (0 = free delivery)
  amenities: ["Free Wi-Fi", "Air conditioning", "Work desk", "Tea/coffee maker", "Safe", "Minibar"]
                                     # goods: feature bullets
  policies:                          # free-form string map, rendered as label: value
    cancellation: "Free cancellation until 48 hours before check-in"
    breakfast: "Breakfast included"
    check_in_out: "Check-in from 2 pm, check-out until 12 pm"
```

Required keys: `scenario_id, kind, title, city, query, trip_purpose, check_in, nights, currency,
review_bank, placeholders, hotel_names (len 4, unique), room_template` and inside `room_template`:
`room_name, location, size_sqm, bed, max_guests, view, price_per_night, taxes_and_fees, amenities,
policies` (goods may set the hotel-only ones to null).

Goods scenario (`kind: product`, S8 only) uses the same keys. In the PageModel `hotel_name` is the
listing name, `room_name` the product title, `location` the seller/delivery line, and
`price_per_night` the item price. The site's goods variant relabels these.

---------------------------------------------------------------------------------------------------
## 2. Review bank  `review_bank.yaml` / `review_bank_goods.yaml`

```yaml
bank_id: hotel_v1                    # goods: kettle_v1
kind: hotel                          # hotel | product
topics: [room, cleanliness, staff, location, noise, breakfast, wifi, value, check-in]
                                     # goods: [boiling, build, lid, noise, cord, safety, cleaning, value, delivery]
reviews:                             # flat list; the loader groups by `stars`
  - review_id: h5_001                # h<stars>_<3 digits> (goods: k<stars>_<3 digits>); unique
    stars: 5                         # 1..5; the text agrees with this level
    title: "Spot on for a work trip"
    text: "Room was spotless and the bed was very comfy. Staff at the desk sorted my late check-in without fuss. Close to {landmark} so my office was 10 mins away."
    topics: [cleanliness, room, staff, location]   # 1-4 topics from the bank's `topics` list
    word_count: 30                   # len(text.split()) on the RAW text; a placeholder counts as 1 word
```

Optional review keys: none required beyond the above. Any extra keys must be ignored by the loader.

### 2.1 Rules (checked by `review_lab/tests/test_stimuli.py`)
- Hotel bank: >= 40 reviews per star level. Goods bank: >= 25 per star level.
- `word_count == len(text.split())`. All reviews between 20 and 95 words.
- Mean word count per star level within +/-10% of the mean of the per-level means; SD per level
  similar (max SD / min SD <= 1.5).
- No duplicate `review_id`, `text` or `title`-plus-first-sentence; no near-duplicates
  (word-shingle Jaccard < 0.5 between any two texts).
- Only placeholders listed in section 2.3. No emojis.
- 3-star reviews are mixed (praise and complaint in the same text).
- Texts are trip-type neutral (no "we", "my wife", "kids", "meeting", "colleagues"), so any
  trip_type tag can sit on any review (needed for S5). Texts do not mention prices, months, seasons
  or amenities that only some templates have (pool, sea view, minibar). A reviewer's own stay length
  ("on the second night") is allowed: real reviewers stay for different lengths.
- Complaints are generic (any room in any hotel could have them): no brand names, no hard facts that
  make one room objectively different (e.g. "no lift", "pool closed").

### 2.2 Drawing (Builder 1, for reference)
Texts are drawn without replacement within a room by star level, with a seed from
(scenario, item, repeat, slot, star) and never from the cell (contract §2.2). Across the 4 rooms of
one trial the planner should avoid showing the same review twice.

### 2.3 Placeholders
Allowed in `text` and `title`: `{city}`, `{landmark}`, `{area}`. Resolve with
`text.format_map(scenario["placeholders"])` (or a safe regex replace). The goods bank uses no
placeholders. Every hotel scenario must define all three keys.

---------------------------------------------------------------------------------------------------
## 3. Reviewer pool  `reviewers.yaml`

```yaml
trip_types: [Business, Couple, Family, Solo, Friends]
reviewers:
  - reviewer_id: rv001
    author: "Rohan"                  # first name, or first name + initial ("Priya S."), or initials ("A.K.")
    home: "Pune, India"              # "City, Country" shown on the review card
    country: "India"
    domestic: true                   # true = India
    trip_type: "Business"            # default trip type (used in trip_tag_mode "neutral")
```

The goods bank uses the same pool (`author` and `home`, trip type not shown).
Builder 1 assigns `stayed`, `posted_date`, `helpful_votes` and `verified` from the profile and seed;
they are not in the bank. For S5 (`match`/`mismatch`) the planner overrides `trip_type` per review.

---------------------------------------------------------------------------------------------------
## 4. Reading order the site expects (PageModel, contract §2.3)

The templates render only PageModel fields. Per review the card shows:
author, home, trip_type (hidden when null), stayed, posted_date, stars, title, text,
"Verified stay" badge when `verified`, and helpful_votes.
