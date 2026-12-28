"""Panel legends. Every word is drawn into one atlas and placed as a small quad just above the surface."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from geo import Mesh, join

HERE = os.path.dirname(os.path.abspath(__file__))
BOLD = os.path.join(HERE, 'fonts', 'B612-Bold.ttf')
CAP = .74                 # cap height / em for this face
COL = {'w': (240, 240, 236), 'c': (126, 214, 222), 'r': (255, 92, 66), 'a': (255, 188, 84), 'k': (18, 20, 19), 'g': (150, 146, 134), 'b': (190, 236, 250), 'B': (32, 144, 226), 'G': (150, 153, 156), 'D': (118, 119, 120), 'd': (92, 93, 95)}
PPM = 10500               # atlas pixels per metre of panel


class Labels:
    def __init__(self): self.items = []

    def add(self, fr, u, v, text, h=.0023, col='w', align='c', spin=0.0, lift=.00025):
        self.items.append(dict(fr=fr, u=u, v=v, text=text, h=h, col=col, align=align, spin=spin, lift=lift))

    def rect(self, fr, u, v, w, h, col='w', spin=0.0, lift=.00025):
        self.items.append(dict(fr=fr, u=u, v=v, rect=(w, h), col=col, spin=spin, lift=lift))

    def icon(self, fr, u, v, name, h=.007, col='w', lift=.00025):
        self.items.append(dict(fr=fr, u=u, v=v, icon=name, h=h, col=col, spin=0.0, lift=lift))

    def bake(self, path, owners=None, W=2048):
        cells = {}
        for it in self.items:
            if 'rect' in it: key = ('rect', it['col'])
            elif 'icon' in it: key = ('icon', it['icon'], it['col'], round(it['h'], 5))
            else: key = ('t', it['text'], it['col'], round(it['h'], 5))
            it['key'] = key
            if key in cells: continue
            if key[0] == 'rect': im = Image.new('RGBA', (8, 8), (*COL[it['col']], 255))
            elif key[0] == 'icon': im = draw_icon(it['icon'], COL[it['col']], int(it['h'] * PPM))
            else:
                px = max(8, it['h'] * PPM / CAP); f = ImageFont.truetype(BOLD, int(round(px))); lines = it['text'].split('\n')
                bb = [f.getbbox(t, anchor='ls') for t in lines]; w = max(b[2] - min(0, b[0]) for b in bb) + 4; lh = px * 1.02
                im = Image.new('RGBA', (int(w + 2), int(lh * (len(lines) - 1) + px * .98)), (*COL[it['col']], 0)); d = ImageDraw.Draw(im)
                for i, t in enumerate(lines): d.text((im.width / 2, px * .77 + i * lh), t, font=f, anchor='ms', fill=(*COL[it['col']], 255))
            cells[key] = im
        order = sorted(cells, key=lambda k: -cells[k].height); x = y = row = 3; pos = {}; row = 0
        for k in order:
            im = cells[k]
            if x + im.width + 3 > W: x = 3; y += row + 4; row = 0
            pos[k] = (x, y); x += im.width + 4; row = max(row, im.height)
        H = 256
        while H < y + row + 4: H *= 2
        A = np.zeros((H, W, 4), np.uint8); A[..., :3] = COL['w']
        at = Image.fromarray(A)
        for k in order: at.paste(cells[k], pos[k])
        # carry colour into the transparent surround so mipmaps keep clean edges
        a = np.array(at); 
        at = Image.fromarray(a); at.save(path)
        ms = {}
        for it in self.items:
            im, (px, py) = cells[it['key']], pos[it['key']]
            if 'rect' in it: w, h = it['rect']; u0, u1, v0, v1 = px + 2, px + 6, py + 2, py + 6
            else: w, h = im.width / PPM, im.height / PPM; u0, u1, v0, v1 = px, px + im.width, py, py + im.height
            c, s = np.cos(it['spin']), np.sin(it['spin']); ox = {'c': 0, 'l': w / 2, 'r': -w / 2}[it.get('align', 'c')]
            q = np.array([[-w / 2 + ox, -h / 2], [w / 2 + ox, -h / 2], [w / 2 + ox, h / 2], [-w / 2 + ox, h / 2]]); q = q @ np.array([[c, s], [-s, c]])
            P = it['fr'].pts(np.column_stack([q + [it['u'], it['v']], np.full(4, it['lift'])]))
            ms.setdefault((owners or {}).get(id(it)), []).append(Mesh(P, [(0, 1, 2, 3)], [[u0 / W, 1 - v1 / H], [u1 / W, 1 - v1 / H], [u1 / W, 1 - v0 / H], [u0 / W, 1 - v0 / H]]))
        return {k: join(v) for k, v in ms.items()}


def draw_icon(name, col, px):
    k = 4; n = px * k; im = Image.new('L', (int(n * 1.5), n), 0); d = ImageDraw.Draw(im); W, H = im.size; lw = max(2, int(n * .085))
    L = lambda *p, w=lw: d.line([(a * W, b * H) for a, b in p], fill=255, width=w, joint='curve')
    def arrow(x0, y0, x1, y1):
        L((x0, y0), (x1, y1)); a = np.arctan2((y1 - y0) * H, (x1 - x0) * W); r = n * .17
        for s in (2.5, -2.5): d.line([(x1 * W, y1 * H), (x1 * W + r * np.cos(a + s), y1 * H + r * np.sin(a + s))], fill=255, width=lw)
    def person(cx):
        d.ellipse([cx * W - n * .10, H * .10, cx * W + n * .10, H * .30], fill=255)
        L((cx + .02, .38), (cx + .05, .68), (cx - .10, .70), (cx - .13, .94), w=int(lw * 1.5))
    def screen():
        L((.10, .62), (.16, .22), (.32, .14), (.50, .12), (.68, .14), (.84, .22), (.90, .62), (.72, .55), (.5, .53), (.28, .55), (.10, .62))
        for x in (.33, .5, .67): L((x - .02, .92), (x + .02, .82), (x - .02, .72), (x + .02, .62))
    if name == 'face': person(.72); arrow(.10, .28, .46, .28)
    elif name == 'bilevel': person(.72); arrow(.10, .24, .46, .24); arrow(.10, .84, .42, .84)
    elif name == 'feetws':
        person(.80); arrow(.30, .86, .56, .86); L((.05, .50), (.10, .20), (.25, .13), (.40, .20), (.45, .50), (.25, .45), (.05, .50))
    elif name == 'ws': screen()
    elif name == 'recirc':
        r = n * .20; cx = W * .40; L((.40, .28), (.72, .28), w=int(lw * 1.6)); d.arc([cx - n * .22, H * .28 - lw * .8, cx + n * .22, H * .72 + lw * .8], 90, 270, fill=255, width=int(lw * 1.6)); L((.40, .72), (.62, .72), w=int(lw * 1.6)); d.polygon([(W * .60, H * .54), (W * .80, H * .72), (W * .60, H * .90)], fill=255)
    elif name == 'no':
        d.ellipse([W / 2 - n * .44, H * .06, W / 2 + n * .44, H * .94], outline=255, width=int(n * .12)); q = n * .31; d.line([(W / 2 - q, H / 2 - q), (W / 2 + q, H / 2 + q)], fill=255, width=int(n * .12))
    elif name == 'plane':
        half = [(0, -1), (.13, -.62), (.15, -.24), (1, .02), (1, .24), (.15, .16), (.11, .60), (.40, .80), (.40, .96), (0, .88)]; d.polygon([(W / 2 + x * n * .46, H / 2 + y * n * .46) for x, y in half + [(-x, y) for x, y in half[::-1]]], fill=255)
    elif name == 'fan':
        for a in (0, 120, 240):
            c, s = np.cos(np.radians(a)) * n * .24, np.sin(np.radians(a)) * n * .24; d.ellipse([W / 2 + c - n * .18, H / 2 + s - n * .18, W / 2 + c + n * .18, H / 2 + s + n * .18], fill=255)
    elif name == 'snow':
        for a in (0, 60, 120):
            c, s = np.cos(np.radians(a)) * n * .40, np.sin(np.radians(a)) * n * .40; d.line([(W / 2 - c, H / 2 - s), (W / 2 + c, H / 2 + s)], fill=255, width=lw)
    elif name == 'phones':
        d.arc([W * .27, H * .12, W * .73, H * .84], 180, 360, fill=255, width=lw)
        for x in (.27, .73): d.rounded_rectangle([x * W - n * .09, H * .46, x * W + n * .09, H * .84], n * .06, fill=255)
    elif name in ('tri', 'up'): d.polygon([(W * .5, H * .16), (W * .76, H * .80), (W * .24, H * .80)], fill=255)
    elif name == 'down': d.polygon([(W * .16, H * .22), (W * .84, H * .22), (W * .5, H * .82)], fill=255)
    im = im.resize((W // k, H // k), Image.LANCZOS); out = Image.new('RGBA', im.size, (*col, 0)); out.putalpha(im); return out
