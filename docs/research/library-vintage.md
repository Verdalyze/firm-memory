# Which visual suggestions actually change with recency?

Exploratory local replay, 22 December 2026. The public library provides layout descriptions through the visual_type tool. It does not render decks automatically.

The layout list now prefers the latest filing within the exact slide type. It takes one distinct scrubbed suggestion per CIK, then fills remaining places from the same sorted pool. Date ties use stable input order. Undated, invalid or future rows get no promotion. The former frequency order fills remaining slots, including undated or future entries if no dated alternative exists. This is a ranking preference only. The as_of parameter does not create a historical evidence cutoff. A filing can also contain much older pages. Set recent_layouts=False in build_library to replay the prior order.

## Observations

After existing benchmark exclusions, 901 slide records from 12 CIKs have filing dates between January 30 and November 24, 2026. Nineteen of the 20 eligible slide types had all unique raw layout strings, so frequency ties favored filesystem order.

The more consequential limit is coverage. Eleven types returned **no surviving layout description** after scrubbing in either arm, including DCF and football field. Of the nine remaining lists, four changed. Eight previously led with the latest eligible filing, compared with nine now. Six previously drew from only one CIK, compared with five now. Two lists drew from three CIKs in both versions. All returned descriptions mapped uniquely back to a raw page within the respective role. All other entry fields were equal. No private records or provider calls were used.

Replay from the checkout using corpus as root and no pack. Build once per recent_layouts option with as_of=date(2026,12,22) and separate output paths outside Git. For each nonempty result, join on the normalized slide type and the stripped layout passed through library._scrub using the same bank list as build_library. Compare the date of the first suggestion with the maximum date among surviving layouts in that role. Count distinct CIKs across the three suggestions. Compare entries again after removing layouts.

This verifies selection mechanics only. Recent visual quality and editorial relevance still need direct comparison. The next improvement should measure structured geometry independently of bank names so a rejected free-text line cannot erase all design evidence. Keep the existing scrubber and approved house rules intact.
