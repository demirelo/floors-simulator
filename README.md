# floors-simulator

A single-page replay of the Floors Protocol across eight markets (`index.html`). Open the file in
a browser; it needs no server and no network.

## Data

The market replays are embedded in `index.html` as packed columns and are rebuilt into per-day
objects when the page loads (`unpackMarkets`). This keeps the page at about 1.0 MB instead of
6.0 MB, with no change to any value.

To embed new data, put the unpacked line back (`const MARKETS = {...};`, one object per day), then
run:

```sh
python3 tools/pack_markets.py index.html
node tools/check_markets.mjs index.html original.json   # original.json: the unpacked object
```

The check fails if any decoded value differs from the original.
