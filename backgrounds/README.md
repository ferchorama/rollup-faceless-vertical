# Background photo library

Real, downloaded, topic-related photos used behind beats (house rule since 2026-11-25).
Never generated, never AI-made. Every file has its source recorded in `manifest.json`
(title, Commons page, download URL, license, artist, date). Credit CC BY / BY-SA authors
in the video description when published.

Use: copy the file into the project's `assets/bg/` and set `"bg": "assets/bg/<id>.jpg"` on
the scene. scenes.py draws it under every theme layer with a 70% black tint, 3 px blur and a
1.0 -> 1.08 push-in over the beat. Optional per scene: `bg_tint` (0.6-0.75), `bg_pos`
(CSS object-position, e.g. "30% 50%" to keep a face in frame).

Sourcing: Wikimedia Commons API. Send a User-Agent, sleep
3 s between files, request `iiurlwidth=2400`. Prefer >= 2000 px on the short side;
`bill-ackman.jpg` is only 549x593 (acceptable under tint+blur, replace when a bigger free
photo turns up).

| id | topic tags |
|---|---|
| jensen-huang-computex | nvidia, jensen huang, hook |
| nasdaq-marketsite | nasdaq, markets |
| nyse-facade | nyse, wall street, stocks, s&p |
| nvidia-hq | nvidia |
| korea-exchange | kospi, korea, asia |
| bitcoin-coin | bitcoin, crypto |
| container-port | tariffs, trade |
| supermarket | inflation, pce, prices |
| fed-eccles | fed, federal reserve, rates |
| goldman-200-west | goldman sachs |
| bill-ackman | ackman |
| 3d-printing | 3d printing, hook |
| eth-coin | ethereum, crypto |
| server-tech / datacenter-racks | internet, tech, tokenization |
| cracked-earth | drought, bear market |
| forest-fire | wildfire, burn |
| dead-forest | dry forest |
| hudson-yards-50 | blackrock |
| us-capitol | congress, law, genius act |
| match-flame | spark, catalyst |

No food photos as backgrounds unless the user asks for them: the turkey, pie and dinner-table
files stay in the library for that case only (`qc.py emphasis` fails them otherwise).

## More sources

See ../references/tools.md section 2: Pexels (suggested default), Pixabay, Unsplash (needs
attribution and a download ping), Openverse. These are UNPROVEN here; Commons is verified.
Publicity rights apply to identifiable people.
