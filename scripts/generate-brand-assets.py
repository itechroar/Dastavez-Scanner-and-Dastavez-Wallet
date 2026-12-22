#!/usr/bin/env python3
"""Generates every raster and vector brand asset for Dastavez Scanner and Dastavez Wallet.

All artwork is drawn from the primitives below (no third-party images), so the
output is original to this project and reproducible:

    python3 scripts/generate-brand-assets.py

Requires: Pillow and `rsvg-convert` (librsvg). Writes into App_Resources/*,
app/assets/* and branding/*.
"""
import io
import json
import os
import subprocess
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------
# Brand definitions. Colours match each app's Material theme seed
# (values/colors.xml: icon_background).
# --------------------------------------------------------------------------
AMBER = '#FFC107'
APPS = {
    'scanner': dict(
        res='dastavezscanner', name='Dastavez Scanner', tagline='Scan. Read. Keep.',
        bg1='#38D27F', bg2='#1B9356', bg_dark1='#16402B', bg_dark2='#0B2217',
        flat='#2FBF71', flat_night='#0E2418', shortcut_fg='#2E6A44',
        fold='#CDEFDB', fold_night='#9CCFB3', line='#8FD8AE', line_night='#6FB88E',
    ),
    'wallet': dict(
        res='dastavezwallet', name='Dastavez Wallet', tagline='Every card. One place.',
        bg1='#EE5A78', bg2='#B02A48', bg_dark1='#4A1A27', bg_dark2='#260D14',
        flat='#DA3D5C', flat_night='#1E1014', shortcut_fg='#8C1D3A',
        fold='#FAD3DB', fold_night='#D9A3AF', line='#F0A9B8', line_night='#C98494',
    ),
}


def rrect(x, y, w, h, r):
    """Rounded-rectangle path (absolute coordinates)."""
    return (f'M{x + r},{y} H{x + w - r} A{r},{r} 0 0 1 {x + w},{y + r} V{y + h - r} '
            f'A{r},{r} 0 0 1 {x + w - r},{y + h} H{x + r} A{r},{r} 0 0 1 {x},{y + h - r} '
            f'V{y + r} A{r},{r} 0 0 1 {x + r},{y} Z')


# --------------------------------------------------------------------------
# Glyphs, drawn in a 108 x 108 box (Android adaptive-icon grid; the 66 x 66
# centre is the safe zone). Each shape: (path, fill, opacity).
# --------------------------------------------------------------------------
SHEET = 'M40,28 H62 L72,38 V72 A4,4 0 0 1 68,76 H40 A4,4 0 0 1 36,72 V32 A4,4 0 0 1 40,28 Z'
FOLD = 'M62,28 V34 A4,4 0 0 0 66,38 H72 Z'


def scanner_shapes(a, night=False):
    fold = a['fold_night'] if night else a['fold']
    line = a['line_night'] if night else a['line']
    return [
        (SHEET, '#FFFFFF', 1),
        (FOLD, fold, 1),
        (rrect(42, 43, 20, 3, 1.5), line, 1),
        (rrect(42, 50, 26, 3, 1.5), line, 1),
        (rrect(42, 57, 16, 3, 1.5), line, 1),
        (rrect(42, 70, 14, 3, 1.5), line, 1),
        (rrect(30, 57.5, 48, 12, 4), AMBER, 0.28),   # beam glow
        (rrect(30, 61.5, 48, 4, 2), AMBER, 1),       # beam
    ]


def barcode_bars():
    """(x, width) of the barcode bars on the wallet card; ends 7 units from the card edge."""
    bars, x = [], 52.0
    for w in [2, 1, 3, 1, 2, 1, 2]:
        bars.append((x, w))
        x += w + 1.5
    return bars


def wallet_shapes(a, night=False):
    line = a['line_night'] if night else a['line']
    return [
        (rrect(28, 37, 52, 36, 6), '#FFFFFF', 1),
        (rrect(35, 45, 11, 9, 2.5), AMBER, 1),
        *[(f'M{x},45 h{w} v10 h-{w} Z', a['bg2'], 1) for x, w in barcode_bars()],
        (rrect(35, 62, 18, 3, 1.5), line, 1),
        (rrect(57, 62, 16, 3, 1.5), line, 1),
    ]


