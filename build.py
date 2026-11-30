#!/usr/bin/env python3
"""Generate auto/light/dark variants of the PocketBook Apps static site."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "build"


def html_variant(source: str, mode: str) -> str:
    suffix = "" if mode == "auto" else f"-{mode}"
    source = re.sub(r'<html class="([^"]*)"', lambda m: f'<html class="{mode} {m.group(1)}"'.replace('  ', ' ').strip(), source, count=1)
    # Add suffix to CSS and internal HTML links marked with AUTOLIGHTDARK.
    source = re.sub(r'(href="([^"]+\.(?:css|html))")\s+AUTOLIGHTDARK',
                    lambda m: m.group(1)[:-1].replace(m.group(2), re.sub(r'\.(css|html)$', suffix + r'.\1', m.group(2))) + '"', source)
    return source


def css_variant(source: str, mode: str) -> str:
    # Extract the selected palette from the marked blocks and substitute var() references.
    palette = {}
    marker = None
    for line in source.splitlines():
        mark = line.replace('/*', '').replace('*/', '').strip()
        if mark == 'START LIGHT': marker = 'light'; continue
        if mark == 'START DARK': marker = 'dark'; continue
        if mark in ('END LIGHT', 'END DARK'): marker = None; continue
        if marker == mode:
            match = re.match(r'\s*(--[-\w]+)\s*:\s*([^;]+);', line)
            if match: palette[match.group(1)] = match.group(2).strip()
    if not palette:
        return source
    for key, value in palette.items():
        source = source.replace(f'var({key})', value)
    # Remove palette variable blocks and dark media palette from forced versions.
    return source


def main():
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    # Copy static assets, if present; never fail because optional files are absent.
    for item in ROOT.iterdir():
        if item.name in ('build', '.github', 'build.py') or item.suffix == '.html' or item.name == 'css': continue
        dest = OUT / item.name
        if item.is_dir(): shutil.copytree(item, dest)
        else: shutil.copy2(item, dest)
    cssdir = ROOT / 'css'
    if cssdir.exists():
        (OUT / 'css').mkdir(exist_ok=True)
        for css in cssdir.glob('*.css'):
            text = css.read_text(encoding='utf-8')
            (OUT / 'css' / css.name).write_text(text, encoding='utf-8')
            for mode in ('light', 'dark'):
                variant = css_variant(text, mode)
                (OUT / 'css' / css.name.replace('.css', f'-{mode}.css')).write_text(variant, encoding='utf-8')
    for html in ROOT.glob('*.html'):
        text = html.read_text(encoding='utf-8')
        for mode in ('auto', 'light', 'dark'):
            filename = html.name if mode == 'auto' else html.name.replace('.html', f'-{mode}.html')
            (OUT / filename).write_text(html_variant(text, mode), encoding='utf-8')
    print(f"Build complete: {OUT}")

if __name__ == '__main__': main()
