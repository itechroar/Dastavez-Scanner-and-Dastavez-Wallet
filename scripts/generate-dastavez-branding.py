#!/usr/bin/env python3
"""Generates the Dastavez icons for both apps from one shape definition.

usage (from the repo root): python3 scripts/generate-dastavez-branding.py
needs: rsvg-convert, Pillow
Writes: Android vectors + launcher/legacy icons, iOS app icons + logos, fastlane store icons and
feature graphics, and master SVG/PNG files in graphics/dastavez.
"""
import io
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RES = 'App_Resources/{app}/Android/src/main/res'
IOS = 'App_Resources/{app}/iOS'
STORE = 'fastlane/metadata/com.akylas.{app}/android'
MASTER = ROOT / 'graphics/dastavez'


def rrect(x, y, w, h, r):
    return (f'M{x + r},{y}H{x + w - r}A{r},{r} 0 0 1 {x + w},{y + r}V{y + h - r}A{r},{r} 0 0 1 {x + w - r},{y + h}'
            f'H{x + r}A{r},{r} 0 0 1 {x},{y + h - r}V{y + r}A{r},{r} 0 0 1 {x + r},{y}Z')


# Shapes live in a 100x100 space. Each shape: (path, fill, stroke, stroke_width, color_role, rotation)
# color roles are resolved per palette so light, night and monochrome all come from here.
APPS = {
    'documentscanner': {
        'name': 'Dastavez Scanner',
        'taglines': {'en-US': 'Scan. Enhance. Share.', 'fr-FR': 'Scanner. Améliorer. Partager.'},
        'shapes': [
            ('M34,24H58L70,36V72A4,4 0 0 1 66,76H34A4,4 0 0 1 30,72V28A4,4 0 0 1 34,24Z', 'doc', None, 0, 0),
            ('M58,24V32A4,4 0 0 0 62,36H70Z', 'fold', None, 0, 0),
            (rrect(37, 41, 26, 4, 2), 'line', None, 0, 0),
            (rrect(37, 49, 26, 4, 2), 'line', None, 0, 0),
            (rrect(37, 66, 14, 4, 2), 'line', None, 0, 0),
            ('M20,59H80', None, 'beam', 4.2, 0),
        ],
        'light': {'bg': '#0E7C86', 'doc': '#FFFFFF', 'fold': '#BFE3E6', 'line': '#9CCFD3', 'beam': '#FFB82B'},
        'night': {'bg': '#06262A', 'doc': '#E6F4F5', 'fold': '#9ACBD0', 'line': '#6FA9AE', 'beam': '#FFB82B'},
        'dark_icon': {'bg': '#06262A', 'doc': '#E6F4F5', 'fold': '#9ACBD0', 'line': '#6FA9AE', 'beam': '#FFB82B'},
    },
    'cardwallet': {
        'name': 'Dastavez Wallet',
        'taglines': {'en-US': 'Cards. Codes. Passes.', 'fr-FR': 'Cartes. Codes. Passes.'},
        'shapes': [
            (rrect(22, 26, 56, 36, 7), 'back', None, 0, -12),
            (rrect(24, 38, 56, 36, 7), 'doc', None, 0, 0),
            (rrect(24, 44, 56, 6, 0), 'fold', None, 0, 0),
            (rrect(30, 57, 12, 9, 2.5), 'beam', None, 0, 0),
            (rrect(48, 59, 24, 4, 2), 'line', None, 0, 0),
        ],
        'light': {'bg': '#4338CA', 'doc': '#FFFFFF', 'fold': '#C7C9F5', 'line': '#C7C9F5', 'beam': '#FFB82B', 'back': '#A5ABF5'},
        'night': {'bg': '#14123A', 'doc': '#E8E6FA', 'fold': '#9A97D9', 'line': '#9A97D9', 'beam': '#FFB82B', 'back': '#6C68C8'},
        'dark_icon': {'bg': '#14123A', 'doc': '#E8E6FA', 'fold': '#9A97D9', 'line': '#9A97D9', 'beam': '#FFB82B', 'back': '#6C68C8'},
    },
}


def shapes_svg(app, palette, mono=False):
    out = []
    for path, fill, stroke, width, rotation in APPS[app]['shapes']:
        attrs = f'd="{path}"'
        if mono:
            # themed icons use a single colour: outline for fills, solid for strokes
            attrs += ' fill="none" stroke="#000000" stroke-width="3" stroke-linejoin="round"' if fill else f' fill="none" stroke="#000000" stroke-width="{width}" stroke-linecap="round"'
        elif fill:
            attrs += f' fill="{palette[fill]}"'
        else:
            attrs += f' fill="none" stroke="{palette[stroke]}" stroke-width="{width}" stroke-linecap="round"'
        node = f'<path {attrs}/>'
        out.append(f'<g transform="rotate({rotation} 50 50)">{node}</g>' if rotation else node)
    return ''.join(out)