def shapes_for(key, night=False):
    a = APPS[key]
    return scanner_shapes(a, night) if key == 'scanner' else wallet_shapes(a, night)


def mono_shapes(key):
    """Single-colour silhouette for Android 13 themed icons / QS tile."""
    if key == 'scanner':
        holes = ''.join(rrect(*r) for r in [(42, 43, 20, 3, 1.5), (42, 50, 26, 3, 1.5), (42, 57, 16, 3, 1.5)])
        return [(SHEET + holes, 'evenodd'), (rrect(30, 61.5, 48, 4, 2), 'nonzero')]
    holes = rrect(35, 45, 11, 9, 2.5) + rrect(35, 62, 18, 3, 1.5) + rrect(57, 62, 16, 3, 1.5)
    holes += ''.join(f'M{x},45 h{w} v10 h-{w} Z' for x, w in barcode_bars())
    return [(rrect(28, 37, 52, 36, 6) + holes, 'evenodd')]


def svg_group(shapes):
    out = []
    for d, fill, op in shapes:
        if op == 0:
            continue
        o = '' if op == 1 else f' fill-opacity="{op}"'
        out.append(f'<path d="{d}" fill="{fill}"{o}/>')
    return ''.join(out)


def glyph_svg(key, scale, night=False):
    t = f'translate(54 54) scale({scale}) translate(-54 -54)'
    return f'<g transform="{t}">{svg_group(shapes_for(key, night))}</g>'


def svg_doc(size, body, defs=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            f'viewBox="0 0 108 108"><defs>{defs}</defs>{body}</svg>')


def gradient(id_, c1, c2):
    return (f'<linearGradient id="{id_}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>')


def badge_svg(key, size, shape='rounded', dark=False, glyph_scale=1.28):
    a = APPS[key]
    c1, c2 = (a['bg_dark1'], a['bg_dark2']) if dark else (a['bg1'], a['bg2'])
    g = gradient('g', c1, c2)
    if shape == 'rounded':
        bg = f'<path d="{rrect(0, 0, 108, 108, 24)}" fill="url(#g)"/>'
    elif shape == 'circle':
        bg = '<circle cx="54" cy="54" r="54" fill="url(#g)"/>'
    else:  # full bleed
        bg = '<rect width="108" height="108" fill="url(#g)"/>'
    return svg_doc(size, bg + glyph_svg(key, glyph_scale, night=dark), g)


