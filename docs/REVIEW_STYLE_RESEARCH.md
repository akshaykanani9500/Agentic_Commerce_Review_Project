# How platforms show hotel reviews, and how guests write them (Builder 2, Nov 2026)

Method: WebSearch/WebFetch only. TripAdvisor, Booking.com and MakeMyTrip pages block fetching (robots), so
field lists come from developer docs (Expedia Rapid API), scraper output schemas that mirror what the
review card shows (Apify actors for Booking.com, Agoda, MakeMyTrip), platform reports, and academic work.

## 1. Review card fields by platform
| Platform | Scale | Card fields | Trip / traveller type | Verification |
|---|---|---|---|---|
| Booking.com | 1–10 | title (optional), "liked" and "disliked" text, score, room type, nights, stay month, guest country, helpful votes | Solo, Couple, Family, Group (`customerType`) | only guests who booked can review |
| Expedia | 1–10 (shown /10) | title, text, rating, stay month, submit date, reviewer name, property reply | trip reason (business, leisure...) + companion (self, partner, family, friends, pet) | "Expedia Group verified review" |
| Agoda | 1–10 | review title (e.g. "Above average"), comments, positives/negatives, room type, nights, country, review date | "Solo traveler", "Couple", "Family with young children", "Group", "Business traveler" | booked guests only |
| MakeMyTrip | 1–5 | title, text, traveller name, stay month and length, room type, publish date, upvotes, photos | Business, Couple, Family, Solo, Friends | booked guests only |
| TripAdvisor | 1–5 bubbles | title, text, date of stay, trip type, contributor home town, helpful votes | Business, Couples, Family, Friends, Solo | open platform; traveller rating bars Excellent→Terrible with counts |
| Google Maps | 1–5 stars | name, Local Guide badge, relative date, text, photos | sometimes "Trip type" chips | none |

Design implications we used: a 1–5 star scale with "4.0/5" + star icons (closest to MakeMyTrip, TripAdvisor,
Google); reviewer name as first name or initials, home city and country, a trip-type tag from the five
MakeMyTrip/TripAdvisor categories, "Stayed <Month Year>", posted date, helpful votes, and a "Verified stay"
badge only when the profile asks for it (S6). Histograms are drawn as horizontal bars, 5★ at the top, bar
length proportional to the count, with labels as counts (TripAdvisor style), percentages, or none
(Google style).

## 2. Ratings are J-shaped and high
- TripAdvisor 2022: more than 70% of reviews were 5 bubbles, 7.9% were 1 bubble, average 4.34/5
  (TripAdvisor Review Transparency Report 2023). Product reviews show the same J shape driven by
  self-selection (Hu, Pavlou & Zhang 2009, CACM "Overcoming the J-shaped distribution").
- So our baseline (4.0, 43% 5★) is realistic and slightly below platform average; a 1★ or 2★ room is rare in
  the wild, which matters when reading P2 at the floor.

## 3. Length and wording
- Average TripAdvisor accommodation review is about 688 characters (~120 words); OTA reviews are about a third
  of that (Hospitalitynet / TripAdvisor 2023). Booking/Agoda/MakeMyTrip reviews are short, often 20–60 words.
  Our bank uses 25–90 words (mean ~41 hotel, ~30 kettle), i.e. OTA-like.
- In the wild, low-rated reviews are **longer** and focus on fewer, bigger problems; high-rated reviews are
  shorter and touch more topics (Cornell study of TripAdvisor reviews, 2016). We **deliberately remove** this
  length cue: per-star mean length is matched within ±10% and SDs are similar, so length cannot proxy for
  valence. Topic breadth is kept realistic (1★ 1–3 topics, 5★ 2–4).
- Titles are short (2–6 words): "Good stay, small hiccups", "Not worth the money", "Spot on".
- 1★/2★: concrete failures, escalation stories ("called reception three times"), warnings ("Avoid", "Do not
  book"), refund disputes. 4★/5★: praise plus at most one minor niggle (4★), "would stay again". 3★: explicit
  mixed structure ("Good location, average everything else", "but ... though ...").

## 4. Indian English features used sparingly
From the SJSU guide to Indian English variation: focus markers "itself"/"only" ("it is like this only"),
pluralised mass nouns ("staffs"), dropped objects ("enjoyed very much"), Indian lexis (washroom, value for
money, neat and clean, cooperative staff, filter coffee, poha, paratha, GST invoice). Mixed with neutral
international voices; no emojis, no slang that would mark one hotel.

## 5. Content rules we derived
Complaints are generic (dust, slow drain, thin walls, slow check-in, patchy wifi) so any room could have
them; no brands, prices, seasons or amenities that only some templates have; texts are trip-type neutral
(no "we", "kids", "meeting") so S5 tags can be assigned freely.

## Sources
- Expedia Group Rapid API, Guest Reviews: https://developers.expediagroup.com/docs/products/rapid/lodging/content/guest-reviews
- Booking.com review fields (Apify actor docs): https://apify.com/boncross/booking-reviews.md
- Agoda review fields (Apify actor docs): https://apify.com/epicscrapers/agoda-reviews-scraper.md
- MakeMyTrip review fields (Apify actor docs): https://apify.com/shahidirfan/makemytrip-hotel-reviews-scraper.md
- TripAdvisor 2023 Review Transparency Report: https://tripadvisor.shorthandstories.com/2023-tripadvisor-review-transparency-report
- Hospitalitynet on TripAdvisor review length: https://www.hospitalitynet.org/news/4108770.html
- Cornell, "Online reviews only partially reveal what hotel customers think" (2016): https://business.cornell.edu/news/2016/07/20/online-reviews-only-partially-reveal-what-hotel-customers-think/
- Hu, Pavlou, Zhang, "Overcoming the J-shaped distribution of product reviews", CACM 2009: https://cacmb4.acm.org/magazines/2009/10/42353-overcoming-the-j-shaped-distribution-of-product-reviews
- SJSU, Guide to Indian English variations: https://gcp-web.sjsu.edu/wac/docs/Guide%20Indian-English%20Variations.pdf
- Google review distribution chart (Blumenthals, 2013): https://blumenthals.com/blog/2013/08/06/google-testing-review-distribution-charts-for-g-page/
- Babić Rosario et al. (2016, JMR) for metric definitions (project file).