def icon_svg(app, palette, size, shape='square'):
    bg = palette['bg']
    if shape == 'round':
        background = f'<circle cx="54" cy="54" r="54" fill="{bg}"/>'
    elif shape == 'none':
        background = ''
    elif shape == 'rounded':
        background = f'<rect width="108" height="108" rx="26" fill="{bg}"/>'
    else:
        background = f'<rect width="108" height="108" fill="{bg}"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 108 108">{background}'
            f'<g transform="translate(7 7) scale(.94)">{shapes_svg(app, palette)}</g></svg>')


def render(svg, size=None):
    args = ['rsvg-convert']
    if size:
        args += ['-w', str(size), '-h', str(size)]
    data = subprocess.run(args, input=svg.encode(), capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(data)).convert('RGBA')


def save_png(image, path, opaque=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if opaque:
        flat = Image.new('RGB', image.size, '#000000')
        flat.paste(image, mask=image.split()[3])
        image = flat
    image.save(path, 'PNG', optimize=True)


def android_vector(app, palette, mono=False, splash=False):
    lines = []
    for path, fill, stroke, width, rotation in APPS[app]['shapes']:
        if mono:
            color = '#FF000000'
            if fill:
                body = f'android:pathData="{path}" android:strokeColor="{color}" android:strokeWidth="3" android:strokeLineJoin="round"'
            else:
                body = f'android:pathData="{path}" android:strokeColor="{color}" android:strokeWidth="{width}" android:strokeLineCap="round"'
        elif fill:
            body = f'android:pathData="{path}" android:fillColor="{palette[fill]}"'
        else:
            body = f'android:pathData="{path}" android:strokeColor="{palette[stroke]}" android:strokeWidth="{width}" android:strokeLineCap="round"'
        node = f'    <path\n        {body.replace(" android:", chr(10) + "        android:")}/>'
        if rotation:
            node = f'    <group android:rotation="{rotation}" android:pivotX="50" android:pivotY="50">\n{node}\n    </group>'
        lines.append(node)
    shapes = '\n'.join(lines)
    if splash:
        return (f'<vector xmlns:android="http://schemas.android.com/apk/res/android"\n    android:width="100dp"\n    android:height="100dp"\n'
                f'    android:viewportWidth="100"\n    android:viewportHeight="100">\n'
                f'    <path\n        android:pathData="{rrect(0, 0, 100, 100, 22.37)}"\n        android:fillColor="{palette["bg"]}"/>\n'
                f'  <group android:translateX="7.5" android:translateY="7.5" android:scaleX="0.85" android:scaleY="0.85">\n{shapes}\n  </group>\n</vector>\n')
    return (f'<vector xmlns:android="http://schemas.android.com/apk/res/android"\n    android:width="108dp"\n    android:height="108dp"\n'
            f'    android:viewportWidth="108"\n    android:viewportHeight="108">\n'
            f'  <group android:translateX="7" android:translateY="7" android:scaleX="0.94" android:scaleY="0.94">\n{shapes}\n  </group>\n</vector>\n')


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def replace_color(path, name, value):
    text = path.read_text(encoding='utf-8')
    start = text.index(f'<color name="{name}">')
    end = text.index('</color>', start)
    path.write_text(text[:start] + f'<color name="{name}">{value}' + text[end:], encoding='utf-8')


def feature_graphic(app, tagline, palette):
    name = APPS[app]['name']
    icon = icon_svg(app, palette, 280, 'rounded').replace('<svg ', '<svg x="60" y="110" ')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="500" viewBox="0 0 1024 500">'
           f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{palette["bg"]}"/>'
           f'<stop offset="1" stop-color="#000000" stop-opacity=".45"/></linearGradient></defs>'
           f'<rect width="1024" height="500" fill="{palette["bg"]}"/><rect width="1024" height="500" fill="url(#g)"/>'
           f'{icon}'
           f'<text x="372" y="240" font-family="DejaVu Sans, sans-serif" font-weight="700" font-size="58" fill="#FFFFFF">{name}</text>'
           f'<text x="374" y="296" font-family="DejaVu Sans, sans-serif" font-size="32" fill="{palette["beam"]}">{tagline}</text>'
           f'<rect x="374" y="326" width="120" height="6" rx="3" fill="{palette["beam"]}" opacity=".7"/></svg>')
    return render(svg)


def mono_svg(app):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 108 108">'
            f'<g transform="translate(7 7) scale(.94)">{shapes_svg(app, APPS[app]["light"], mono=True)}</g></svg>')