def render(svg, size):
    png = subprocess.run(['rsvg-convert', '-w', str(size), '-h', str(size)], input=svg.encode(),
                         capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert('RGBA')


def save(img, path, flatten=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if flatten:
        img = img.convert('RGB')
    img.save(path, optimize=True)


# --------------------------------------------------------------------------
# Android vector drawables
# --------------------------------------------------------------------------
def argb(hex_, op):
    return '#' + (f'{round(op * 255):02X}' if op != 1 else '') + hex_.lstrip('#')


def vector_xml(width_dp, viewport, items, group=None):
    lines = ['<?xml version="1.0" encoding="utf-8"?>',
             f'<vector xmlns:android="http://schemas.android.com/apk/res/android"',
             f'    android:width="{width_dp}dp"', f'    android:height="{width_dp}dp"',
             f'    android:viewportWidth="{viewport}"', f'    android:viewportHeight="{viewport}">']
    ind = '    '
    if group:
        lines.append(f'{ind}<group android:pivotX="54" android:pivotY="54" android:scaleX="{group}" android:scaleY="{group}">')
        ind += '    '
    for it in items:
        lines.append(f'{ind}<path android:pathData="{it["d"]}" android:fillColor="{it["fill"]}"' +
                     (f' android:fillType="{ {"evenodd": "evenOdd", "nonzero": "nonZero"}.get(it["type"], it["type"]) }"' if it.get('type') else '') + '/>')
    if group:
        lines.append('    </group>')
    lines.append('</vector>')
    return '\n'.join(lines) + '\n'


def color_items(key, night=False):
    return [dict(d=d, fill=argb(f, op)) for d, f, op in shapes_for(key, night) if op != 0]


def mono_items(key, fill='#FF000000'):
    return [dict(d=d, fill=fill, type=t if t != 'nonzero' else None) for d, t in mono_shapes(key)]


def write_android_vectors(key):
    a = APPS[key]
    res = ROOT / 'App_Resources' / a['res'] / 'Android/src/main/res'
    (res / 'drawable').mkdir(parents=True, exist_ok=True)
    (res / 'drawable-night').mkdir(parents=True, exist_ok=True)
    (res / 'drawable-anydpi-v21').mkdir(parents=True, exist_ok=True)
    (res / 'drawable/ic_launcher_foreground.xml').write_text(vector_xml(108, 108, color_items(key)))
    (res / 'drawable-night/ic_launcher_foreground.xml').write_text(vector_xml(108, 108, color_items(key, True)))
    mono = vector_xml(108, 108, mono_items(key))
    (res / 'drawable/icon_monochrome.xml').write_text(mono)
    (res / 'drawable-anydpi-v21/icon_monochrome.xml').write_text(mono)
    # quick-settings tile: 24dp single colour, glyph enlarged to fill the tile
    (res / 'drawable-anydpi-v21/ic_qs_tile.xml').write_text(vector_xml(24, 108, mono_items(key), group=1.7))
    # splash icon: rounded badge + glyph
    # glyph is enlarged inside the badge, so it is wrapped in a scaled group
    body = ''.join(f'    <path android:pathData="{i["d"]}" android:fillColor="{i["fill"]}"/>\n' for i in color_items(key))
    splash = ('<?xml version="1.0" encoding="utf-8"?>\n'
              '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
              '    android:width="100dp"\n    android:height="100dp"\n'
              '    android:viewportWidth="108"\n    android:viewportHeight="108">\n'
              f'    <path android:pathData="{rrect(0, 0, 108, 108, 24)}" android:fillColor="{a["flat"]}"/>\n'
              '    <group android:pivotX="54" android:pivotY="54" android:scaleX="1.28" android:scaleY="1.28">\n'
              + body.replace('    <path', '        <path') + '    </group>\n</vector>\n')
    (res / 'drawable/splash_icon.xml').write_text(splash)


# --------------------------------------------------------------------------
# Raster assets
# --------------------------------------------------------------------------
CAMERA_PATH = ('M9,2L7.17,4L4,4c-1.1,0 -2,0.9 -2,2v12c0,1.1 0.9,2 2,2h16c1.1,0 2,-0.9 2,-2L22,6c0,-1.1 -0.9,-2 -2,-2h-3.17L15,2L9,2z'
               'M12,17c-2.76,0 -5,-2.24 -5,-5s2.24,-5 5,-5 5,2.24 5,5 -2.24,5 -5,5z')


def shortcut_png(key, size):
    a = APPS[key]
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24">'
           f'<circle cx="12" cy="12" r="12" fill="#F5F5F5"/>'
           f'<g transform="translate(12 12) scale(0.52) translate(-12 -12)"><path d="{CAMERA_PATH}" fill="{a["shortcut_fg"]}" fill-rule="evenodd"/>'
           f'<circle cx="12" cy="12" r="3.2" fill="{a["shortcut_fg"]}"/></g></svg>')
    return render(svg, size)


def write_android_png(key):
    a = APPS[key]
    res = ROOT / 'App_Resources' / a['res'] / 'Android/src/main/res'
    for dens, px in {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192}.items():
        save(render(badge_svg(key, px * 4, 'rounded'), px * 4).resize((px, px), Image.LANCZOS), res / f'mipmap-{dens}/ic_launcher.png')
        save(render(badge_svg(key, px * 4, 'circle'), px * 4).resize((px, px), Image.LANCZOS), res / f'mipmap-{dens}/ic_launcher_round.png')
        save(shortcut_png(key, px * 4).resize((px, px), Image.LANCZOS), res / f'mipmap-{dens}/shortcut_camera.png')
    for dens, px in {'ldpi': 96, 'mdpi': 128, 'hdpi': 192, 'xhdpi': 256, 'xxhdpi': 384, 'xxxhdpi': 512}.items():
        save(render(badge_svg(key, px * 2, 'rounded'), px * 2).resize((px, px), Image.LANCZOS), res / f'drawable-{dens}/icon.png')
    # legacy webp duplicates must not shadow the new png files
    for f in res.glob('mipmap-*/ic_launcher*.webp'):
        f.unlink()


def write_ios(key):
    a = APPS[key]
    base = ROOT / 'App_Resources' / a['res'] / 'iOS'
    icons = base / 'Assets.xcassets/AppIcon.appiconset'
    save(render(badge_svg(key, 2048, 'full', glyph_scale=1.34), 2048).resize((1024, 1024), Image.LANCZOS), icons / '1024.png', flatten=True)
    save(render(badge_svg(key, 2048, 'full', dark=True, glyph_scale=1.34), 2048).resize((1024, 1024), Image.LANCZOS), icons / '1024-dark.png', flatten=True)
    full = Image.open(icons / '1024.png')
    for name, px in {'icon.png': 170, 'icon@2x.png': 341, 'icon@3x.png': 512}.items():
        save(full.resize((px, px), Image.LANCZOS), base / name, flatten=True)
    for name, px in {'logo.png': 120, 'logo@2x.png': 240, 'logo@3x.png': 360}.items():
        save(render(badge_svg(key, px * 4, 'rounded'), px * 4).resize((px, px), Image.LANCZOS), base / name)


def write_store(key):
    a = APPS[key]
    out = ROOT / 'branding/store' / a['res']
    out.mkdir(parents=True, exist_ok=True)
    save(render(badge_svg(key, 1024, 'rounded'), 1024).resize((512, 512), Image.LANCZOS), out / 'play-icon-512.png')
    # 1024 x 500 Play feature graphic
    g = gradient('g', a['bg1'], a['bg2'])
    glyph = glyph_svg(key, 1.0)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="500" viewBox="0 0 1024 500"><defs>{g}</defs>'
           f'<rect width="1024" height="500" fill="url(#g)"/>'
           f'<circle cx="900" cy="80" r="230" fill="#FFFFFF" fill-opacity="0.07"/><circle cx="960" cy="460" r="170" fill="#FFFFFF" fill-opacity="0.07"/>'
           f'<g transform="translate(610 70) scale(3.4)">{glyph}</g>'
           f'<text x="70" y="235" font-family="Inter" font-weight="700" font-size="64" fill="#FFFFFF">{a["name"]}</text>'
           f'<text x="72" y="300" font-family="Inter" font-weight="400" font-size="34" fill="#FFFFFF" fill-opacity="0.9">{a["tagline"]}</text>'
           f'<rect x="72" y="330" width="120" height="8" rx="4" fill="{AMBER}"/></svg>')
    png = subprocess.run(['rsvg-convert', '-w', '1024', '-h', '500'], input=svg.encode(), capture_output=True, check=True).stdout
    save(Image.open(io.BytesIO(png)), out / 'feature-graphic-1024x500.png', flatten=True)
    (ROOT / 'branding').mkdir(exist_ok=True)
    (ROOT / 'branding' / f'{a["res"]}-icon.svg').write_text(badge_svg(key, 1024, 'rounded'))


