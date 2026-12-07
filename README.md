# photo-selection

A skill that makes an AI choose photos for a page the way an art director would: search for the activity, not the
idea; reject stock clichés on sight; fit every photo to its real slot at every size before choosing; and make the set
look like one shoot.

I tested it 54 times with Claude on two made-up pages and 157 free stock photos, and wrote up what it fixed and what it
broke on Medium.

## What's in it

- `photo-selection/SKILL.md`: the skill. Works with any AI that reads skills or instructions files.
- `photo-selection/reject-card.md`: the 15 things to reject on sight, each with the reason. A printable one-page copy is
  `card/reject-card.pdf`.
- `photo-selection/slot-fit/check.py`: the slot-fit check. `check.py --page page.html` renders the page at desktop and
  phone width, measures what each slot really shows and where the lines of words sit, and says whether a face is cut,
  lost or covered, whether a working hand sits under the words, and whether the people survive the crop. A photo with
  no people gets a "look at it" note. Or give it one photo and the slot's numbers, with a preview of each crop.
  `slot-fit/selftest.py` proves its rules on sixteen planted cases (run it after any change: every line must say ok).
  The check exits 0 when every photo fits, 1 when one doesn't, and 2 when it couldn't check (a photo didn't load,
  or nothing on the page is cropped): 2 is never a pass.

## Install

Copy the `photo-selection` folder into your skills folder (for Claude Code: `~/.claude/skills/` for every project, or
`.claude/skills/` inside one project). For an AI without skills, paste SKILL.md and the card into its instructions file.

The check needs:

- Python 3. Pillow too, for the crop previews (`pip install pillow`).
- Node and Playwright, to render a page: `npm i playwright && npx playwright install chromium`.
- A Mac with Xcode's command line tools, to find faces, people and hands. The detector (`detect.swift`, Apple's Vision
  framework) builds itself with `swiftc` the first time it runs. Elsewhere, mark the faces and subject by hand and pass
  them with `--boxes`.

## What it can't do

- It can't tell whether a photo is good. It removes the common ways a photo fails, and leaves the choice to you.
- The slot-fit check sees faces, people and hands. It doesn't see the thing in their hands (a bag, a loaf): look at the
  page. Against my eye on 233 crops (17 misfits, 208 fine, 8 too close to call), it caught 11 of the 17
  misfits and flagged 14 of the 208 fine ones.
- It checks `<img>` photos cropped with `object-fit: cover`. A photo set as a CSS background, or one the page doesn't
  crop, isn't checked.
- It doesn't check licences for you. Read the licence on the photo's own source page.

## Licence

MIT. See `LICENSE`.
