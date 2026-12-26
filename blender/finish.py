"""Turns the full-size PNG stills into JPEGs for the repository and WebP for the page, and writes the captions.
python blender/finish.py FULL_DIR"""
import json, os, sys
import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, 'renders')
STILLS = [  # file, caption, alt text, where "Stand here" goes, time of day, interior
    ('pilot', 'From the left seat, cruising at 5,500 feet', 'The whole flight deck from the left seat with green countryside ahead', 'left', 'day'),
    ('panel', 'Both displays at dusk. The right one draws the power network', 'Primary and multifunction displays at dusk', 'panel', 'dusk'),
    ('controllers', 'Touch controllers and the autopilot below them', 'Two touch controllers above the autopilot panel', 'touch', 'dusk'),
    ('levers', 'Power, mixture and the covered fuel selector', 'Leather power lever, red mixture knob and a walnut fuel selector cover', 'levers', 'day'),
    ('stick', 'Side stick, engine knob and power switches', 'Leather side stick in front of a brass air vent and the switch row', 'stick', 'day'),
    ('back', 'The view from the back', 'Looking forward between the front seats', 'backleft', 'day'),
    ('bench', 'The back seats, split 60/40', 'Three-place rear bench in brown leather with belts', 'rear', 'day'),
    ('overhead', 'Emergency autoland and the task lights', 'Red emergency autoland button on the overhead console', 'overhead', 'day'),
    ('grey', 'From the right seat: grey cabin, obsidian leather', 'The flight deck from the right seat with grey trim, dark wood and black leather', 'right', 'day', ['grey', 'obsidian']),
    ('night', 'On final approach after dark', 'The flight deck lit by its displays and accent lights, runway lights ahead', 'left', 'night'),
]

if __name__ == '__main__':
    full = sys.argv[1]; os.makedirs(os.path.join(OUT, 'web'), exist_ok=True); info = []; total = 0
    for n in ['tall', 'plan', *[s[0] for s in STILLS]]:
        im = cv2.imread(os.path.join(full, n + '.png'), cv2.IMREAD_UNCHANGED)
        if im is None: print('missing', n); continue
        h, w = im.shape[:2]; web = os.path.join(OUT, 'web', n + '.webp'); k = {'plan': 480 / w, 'tall': 1}.get(n, min(1, 1360 / max(w, h))); sm = cv2.resize(im, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA) if k < 1 else im
        cv2.imwrite(web, sm, [cv2.IMWRITE_WEBP_QUALITY, 80]); total += os.path.getsize(web)
        if n != 'plan': cv2.imwrite(os.path.join(OUT, n + '.jpg'), im[..., :3], [cv2.IMWRITE_JPEG_QUALITY, 91])
        s = next((s for s in STILLS if s[0] == n), None)
        if s: info.append(dict(file=n + '.webp', caption=s[1], alt=s[2], go=s[3], time=s[4], w=sm.shape[1], h=sm.shape[0], **({'hero': True} if n == 'pilot' else {}), **({'trim': s[5]} if len(s) > 5 else {})))
    json.dump(info, open(os.path.join(OUT, 'stills.json'), 'w'), indent=1); print(len(info), 'stills,', total // 1024, 'KB for the page')