# --------------------------------------------------------------------------
# In-app images
# --------------------------------------------------------------------------
def filter_preview():
    """Colourful landscape used to preview colour filters (90 x 108)."""
    w, h, s = 90, 108, 4
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w * s}" height="{h * s}" viewBox="0 0 {w} {h}"><defs>'
           '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3D8BF2"/><stop offset="0.6" stop-color="#9AD4FF"/><stop offset="1" stop-color="#FFE0A6"/></linearGradient></defs>'
           f'<rect width="{w}" height="{h}" fill="url(#sky)"/>'
           '<circle cx="66" cy="26" r="11" fill="#FF8A2B"/>'
           '<path d="M0,66 Q22,44 44,62 T90,56 V108 H0Z" fill="#2E9B5B"/>'
           '<path d="M0,80 Q30,62 58,78 T90,74 V108 H0Z" fill="#1F7A44"/>'
           '<rect x="14" y="68" width="22" height="16" fill="#D8433B"/><path d="M11,68 L25,56 L39,68Z" fill="#7A2B22"/>'
           '<rect x="22" y="74" width="6" height="10" fill="#F5E6C8"/>'
           '<rect x="0" y="90" width="90" height="18" fill="#2B7FD6"/><path d="M0,96 H90 M0,102 H90" stroke="#BFE3FF" stroke-width="1" stroke-opacity="0.6"/>'
           '<circle cx="60" cy="84" r="3" fill="#FFD23F"/><circle cx="70" cy="86" r="3" fill="#E8517A"/><circle cx="78" cy="83" r="3" fill="#FFFFFF"/>'
           '</svg>')
    png = subprocess.run(['rsvg-convert'], input=svg.encode(), capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert('RGB').resize((w, h), Image.LANCZOS)


def sponsor_icons():
    heart = ('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300" viewBox="0 0 300 300">'
             f'<rect width="300" height="300" rx="40" fill="#E0457B"/>'
             '<path d="M150,222 C80,170 66,132 66,106 C66,82 84,66 106,66 C124,66 140,76 150,92 C160,76 176,66 194,66 C216,66 234,82 234,106 C234,132 220,170 150,222Z" fill="#FFFFFF"/></svg>')
    cup = ('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300" viewBox="0 0 300 300">'
           '<rect width="300" height="300" rx="40" fill="#F29D1F"/>'
           '<path d="M82,110 H198 V170 A44,44 0 0 1 154,214 H126 A44,44 0 0 1 82,170Z" fill="#FFFFFF"/>'
           '<path d="M198,126 H214 A22,22 0 0 1 214,170 H198" fill="none" stroke="#FFFFFF" stroke-width="14"/>'
           '<path d="M112,92 q10,-14 0,-28 M140,92 q10,-14 0,-28 M168,92 q10,-14 0,-28" fill="none" stroke="#FFFFFF" stroke-width="9" stroke-linecap="round"/></svg>')
    out = ROOT / 'app/assets/images'
    out.mkdir(parents=True, exist_ok=True)
    for name, svg in (('sponsor_heart.png', heart), ('sponsor_coffee.png', cup)):
        png = subprocess.run(['rsvg-convert'], input=svg.encode(), capture_output=True, check=True).stdout
        save(Image.open(io.BytesIO(png)).convert('RGBA'), out / name)


# --------------------------------------------------------------------------
# Lottie (dotLottie) animations. keyPath layer names are used by the app to
# recolour them: scanning -> background/full/lines/scanner, fingerprint -> front/back.
# --------------------------------------------------------------------------
def _static(v):
    return {'a': 0, 'k': v}


def _anim(keys):
    kf = []
    for i, (t, v) in enumerate(keys):
        k = {'t': t, 's': v if isinstance(v, list) else [v]}
        if i < len(keys) - 1:
            k['i'] = {'x': [0.45], 'y': [1]}
            k['o'] = {'x': [0.55], 'y': [0]}
        kf.append(k)
    return {'a': 1, 'k': kf}


def _tr():
    return {'ty': 'tr', 'p': _static([0, 0]), 'a': _static([0, 0]), 's': _static([100, 100]), 'r': _static(0), 'o': _static(100)}


def _rect(w, h, r, color, pos=(0, 0), alpha=100):
    return {'ty': 'gr', 'it': [
        {'ty': 'rc', 'd': 1, 's': _static([w, h]), 'p': _static(list(pos)), 'r': _static(r)},
        {'ty': 'fl', 'c': _static(color), 'o': _static(alpha), 'r': 1}, _tr()]}


def _layer(name, shapes, pos=(256, 256), ind=1, ks=None, op=120):
    k = {'o': _static(100), 'r': _static(0), 'p': _static(list(pos)), 'a': _static([0, 0, 0]), 's': _static([100, 100, 100])}
    if ks:
        k.update(ks)
    return {'ddd': 0, 'ind': ind, 'ty': 4, 'nm': name, 'sr': 1, 'ks': k, 'ao': 0, 'shapes': shapes, 'ip': 0, 'op': op, 'st': 0, 'bm': 0}


def _lottie(layers, name, op=120):
    return {'v': '5.7.0', 'fr': 30, 'ip': 0, 'op': op, 'w': 512, 'h': 512, 'nm': name, 'ddd': 0, 'assets': [], 'layers': layers}


def scanning_json():
    green, light, amber = [0.18, 0.75, 0.44, 1], [0.8, 0.94, 0.86, 1], [1, 0.76, 0.03, 1]
    layers = [
        # beam glides top -> bottom -> top over the sheet (position y)
        _layer('scanner', [_rect(360, 14, 7, amber), _rect(360, 56, 10, amber, alpha=22)], ind=1,
               ks={'p': _anim([(0, [256, 150]), (60, [256, 362]), (120, [256, 150])])}),
    ]
    for i, (w, y) in enumerate([(190, 150), (240, 202), (150, 254), (200, 306), (120, 358)]):
        # each text line reveals (scale-x) as the beam passes, then resets
        t0 = 8 + i * 8
        layers.append(_layer('lines', [_rect(w, 18, 9, green, pos=(w / 2, 0))], pos=(160, y), ind=2 + i,
                             ks={'s': _anim([(0, [0, 100, 100]), (t0, [0, 100, 100]), (t0 + 20, [100, 100, 100]), (112, [100, 100, 100]), (120, [0, 100, 100])])}))
    layers += [
        _layer('full', [_rect(260, 340, 26, light)], ind=8),
        _layer('background', [_rect(400, 440, 48, green, alpha=35)], ind=9),
    ]
    return _lottie(layers, 'scanning')


def fingerprint_json():
    teal, light = [0.18, 0.75, 0.44, 1], [0.8, 0.94, 0.86, 1]

    def ring(r, color, animated, idx):
        e = _anim([(0, 0), (50, 72), (100, 72), (120, 0)]) if animated else _static(72)
        o = _anim([(0, -90), (120, 270)]) if animated else _static(-90 + idx * 40)
        return {'ty': 'gr', 'it': [
            {'ty': 'el', 'd': 1, 's': _static([r * 2, r * 2]), 'p': _static([0, 0])},
            {'ty': 'tm', 's': _static(0), 'e': e, 'o': o, 'm': 1},
            {'ty': 'st', 'c': _static(color), 'o': _static(100), 'w': _static(15), 'lc': 2, 'lj': 2},
            _tr()]}
    radii = [34, 66, 98, 130, 162]
    back = _layer('back', [ring(r, light, False, i) for i, r in enumerate(radii)], ind=2)
    front = _layer('front', [ring(r, teal, True, i) for i, r in enumerate(radii)], ind=1)
    return _lottie([front, back], 'fingerprint')


def write_lottie(name, data):
    out = ROOT / 'app/assets/lottie'
    out.mkdir(parents=True, exist_ok=True)
    manifest = {'version': '1.0', 'generator': 'dastavez brand generator', 'animations': [{'id': name, 'speed': 1, 'loop': True}]}
    with zipfile.ZipFile(out / f'{name}.lottie', 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json', json.dumps(manifest))
        z.writestr(f'animations/{name}.json', json.dumps(data, separators=(',', ':')))


def main():
    for key in APPS:
        write_android_vectors(key)
        write_android_png(key)
        write_ios(key)
        write_store(key)
    save(filter_preview(), ROOT / 'app/assets/images/filter_color.png', flatten=True)
    sponsor_icons()
    write_lottie('scanning', scanning_json())
    write_lottie('fingerprint', fingerprint_json())
    print('brand assets generated')


if __name__ == '__main__':
    main()
