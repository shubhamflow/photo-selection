#!/usr/bin/env python3
"""Slot-fit check: does a photo still work once a slot crops it, at every breakpoint?

It works out what the slot really shows of the photo (object-fit: cover, object-position, and any zoom or overflow
the page adds), finds the faces, people and hands (Apple's Vision framework, macOS), and reports:
  face cut       a main face is part inside, part outside the crop
  face lost      the largest face is cropped out entirely
  face covered   a face sits under the slot's headline, caption or shade
  hands covered  a working hand of the people in the photo sits under the words (the task is hidden)
  subject cut    less than half of the people are inside the crop
It notes, without failing the slot: a photo with no people whose eye-catching region is mostly cut or covered (look
at it), and words you could read at the slot's size (a reject on the card, not a fit problem).

Usage, on a page (best: it measures where the words really sit; needs Node and Playwright):
  python3 check.py --page page/index.html [--widths 1440,390]
  Renders the page at each width, finds every photo cropped with object-fit: cover, and checks it. A photo that
  does not load, or a page with no cropped photo at all, exits 2 (could not check), never 0.

Usage, one photo:
  python3 check.py photo.jpg --slot "desktop 1440x617 pos=70%,50% text=0,0,.45,1" \
                             --slot "mobile 390x488 pos=60%,50% text=0,.6,1,1" [--preview crops.png] [--json]
  A slot is: name, its size in CSS pixels, object-position (default 50%,50%), and any text zones as fractions of
  the slot (x0,y0,x1,y1; several joined with |). Exit 0 = fits everywhere, 1 = a problem, 2 = could not check.
  Not on a Mac? Pass --boxes boxes.json in the shape detect.swift prints (faces/people/hands/salient as [x,y,w,h]
  fractions from the top left), measured by hand or by another detector.
"""
import argparse, hashlib, json, os, platform, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MIN_FACE = 0.05        # faces shorter than 5% of the crop height, or under half the largest face, are background
CUT = (0.15, 0.90)     # a face with 15-90% of it inside the crop is cut by the edge
FACE_COVERED = 0.25    # share of a face's visible area under text
SUBJECT_KEPT = 0.50    # share of the subject that must stay inside the crop
HANDS_COVERED = 0.50   # share of a hand's visible area under text
REGION_NOTE = 0.40     # no people: note when this much of the eye-catching region is cut off or covered
DETECTOR = 'v3-hands'  # part of the cache key, so old detections without hands are not reused
READABLE_PX = 9        # words at least this tall on screen (CSS px) can be read


def fail(why):
    """Could not check: exit 2, never 1 (1 means a photo doesn't fit)."""
    print('check.py: ' + why, file=sys.stderr)
    sys.exit(2)


def detect(photo, boxes=None):
    if boxes:
        return json.load(open(boxes))
    key = hashlib.sha1(open(photo, 'rb').read()).hexdigest()
    cache = os.path.join(HERE, '.cache', key + '-' + DETECTOR + '.json')
    if os.path.exists(cache):
        return json.load(open(cache))
    exe = os.path.join(HERE, 'detect')
    if not os.path.exists(exe):
        if platform.system() != 'Darwin':
            fail('the detector needs macOS; pass --boxes with the faces and subject marked by hand')
        try:
            subprocess.run(['swiftc', '-O', os.path.join(HERE, 'detect.swift'), '-o', exe], check=True)
        except (OSError, subprocess.CalledProcessError):
            fail('could not build the detector with swiftc (install Xcode\'s command line tools: xcode-select --install)')
    out = json.loads(subprocess.run([exe, photo], check=True, capture_output=True, text=True).stdout)
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    json.dump(out, open(cache, 'w'))
    return out


def area(b):
    return max(0.0, b[2]) * max(0.0, b[3])