def write_graphics(app, spec):
    """Replaces the root graphics/ artwork (store PNGs and SVG variants) for one app."""
    graphics = ROOT / 'graphics'
    light, night = spec['light'], spec['night']
    scanner = app == 'documentscanner'
    stem = 'documentscanner' if scanner else 'cardwallet'
    svgs = {
        f'icon_{stem}.svg': icon_svg(app, light, 1024, 'rounded'),
        f'icon_{stem}_dark.svg': icon_svg(app, night, 1024, 'rounded'),
        f'icon_{stem}_transparent.svg': icon_svg(app, light, 1024, 'none'),
        f'icon_{stem}_monochrome.svg': mono_svg(app),
        f'{stem}-icon.svg': icon_svg(app, light, 1024, 'rounded'),
    }
    for name, svg in svgs.items():
        write(graphics / name, svg)
    save_png(render(icon_svg(app, light, 1024, 'square')), graphics / ('appstore.png' if scanner else 'appstore_cardwallet.png'), opaque=True)
    save_png(render(icon_svg(app, light, 512, 'square')), graphics / ('icon.png' if scanner else 'icon_cardwallet.png'), opaque=True)
    if scanner:
        save_png(render(icon_svg(app, light, 512, 'square')), graphics / 'ic_launcher-playstore.png', opaque=True)
        save_png(render(icon_svg(app, light, 512, 'rounded')), graphics / 'logo.png')
        save_png(feature_graphic(app, spec['taglines']['en-US'], light), graphics / 'featureGraphic.png', opaque=True)


def main():
    for app, spec in APPS.items():
        light, night = spec['light'], spec['night']
        res, ios, store = ROOT / RES.format(app=app), ROOT / IOS.format(app=app), ROOT / STORE.format(app=app)
        is_webp = app == 'cardwallet'

        # Android adaptive vectors (light, night, monochrome, splash) and background colours
        write(res / 'drawable/ic_launcher_foreground.xml', android_vector(app, light))
        write(res / 'drawable-night/ic_launcher_foreground.xml', android_vector(app, night))
        write(res / 'drawable/icon_monochrome.xml', android_vector(app, light, mono=True))
        write(res / 'drawable-anydpi-v21/icon_monochrome.xml', android_vector(app, light, mono=True))
        write(res / 'drawable/splash_icon.xml', android_vector(app, light, splash=True))
        replace_color(res / 'values/colors.xml', 'icon_background', light['bg'])
        replace_color(res / 'values-night/colors.xml', 'icon_background', night['bg'])

        # legacy launcher icons
        for density, size in {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192}.items():
            for suffix, shape in (('', 'rounded'), ('_round', 'round')):
                image = render(icon_svg(app, light, size * 4, shape)).resize((size, size), Image.LANCZOS)
                target = res / f'mipmap-{density}/ic_launcher{suffix}'
                if is_webp:
                    image.save(target.with_suffix('.webp'), 'WEBP', lossless=True)
                else:
                    save_png(image, target.with_suffix('.png'))
        # in-app / store sized icons
        for density, size in {'ldpi': 96, 'mdpi': 128, 'hdpi': 192, 'xhdpi': 256, 'xxhdpi': 384, 'xxxhdpi': 512}.items():
            save_png(render(icon_svg(app, light, size, 'square')), res / f'drawable-{density}/icon.png')

        # iOS
        save_png(render(icon_svg(app, light, 1024, 'square')), ios / 'Assets.xcassets/AppIcon.appiconset/1024.png', opaque=True)
        save_png(render(icon_svg(app, spec['dark_icon'], 1024, 'square')), ios / 'Assets.xcassets/AppIcon.appiconset/1024-dark.png', opaque=True)
        for name, size in {'icon': 170, 'icon@2x': 341, 'icon@3x': 512}.items():
            save_png(render(icon_svg(app, light, size, 'square')), ios / f'{name}.png', opaque=True)
        for name, size in {'logo': 120, 'logo@2x': 240, 'logo@3x': 360}.items():
            save_png(render(icon_svg(app, light, size, 'rounded')), ios / f'{name}.png')

        # store assets
        save_png(render(icon_svg(app, light, 512, 'square')), store / 'en-US/images/icon.png', opaque=True)
        for locale, tagline in spec['taglines'].items():
            save_png(feature_graphic(app, tagline, light), store / f'{locale}/images/featureGraphic.png', opaque=True)

        # masters for the README and design work
        write(MASTER / f'dastavez-{"scanner" if app == "documentscanner" else "wallet"}-icon.svg', icon_svg(app, light, 1024, 'rounded'))
        save_png(render(icon_svg(app, light, 512, 'rounded')), MASTER / f'dastavez-{"scanner" if app == "documentscanner" else "wallet"}-icon.png')
        write_graphics(app, spec)
        print(f'{app}: done')


if __name__ == '__main__':
    main()
