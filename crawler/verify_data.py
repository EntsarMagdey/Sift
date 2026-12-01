"""Offline handoff check. Run: py verify_data.py --limit 10 or --limit 3000."""
import argparse
import json
from pathlib import Path
from crawler import config
from crawler import storage
from crawler import url_tools
from crawler import page_checks


def verify(data_folder, target, real_language=True):
    root = Path(data_folder)
    records = storage.load_metadata(str(root))
    errors = []
    ids, urls, hashes, files = set(), set(), set(), set()
    path = root / config.METADATA_FILENAME
    if not path.is_file():
        errors.append('metadata.jsonl is missing')
    else:
        with path.open('rb') as stream:
            for number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    if not isinstance(json.loads(line.decode('utf-8')), dict):
                        raise ValueError('not a record')
                except ValueError:
                    errors.append('Malformed metadata line ' + str(number))
    for r in records:
        try:
            doc_id = r['doc_id']
            if type(doc_id) is not int or doc_id < 1:
                raise ValueError('invalid doc_id')
            url, digest = r['url'], r['content_hash']
            relative = 'html/doc_{:05d}.html'.format(doc_id)
            if r['html_file'] != relative or not url_tools.is_valid_url(url):
                raise ValueError('invalid URL or HTML path')
            if doc_id in ids or url in urls or digest in hashes:
                raise ValueError('duplicate ID, URL or content hash')
            ids.add(doc_id); urls.add(url); hashes.add(digest); files.add(relative)
            if r['language'] != 'en' or not config.MIN_LANGUAGE_PROBABILITY <= r['language_probability'] <= 1 or r['http_status'] != 200:
                raise ValueError('invalid language or HTTP status')
            data = (root / relative).read_bytes()
            if len(data) != r['html_bytes']:
                raise ValueError('file size mismatch')
            if real_language:
                check = page_checks.check_page(data.decode('utf-8'))
                if not check['accepted'] or check['content_hash'] != digest:
                    raise ValueError('page/language/hash recheck failed')
        except (KeyError, TypeError, ValueError, OSError) as error:
            errors.append('Record ' + str(r.get('doc_id', '?')) + ': ' + str(error))
    actual_files = {p.relative_to(root).as_posix() for p in (root / config.HTML_SUBFOLDER).glob('*.html')}
    if actual_files != files:
        errors.append('HTML files and metadata do not match (missing or orphan HTML)')
    if not (root / config.ATTRIBUTION_FILENAME).is_file():
        errors.append('Attribution file missing')
    if len(records) < target:
        errors.append('Target not reached')
    print('Metadata records:', len(records), '| Unique IDs:', len(ids), '| Unique URLs:', len(urls), '| Unique hashes:', len(hashes), '| HTML files:', len(actual_files))
    for error in errors[:25]:
        print('ERROR:', error)
    if len(errors) > 25:
        print('Additional errors:', len(errors) - 25)
    print('PASS' if not errors else 'FAIL', '- target:', target)
    return not errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Verify saved Wikipedia dataset offline')
    parser.add_argument('--limit', type=int, default=config.TARGET_ACCEPTED_PAGES)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error('--limit must be positive')
    try:
        raise SystemExit(0 if verify(config.DATA_FOLDER, args.limit) else 1)
    except RuntimeError as error:
        print(error)
        raise SystemExit(1)
