"""Bounded quicklook only. Source arrays, not display colours, are authoritative."""
import numpy as np
from PIL import Image, ImageDraw

from .core import AMBIGUOUS


def preview(arrays, path):
    ref, act, delta = (arrays[k] for k in ('reference', 'actual', 'delta'))
    limits = [(np.nanmin(a), np.nanmax(a)) for a in (ref, act) if np.isfinite(a).any()]
    lo = min((a for a, _ in limits), default=0.)
    hi = max((b for _, b in limits), default=0.)
    span = np.nanmax(np.abs(delta)) if arrays['both'].any() else 0.
    h, w = act.shape
    scale = min(400/w, 220/h)
    pw, ph = max(1, round(w*scale)), max(1, round(h*scale))
    ix = np.ix_(np.minimum(h-1, ((np.arange(ph)+.5)*h/ph).astype(int)),
                np.minimum(w-1, ((np.arange(pw)+.5)*w/pw).astype(int)))
    cell_w, cell_h = max(370, pw+60), ph+76
    sheet = Image.new('RGB', (3*cell_w, 2*cell_h), 'white')
    draw = ImageDraw.Draw(sheet)
    for number, key in enumerate(('reference', 'actual', 'delta', 'support', 'instance')):
        rgb = np.full((ph, pw, 3), 235, dtype=np.uint8)
        label = ''
        if key in ('reference', 'actual'):
            d = arrays[key][ix]
            mask = np.isfinite(d)
            value = (d[mask]-lo)/(hi-lo) if hi > lo else np.zeros(mask.sum())
            rgb[mask] = (200-180*value[:, None]).astype(np.uint8)
            label = f'{lo:.4g} to {hi:.4g} LDU (farther = darker)'
        elif key == 'delta':
            d = delta[ix]
            mask = np.isfinite(d)
            value = np.clip(d[mask]/span, -1, 1) if span else np.zeros(mask.sum())
            rgb[mask] = np.column_stack((220-190*np.maximum(-value, 0), 220-190*abs(value),
                                         220-190*np.maximum(value, 0))).astype(np.uint8)
            label = f'blue: nearer; red: farther; range +/-{span:.4g} LDU'
        elif key == 'support':
            rgb[arrays['both'][ix]] = [100, 100, 100]
            rgb[arrays['reference_only'][ix]] = [220, 100, 30]
            rgb[arrays['actual_only'][ix]] = [30, 155, 160]
            label = 'gray: both; orange: reference only; teal: actual only'
        else:
            owner = arrays['instance'][ix]
            mask = owner >= 0
            rgb[mask] = 35+(owner[mask, None]*[61, 97, 139]+[40, 90, 15])%170
            rgb[owner == AMBIGUOUS] = [255, 0, 255]
            label = 'magenta: ambiguous; colours illustrative (use integer IDs)'
        x, y = (number % 3)*cell_w+46, (number//3)*cell_h+22
        draw.text((x, y-18), f'{key}   (row down, col right)', fill='black')
        sheet.paste(Image.fromarray(rgb), (x, y))
        # Label positions in the original array, not in the resized preview.
        for extent, pixels, horizontal in ((w, pw, True), (h, ph, False)):
            ticks = sorted({0, (extent-1)//2, extent-1}) if pixels >= 90 else [0]
            for tick in ticks:
                pos = min(pixels-1, int((tick+.5)*pixels/extent))
                if horizontal:
                    draw.text((x+pos, y+ph+2), str(tick), anchor='mt', fill='black')
                else:
                    draw.text((x-3, y+pos), str(tick), anchor='rm', fill='black')
        draw.text((x-38, y+ph+23), label, fill='black')
    sheet.save(path)
