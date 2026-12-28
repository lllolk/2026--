"""Strictly decode protocol images and check hashes without changing any data."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageFile

def inspect_image(path, expected):
    result = {'file': str(path), 'hash_matches_protocol': None, 'decode_ok': False}
    try:
        sha = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                sha.update(chunk)
        result['sha256'] = sha.hexdigest()
        result['hash_matches_protocol'] = sha.hexdigest() == expected
        with Image.open(path) as im:
            im.load()
            im.convert('RGB').load()
        result['decode_ok'] = True
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        result['error'] = f'{type(exc).__name__}: {exc}'
    return result

def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, default=root/'Dataset')
    parser.add_argument('--protocol', type=Path, default=root/'runs/protocol_v2.json')
    parser.add_argument('--out', type=Path, default=root/'runs/image_check.json')
    args = parser.parse_args()
    ImageFile.LOAD_TRUNCATED_IMAGES = False
    protocol = json.loads(args.protocol.read_text(encoding='utf-8'))
    issues = []
    hashes = protocol['image_sha256']
    for index, (name, expected) in enumerate(sorted(hashes.items()), 1):
        result = inspect_image(args.dataset/name, expected)
        if not result['decode_ok'] or not result['hash_matches_protocol']:
            issues.append(result)
            print(json.dumps(result, ensure_ascii=False), flush=True)
        if index % 100 == 0:
            print(f'Checked {index}/{len(hashes)}', flush=True)
    report = {'protocol': str(args.protocol), 'checked': len(hashes), 'issues': issues}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Checked {len(hashes)} images; issues={len(issues)}; report={args.out}', flush=True)
    raise SystemExit(1 if issues else 0)

if __name__ == '__main__':
    main()
