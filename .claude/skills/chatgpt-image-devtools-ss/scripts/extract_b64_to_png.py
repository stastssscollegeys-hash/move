#!/usr/bin/env python3
"""
extract_b64_to_png.py

Chrome DevTools MCP の evaluate_script レスポンスが大きすぎて
tool-results/*.txt に保存された場合、そこから base64 を抽出して PNG に書き出す。

Usage:
    python extract_b64_to_png.py --input <tool-result-path> --output <output.png>
    python extract_b64_to_png.py --input <tool-result-path> --output <output.png> --key b64
"""
import argparse
import base64
import json
import re
import sys
from pathlib import Path


def extract(input_path: Path, output_path: Path, key: str = 'b64') -> int:
    if not input_path.exists():
        print(f'ERROR: input file not found: {input_path}', file=sys.stderr)
        return 1

    raw = input_path.read_text(encoding='utf-8')

    # 1. JSON 全体としてパース可能ならそこから取り出す
    try:
        data = json.loads(raw)
        if isinstance(data, list) and len(data) > 0 and 'text' in data[0]:
            text = data[0]['text']
        else:
            text = raw
    except (json.JSONDecodeError, KeyError, TypeError):
        text = raw

    # 2. "key":"<b64>" を正規表現で抽出（巨大文字列対応）
    pattern = rf'"{re.escape(key)}":"([A-Za-z0-9+/=]+)"'
    m = re.search(pattern, text)
    if not m:
        print(f'ERROR: key "{key}" not found in input', file=sys.stderr)
        return 2

    try:
        img_bytes = base64.b64decode(m.group(1))
    except Exception as e:
        print(f'ERROR: base64 decode failed: {e}', file=sys.stderr)
        return 3

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(img_bytes)
    print(f'Saved: {len(img_bytes)} bytes -> {output_path}')
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description='Extract base64 image from MCP tool result and save as PNG')
    parser.add_argument('--input', required=True, help='Path to tool-result txt file (containing base64)')
    parser.add_argument('--output', required=True, help='Output PNG path')
    parser.add_argument('--key', default='b64', help='JSON key holding the base64 string (default: b64)')
    args = parser.parse_args()

    return extract(Path(args.input), Path(args.output), args.key)


if __name__ == '__main__':
    sys.exit(main())
