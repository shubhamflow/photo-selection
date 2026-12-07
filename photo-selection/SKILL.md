---
name: photo-selection
description: Use before you search for, choose, crop or place any photograph for a web page, app screen, deck or document ("find a hero image", "pick stock photos", "replace this picture", "these photos look generic"). Turns the copy next to each slot into a search for a real activity, rejects stock clichés on sight, fits every candidate to the real slot at every size before choosing, and makes the set look like one shoot.
---

# Photo selection

A photo on a page has one job: show something the words beside it can't. Most bad picks aren't ugly. They are the
obvious picture of the idea (a robot for "AI", a handshake for "partnership"), or a good photo that the slot crops
into nonsense. Work through these steps in order, and don't skip the ones that need you to look.

## 1. Write a brief for each slot before you search

For every slot, write four lines:

1. **The message.** One sentence taken from the copy next to the slot, not from the heading. "Replies drafted from
   your stock list while you serve" asks for someone serving a customer, not for a chat window.
2. **The slot.** Its shape at every breakpoint (for example 21:9 on desktop, 4:5 on a phone) and anything that sits on
   top of it: a headline, a caption, a shade. Measure it in the rendered page. Don't work it out from the CSS: a
   headline that wraps to three lines on a phone covers far more of the photo than the stylesheet suggests.
3. **The job in the set.** What this photo shows that the other slots don't: a different moment, place or person.
4. **What's already used.** Settings, devices, people and viewpoints the page already has, so this pick differs.

## 2. Search for the activity, not the idea

- Name a person, an action, a place and the thing in their hands: "baker sliding loaves onto a shelf", not
  "fresh bread success".
- Translate every abstract word in the copy into the moment it changes for someone. Software, AI, data, automation and
  "the cloud" have no face. Show the person whose task the product helps, doing that task.
- Start with three to five concrete words. If results drift, write one full sentence describing the photo you want.
- Titles and tags describe what the seller hoped people would search. Judge what's in the frame.
- Look through more than the first row. The first results for any abstract word are the clichés.

## 3. Reject on sight

Read `reject-card.md` once per task. In short, reject:

- Handshakes, high fives, fist bumps, toasts.
- Anyone looking or smiling at the camera, unless the slot's job is a named person's portrait.
- Anyone pointing at a screen, chart, whiteboard or sticky note.
- Robots, glowing brains, circuit boards, holograms, floating screens, lines of light and particles.
- Words, logos, brand names or interface you can read in the frame.
- Rooms nobody works in: white seamless studios, spotless desks, props still in their packaging.
- Visual metaphors: lightbulbs, puzzle pieces, chess pieces, rockets, arrows, trophies, word tiles.
- A group gathered around one laptop, all smiling at it. Arms crossed, thumbs up, arms raised, jumping.
- A phone or laptop screen filling the frame: that's a screenshot's job, not a photo's.
- The stock grade: teal and orange, heavy HDR, haze; or one black-and-white or duotone photo among colour ones.
- A render, illustration or generated image placed among photographs.
- Generated-image faults at 100% zoom: hands, teeth, ears, text, repeated objects, light from two directions.
- Stock models captioned as your own team or customers. Describe what they're doing instead.
- A photo you can't trace to its source page and licence.

## 4. What a keeper looks like

Someone in the middle of a task, not looking at us · the thing they work on is visible (the hands and the object) ·
a place that looks used · one light source · calm colour · the trade readable in a second · space where the slot's
text will sit.

## 5. Fit every candidate to the real slot before you choose

A photo that passes step 3 can still fail the slot. For each breakpoint:

1. Work out what `object-fit: cover` will show: the slot's shape cut from the photo, moved by `object-position`.
2. Find the subject: faces, the hands and the thing they're working on.
3. Check that every main face is whole (not cut by an edge), that no face or the task sits under the headline,
   caption or shade, and that most of the subject is still inside the crop.
4. Try positions (0%, 25%, 50%, 75%, 100% on the axis that crops) and set `object-position` per breakpoint.
5. If no position works at every size, choose another photo. Never keep a photo whose subject only survives on one
   breakpoint.

Use `slot-fit/check.py`, in this skill's folder. Once the photos are in the page, check the page itself. It renders
the page at desktop and phone width, measures where the words really sit over each photo, and checks every photo:

```
python3 <this skill's folder>/slot-fit/check.py --page path/to/page.html
```

Run it after every change of photo or position, and don't call the page done until every photo fits. A check fed
with guessed text zones will pass crops the real page covers. (`--page` needs Node and Playwright.) Exit 0 means
every photo fits, 1 means one doesn't, and 2 means it couldn't check (a photo didn't load, or none is cropped with
`object-fit: cover`): fix that first, because 2 is not a pass.

The check sees faces, people and hands. It doesn't see the thing in their hands (the bag being packed, the loaf being
shelved), so open the page preview and look: if the task sits under the words, move the crop or choose another photo.
Moving a crop just far enough to pass the check is not a fix. When it says "no people found" or "no subject found"
and "look at the crop", it can't judge that photo; your eye decides.

To try one candidate before it goes in the page, give the check the slot's numbers and look at its preview:

```
python3 <this skill's folder>/slot-fit/check.py photo.jpg --slot "desktop 1440x617 pos=70%,50% text=0,0,.45,1" \
    --slot "phone 390x488 pos=60%,40% text=0,.6,1,1" --preview crops.png
```

A slot is its name, its size in CSS pixels, the `object-position`, and any text zones as fractions of the slot
(`x0,y0,x1,y1`, several joined with `|`). A photo picked from a thumbnail is not picked yet: open it at full size,
inside the slot.

## 6. Make the set look like one shoot

- One kind of light and colour across the set (all daylight, or all warm interior), one kind of medium (photos only),
  all colour or all black and white.
- Vary the setting, the person and the viewpoint, so the set tells more than one moment, while the light and colour
  stay together.
- Apply one shared grade to the whole set (for example `filter: saturate(.9) contrast(.97)`) and say what it is.
- Put the picks side by side at their real sizes before you decide. If one pulls the eye, swap it or grade it.

## 7. Record and hand back

For each slot: the photo, its source page, the photographer, the licence as read on the source's own licence page
("unconfirmed" until you've read it), the crop per breakpoint, the alt text (who, doing what, where) and one line on
why it carries the message. Then list what you rejected and why, and any slot where nothing fitted. Never fill a slot
with the nearest weak picture: say it's empty and suggest a fallback (a different slot shape, no photo, or a brief for
a shoot).
