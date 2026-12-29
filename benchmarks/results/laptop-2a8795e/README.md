# Laptop timing runs, commit 2a8795e

29 December 2026, 08:05 to 08:25 UTC. Intel Core Ultra 5 225H, 14.9 GB RAM, Windows 11, balanced power
plan. No other build or container was running. Brave, Chrome and Edge were open throughout.

| Run | Start (UTC) | Battery, start to end | Power | Memory available before |
|---|---|---|---|---|
| dbpedia | 08:05:01 | 92% to 87% | battery | 2.6 GB |
| dbpedia-filtered | 08:12:02 | 87% to 88% | **battery, then mains from about 08:16** | 3.5 GB |
| glove-100000-from300300 | 08:19:36 | 88% to 88% | mains | 1.9 GB |
| glove-300000 | 08:21:07 | 88% to 91% | mains | 2.6 GB |

In the filtered run the samples and the scans were timed on battery, and most of the full-size index
timings on mains power. Do not use it to judge index speed predictions.

`from300300` means the 100,000 rows start at row 300,300, so no earlier run used them.
`glove-300000` repeats the data that the fixes were developed on.
