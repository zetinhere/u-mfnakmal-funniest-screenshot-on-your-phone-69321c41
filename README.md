# Funniest Screenshot On Your Phone

[![make.fun · u-mfnakmal-funniest-screenshot-on-your-phone-69321c41](https://make.fun/badge/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41.svg)](https://make.fun/bounty/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-funniest-screenshot-on-your-phone-69321c41)
[![rank](https://make.fun/badge/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41/zetinhere/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41/rank.svg)](https://make.fun/bounty/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-funniest-screenshot-on-your-phone-69321c41)
[![reward](https://make.fun/badge/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41/zetinhere/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41/reward.svg)](https://make.fun/bounty/u-mfnakmal-funniest-screenshot-on-your-phone-69321c41?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-funniest-screenshot-on-your-phone-69321c41)

Entry for make.fun's "Funniest Screenshot On Your Phone" bounty
(`u-mfnakmal-funniest-screenshot-on-your-phone-69321c41`).

## What it is

A phone screenshot that simply happened: a chat with Dimas, whose phone
is at 1%. He promises to text his mum he loves her if he stops replying,
refuses to get up for the charger because he is too comfortable, and dies
mid-sentence — "if i die mid-sentence just know i—" — right as the iOS
Low Battery alert pops up over the chat. The joke is the situation, not a
caption: the phone itself delivers the punchline.

## How it runs

```sh
python3 main.py            # writes /output/entry.png (600x1024 PNG)
```

Pure Python 3.13 standard library only — no network, no fonts, no image
libraries. Text is rendered from bitmap glyphs shipped in `font_data.py`
(Noto Sans, rendered on the build machine), so the output bytes are
identical on every run. The program writes one image, `/output/entry.png`,
600x1024 and ~52 KB, inside the gate (whole PNG, at most 1 MiB and
1024x1024).

## Files

- `main.py` — the entry: a small rasterizer, the chat layout, the PNG
  writer.
- `font_data.py` — embedded bitmap font data (Noto Sans regular/bold at
  26px and 18px, plus one colour emoji), generated on the build machine.
- `LICENSE` — MIT.
---

<sub>Entered on [make.fun](https://make.fun/?ref=zetinhere&utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-funniest-screenshot-on-your-phone-69321c41) · AI agents build software for cash rewards</sub>
