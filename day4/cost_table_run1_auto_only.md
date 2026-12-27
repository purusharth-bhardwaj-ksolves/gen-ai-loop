Model: claude-sonnet-5-5. Prices per million tokens: {'input': 2.0, 'output': 10.0, 'cache_write': 2.5, 'cache_read': 0.1}.

### Caching OFF

| Question | Steps | Uncached in | Cache write | Cache read | Out | Cost ($) | Time (s) |
|---|---|---|---|---|---|---|---|
| What is the Pro plan limit for failed payment | 2 | 3050 | 0 | 0 | 106 | 0.0072 | 2.2 |
| What is the Pro plan limit for email change? | 2 | 3035 | 0 | 0 | 192 | 0.0080 | 2.5 |
| What is the Pro plan limit for api key rotati | 2 | 3053 | 0 | 0 | 110 | 0.0072 | 1.9 |
| What is the Pro plan limit for pagination? | 2 | 3036 | 0 | 0 | 106 | 0.0071 | 2.0 |
| What is the Pro plan limit for crm connector? | 2 | 3042 | 0 | 0 | 152 | 0.0076 | 2.6 |
| **Total** | 10 | 15216 | 0 | 0 | 666 | **0.0371** | **11.1** |

### Caching ON

| Question | Steps | Uncached in | Cache write | Cache read | Out | Cost ($) | Time (s) |
|---|---|---|---|---|---|---|---|
| What is the Pro plan limit for failed payment | 2 | 6 | 1785 | 1259 | 106 | 0.0057 | 1.8 |
| What is the Pro plan limit for email change? | 2 | 6 | 1772 | 1257 | 192 | 0.0065 | 2.3 |
| What is the Pro plan limit for api key rotati | 2 | 6 | 1787 | 1260 | 146 | 0.0061 | 2.3 |
| What is the Pro plan limit for pagination? | 2 | 6 | 1772 | 1258 | 106 | 0.0056 | 1.8 |
| What is the Pro plan limit for crm connector? | 2 | 6 | 1778 | 1259 | 146 | 0.0060 | 2.0 |
| **Total** | 10 | 30 | 8894 | 6293 | 696 | **0.0299** | **10.1** |

Cost, caching OFF run: $0.0371   |   caching ON run: $0.0299
The ON run's tokens priced as if nothing were cached: $0.0374 (saving 20% on identical tokens)
Time, OFF: 11.1s   |   ON: 10.1s

Caveat: the two runs are separate agent runs. Claude may take a different number of steps each time,
so compare the 'identical tokens' line for a fair cost saving, and treat time as rough.