def inter(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    return [x0, y0, x1 - x0, y1 - y0] if x1 > x0 and y1 > y0 else [x0, y0, 0, 0]


def union(boxes):
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    return [x0, y0, max(b[0] + b[2] for b in boxes) - x0, max(b[1] + b[3] for b in boxes) - y0]


def crop(iw, ih, sw, sh, px, py):
    """The part of the photo object-fit: cover shows, as fractions of the photo, and the scale it is drawn at."""
    scale = max(sw / iw, sh / ih)
    vw, vh = sw / scale / iw, sh / scale / ih
    return [(1 - vw) * px, (1 - vh) * py, vw, vh], scale


def to_slot(b, c):
    """A photo-fraction box in slot fractions."""
    return [(b[0] - c[0]) / c[2], (b[1] - c[1]) / c[3], b[2] / c[2], b[3] / c[3]]


def covered(b_slot, zones):
    """Share of a (visible, slot-fraction) box that sits under any text zone."""
    if not area(b_slot):
        return 0.0
    return min(1.0, sum(area(inter(b_slot, [z[0], z[1], z[2] - z[0], z[3] - z[1]])) for z in zones) / area(b_slot))


def check_slot(det, slot):
    """slot: name, w and h in CSS px, pos (object-position as fractions) and text zones as fractions of what shows;
    or, when the page zooms or clips the photo, 'crop' (the visible part, as fractions of the photo) and 'scale'."""
    iw, ih = det['width'], det['height']
    if slot.get('crop'):
        c, scale = slot['crop'], slot['scale']
    else:
        c, scale = crop(iw, ih, slot['w'], slot['h'], *slot['pos'])
    zones, problems, notes = slot.get('text', []), [], []
    faces = [f for f in det['faces'] if area(f) > 0 and f[3] / c[3] >= MIN_FACE]
    main = max(faces, key=area) if faces else None
    for f in [f for f in faces if f[3] >= 0.5 * main[3]]:  # the main faces; smaller ones are background people
        vis = area(inter(f, c)) / area(f)
        if f is main and vis <= CUT[0]:
            problems.append('face lost: the largest face is cropped out')
        elif CUT[0] < vis < CUT[1]:
            problems.append(f'face cut: {vis:.0%} of a face is inside the crop')
        if vis > 0 and covered(to_slot(inter(f, c), c), zones) > FACE_COVERED:
            problems.append('face covered by the text')
    people = [p for p in det['people'] if area(p) > 0]
    subject = None
    if people:
        biggest = max(area(p) for p in people)
        subject = union([p for p in people if area(p) >= 0.5 * biggest])
        kept = area(inter(subject, c)) / area(subject)
        if kept < SUBJECT_KEPT:
            problems.append(f'subject cut: {kept:.0%} of the people are inside the crop')
    for h in det.get('hands', []):   # hands reach below the upper-body boxes, so every hand in the frame counts
        if area(inter(h, c)) and covered(to_slot(inter(h, c), c), zones) > HANDS_COVERED:
            problems.append('hands covered: a working hand sits under the words')
    if not people:
        if det['salient']:
            region = union(det['salient'])
            kept = area(inter(region, c)) / area(region)
            under = covered(to_slot(inter(region, c), c), zones)
            if kept < 1 - REGION_NOTE or under > REGION_NOTE:
                notes.append(f'no people found; {kept:.0%} of the eye-catching region shows and {under:.0%} of it '
                             'sits under words: look at the crop')
        else:
            notes.append('no subject found: look at the crop')
    for t in det.get('text', []):
        b = t['box']
        cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2
        on_screen = b[3] * ih * scale
        if (t['confidence'] >= 0.5 and len(t['string'].strip()) >= 3 and on_screen >= READABLE_PX
                and c[0] <= cx <= c[0] + c[2] and c[1] <= cy <= c[1] + c[3]):
            notes.append(f'readable words in the frame: "{t["string"][:40]}" ({on_screen:.0f}px tall)')
    return {'slot': slot['name'], 'fits': not problems, 'problems': sorted(set(problems)), 'notes': notes,
            'crop': [round(v, 4) for v in c], 'subject': subject}


def parse_slot(s):
    parts = s.split()
    w, h = (float(v) for v in parts[1].lower().split('x'))
    slot = {'name': parts[0], 'w': w, 'h': h, 'pos': (0.5, 0.5), 'text': []}
    for p in parts[2:]:
        k, v = p.split('=', 1)
        if k == 'pos':
            slot['pos'] = tuple(float(x.strip().rstrip('%')) / 100 for x in v.split(','))
        elif k == 'text':
            slot['text'] = [[float(x) for x in z.split(',')] for z in v.split('|')]
    return slot


def preview(photo, det, slots, results, out, width=420):
    from PIL import Image, ImageDraw
    im = Image.open(photo).convert('RGB')
    tiles = []
    for slot, r in zip(slots, results):
        c = r['crop']
        box = (c[0] * im.width, c[1] * im.height, (c[0] + c[2]) * im.width, (c[1] + c[3]) * im.height)
        th = round(width * slot['h'] / slot['w'])
        tile = im.crop(tuple(round(v) for v in box)).resize((width, th)).convert('RGBA')
        layer = Image.new('RGBA', tile.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for z in slot['text']:
            d.rectangle([z[0] * width, z[1] * th, z[2] * width, z[3] * th], fill=(20, 20, 20, 120))
        for f in det['faces']:
            b = to_slot(f, c)
            d.rectangle([b[0] * width, b[1] * th, (b[0] + b[2]) * width, (b[1] + b[3]) * th],
                        outline=(255, 70, 70, 255) if not r['fits'] else (80, 220, 120, 255), width=2)
        tile = Image.alpha_composite(tile, layer)
        label = Image.new('RGBA', (width, 22), (255, 255, 255, 255))
        ImageDraw.Draw(label).text((4, 4), f"{slot['name']}: {'fits' if r['fits'] else '; '.join(r['problems'])}"[:70],
                                   fill=(0, 0, 0, 255))
        col = Image.new('RGBA', (width, th + 22), (255, 255, 255, 255))
        col.paste(label, (0, 0)); col.paste(tile, (0, 22))
        tiles.append(col)
    sheet = Image.new('RGB', (sum(t.width for t in tiles) + 12 * (len(tiles) - 1), max(t.height for t in tiles)), 'white')
    x = 0
    for t in tiles:
        sheet.paste(t.convert('RGB'), (x, 0)); x += t.width + 12
    sheet.save(out)


def check(photo, slots, boxes=None):
    det = detect(photo, boxes)
    return det, [check_slot(det, s) for s in slots]


def check_page(page, widths):
    """Measures the page in a real browser (measure.js), then checks every cropped photo at every width."""
    import urllib.parse, urllib.request
    r = subprocess.run(['node', os.path.join(HERE, 'measure.js'), page] + [str(w) for w in widths],
                       capture_output=True, text=True)
    if r.returncode:
        fail('--page could not render the page (needs Node and Playwright: npm i playwright && '
             'npx playwright install chromium): ' + r.stderr.strip()[-300:])
    ok, found, broken = True, 0, set()
    for width, photos in json.loads(r.stdout).items():
        for m in photos:
            src = m['src']
            if m.get('broken'):
                broken.add(src)
                continue
            found += 1
            if src.startswith('file:'):
                f = urllib.parse.unquote(urllib.parse.urlparse(src).path)
            else:
                f = os.path.join(HERE, '.cache', hashlib.sha1(src.encode()).hexdigest() + '.img')
                if not os.path.exists(f):
                    os.makedirs(os.path.dirname(f), exist_ok=True)
                    urllib.request.urlretrieve(src, f)
            res = check_slot(detect(f), {'name': f'{width}px', 'w': m['w'], 'h': m['h'], 'crop': m['crop'],
                                          'scale': m['scale'], 'text': m['zones']})
            ok &= res['fits']
            print(f"{os.path.basename(f)} at {width}px (shows {m['w']:.0f}x{m['h']:.0f}, object-position {m['objectPosition']}): "
                  f"{'fits' if res['fits'] else 'DOES NOT FIT'}")
            for p in res['problems'] + res['notes']:
                print('   ' + p)
    for src in sorted(broken):
        print(f'COULD NOT CHECK {src}: the photo did not load')
    if not found:
        print('COULD NOT CHECK: no photo on the page is cropped with object-fit: cover')
    return 2 if broken or not found else 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('photo', nargs='?')
    ap.add_argument('--slot', action='append')
    ap.add_argument('--page')
    ap.add_argument('--widths', default='1440,390')
    ap.add_argument('--boxes')
    ap.add_argument('--preview')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    if a.page:
        return check_page(a.page, [int(w) for w in a.widths.split(',')])
    if not a.photo or not a.slot:
        ap.print_usage(sys.stderr)
        return 2
    try:
        slots = [parse_slot(s) for s in a.slot]
    except (ValueError, IndexError):
        print('check.py: a slot looks like "desktop 1440x617 pos=70%,50% text=0,0,.45,1"', file=sys.stderr)
        return 2
    det, results = check(a.photo, slots, a.boxes)
    if a.preview:
        preview(a.photo, det, slots, results, a.preview)
    if a.json:
        print(json.dumps(results, indent=1))
    else:
        for r in results:
            print(f"{r['slot']}: {'fits' if r['fits'] else 'DOES NOT FIT'}")
            for p in r['problems'] + r['notes']:
                print('   ' + p)
    return 0 if all(r['fits'] for r in results) else 1


if __name__ == '__main__':
    sys.exit(main())
