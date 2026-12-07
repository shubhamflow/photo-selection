"""Proves check.py's rules on planted cases, with no photo and no Vision: each case must give exactly the verdict
written beside it, and the controls must pass. Run: python3 selftest.py   (exit 0 = every case right)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check import check_slot, parse_slot

# A 16:9 photo: one person in the middle, face at x .54-.68, y .14-.38; a background person far right.
PHOTO = {'width': 1600, 'height': 900, 'salient': [],
         'faces': [[0.54, 0.14, 0.14, 0.24], [0.955, 0.40, 0.035, 0.05]],
         'people': [[0.46, 0.02, 0.34, 0.96], [0.94, 0.35, 0.06, 0.3]],
         'hands': [[0.56, 0.45, 0.06, 0.05]],   # the person's working hand, mid-frame
         'text': [{'string': 'OPEN DAILY', 'confidence': 0.9, 'box': [0.10, 0.10, 0.20, 0.08]},
                  {'string': '1.99', 'confidence': 0.9, 'box': [0.30, 0.70, 0.02, 0.008]}]}
CASES = [  # (slot, expected problems as substrings, expected notes as substrings)
    ('desktop 1440x617 pos=50%,50% text=0,0,.45,1', [], ['OPEN DAILY']),        # control: fits, big words noted
    ('desktop 1440x617 pos=50%,100% text=0,0,.45,1', ['face cut'], None),       # crop slides down past the face
    ('phone 390x488 pos=0%,50% text=0,.6,1,1', ['face lost', 'subject cut'], None),  # crop keeps the left side only
    ('phone 390x488 pos=60%,50% text=0,.6,1,1', [], None),                       # control: the same slot, set right
    ('desktop 1440x617 pos=50%,50% text=.5,0,1,1', ['face covered', 'hands covered'], None),  # text over the person
    ('desktop 1440x617 pos=50%,50% text=0,.4,1,1', ['hands covered'], None),     # face clear, the hands under a caption
    ('band 1440x480 pos=50%,50% text=0,.68,1,1', ['face cut'], None),            # a 3:1 band centred cuts the head
    ('band 1440x480 pos=50%,0% text=0,.68,1,1', ['hands covered'], None),        # band moved up: face clear, hands under the caption
    ('band 1440x480 pos=50%,0% text=0,.9,1,1', [], None),                        # control: a thin caption below the hands
    ('band 1440x480 pos=50%,0% text=0,.3,1,1', ['face covered', 'hands covered'], None),  # a shade over the lower 70%: face and hands
    # near misses, so a rule that fires too early is caught too
    ('desktop 1440x617 pos=50%,64% text=0,0,.45,1', [], None),   # control: 95% of the face inside counts as whole
    ('desktop 1440x617 pos=50%,50% text=0,0,.555,1', [], None),  # control: words graze 11% of the face
    ('band 1440x480 pos=50%,0% text=0,.82,1,1', [], None),       # control: the caption clips only the fingertips
]
# A photo with no people: its eye-catching region only ever gives a note, never a failure.
SHELVES = {'width': 1600, 'height': 1067, 'faces': [], 'people': [], 'hands': [], 'text': [],
           'salient': [[0.05, 0.05, 0.9, 0.5]]}
# A street scene: one passer-by's face, 3% of the frame tall, is background however the crop cuts it.
STREET = {'width': 1600, 'height': 900, 'faces': [[0.30, 0.50, 0.03, 0.03]], 'people': [], 'hands': [], 'text': [],
          'salient': [[0.2, 0.3, 0.3, 0.4]]}
NOTE_CASES = [(SHELVES, 'phone 390x488 pos=50%,100% text=0,.6,1,1', 'look at the crop'),  # most of the region cut off: a note
              (SHELVES, 'desktop 1440x617 pos=50%,0% text=0,.8,1,1', None),              # region shows: nothing to say
              (STREET, 'phone 390x488 pos=57%,50%', None)]                               # the edge halves a tiny face: fine


def main():
    bad = 0
    for spec, want, notes in CASES:
        r = check_slot(PHOTO, parse_slot(spec))
        got = r['problems']
        kinds = sorted(' '.join(g.split()[:2]).rstrip(':') for g in got)   # 'face cut: 59% ...' -> 'face cut'
        ok = kinds == sorted(want)   # exactly the problems written beside the case, no more and no fewer
        ok = ok and all(any(n in x for x in r['notes']) for n in (notes or []))
        ok = ok and not any('1.99' in x for x in r['notes'])   # price tag too small to read: never noted
        bad += not ok
        print(('ok   ' if ok else 'FAIL ') + spec + '  ->  ' + ('; '.join(got) or 'fits'))
    for photo, spec, note in NOTE_CASES:
        r = check_slot(photo, parse_slot(spec))
        ok = r['fits'] and (any(note in n for n in r['notes']) if note else not r['notes'])
        bad += not ok
        print(('ok   ' if ok else 'FAIL ') + 'no people, ' + spec + '  ->  ' + ('; '.join(r['problems'] + r['notes']) or 'nothing noted'))
    print(f'{len(CASES) + len(NOTE_CASES) - bad} of {len(CASES) + len(NOTE_CASES)} right')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
