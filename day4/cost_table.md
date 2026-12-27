Model: claude-sonnet-5-5. Prices per million tokens: {'input': 2.0, 'output': 10.0, 'cache_write': 2.5, 'cache_read': 0.1}.

### Caching OFF

| Question | Steps | Uncached in | Cache write | Cache read | Out | Cost ($) | Time (s) |
|---|---|---|---|---|---|---|---|
| What is the Pro plan limit for failed payment | 2 | 3050 | 0 | 0 | 106 | 0.0072 | 2.3 |
| What is the Pro plan limit for email change? | 2 | 3032 | 0 | 0 | 194 | 0.0080 | 2.4 |
| What is the Pro plan limit for api key rotati | 2 | 3053 | 0 | 0 | 139 | 0.0075 | 2.0 |
| What is the Pro plan limit for pagination? | 2 | 3036 | 0 | 0 | 106 | 0.0071 | 1.7 |
| What is the Pro plan limit for crm connector? | 2 | 3042 | 0 | 0 | 148 | 0.0076 | 2.2 |
| **Total** | 10 | 15213 | 0 | 0 | 693 | **0.0374** | **10.5** |

### Caching AUTO (top-level marker)

| Question | Steps | Uncached in | Cache write | Cache read | Out | Cost ($) | Time (s) |
|---|---|---|---|---|---|---|---|
| What is the Pro plan limit for failed payment | 2 | 6 | 1785 | 1259 | 106 | 0.0057 | 1.9 |
| What is the Pro plan limit for email change? | 2 | 6 | 1772 | 1257 | 202 | 0.0066 | 2.6 |
| What is the Pro plan limit for api key rotati | 2 | 6 | 1787 | 1260 | 146 | 0.0061 | 1.9 |
| What is the Pro plan limit for pagination? | 2 | 6 | 1772 | 1258 | 106 | 0.0056 | 1.8 |
| What is the Pro plan limit for crm connector? | 2 | 6 | 1778 | 1259 | 147 | 0.0061 | 2.0 |
| **Total** | 10 | 30 | 8894 | 6293 | 707 | **0.0300** | **10.1** |

### Caching PREFIX (marker after the system prompt)

| Question | Steps | Uncached in | Cache write | Cache read | Out | Cost ($) | Time (s) |
|---|---|---|---|---|---|---|---|
| What is the Pro plan limit for failed payment | 2 | 708 | 1171 | 1171 | 106 | 0.0055 | 1.8 |
| What is the Pro plan limit for email change? | 2 | 690 | 0 | 2342 | 185 | 0.0035 | 2.2 |
| What is the Pro plan limit for api key rotati | 2 | 711 | 0 | 2342 | 146 | 0.0031 | 2.1 |
| What is the Pro plan limit for pagination? | 2 | 694 | 0 | 2342 | 106 | 0.0027 | 2.2 |
| What is the Pro plan limit for crm connector? | 2 | 701 | 0 | 2342 | 146 | 0.0031 | 2.1 |
| **Total** | 10 | 3504 | 1171 | 10539 | 689 | **0.0179** | **10.4** |

| Mode | Cost ($) | vs OFF | Total time (s) |
|---|---|---|---|
| Caching OFF | 0.0374 | +0% saved | 10.5 |
| Caching AUTO (top-level marker) | 0.0300 | +20% saved | 10.1 |
| Caching PREFIX (marker after the system prompt) | 0.0179 | +52% saved | 10.4 |

Caveat: each mode is a separate agent run. Claude may take a different number of steps each time,
so costs differ a little for that reason too, and time is rough. Run it again within 5 minutes and the
first PREFIX question may read a cache left by the last run, which changes its numbers.
