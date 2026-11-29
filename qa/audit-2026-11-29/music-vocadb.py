"""Download public vocalist catalogs for conservative identity matching."""
import argparse
import concurrent.futures
import datetime as dt
import json
import math
from pathlib import Path
import threading
import time
import requests
import zipfile

OUT = Path(__file__).resolve().parent
LOCAL = threading.local()


def get(url, params):
    if not hasattr(LOCAL, 'session'):
        LOCAL.session = requests.Session()
        LOCAL.session.headers['User-Agent'] = 'Mozilla/5.0 (LuoTianyi-db public metadata audit)'
    last = None
    for attempt in range(3):
        try:
            response = LOCAL.session.get(url, params=params, timeout=45)
            response.raise_for_status()
            payload = response.json()
            return {'source_url': response.url, 'checked_at': dt.datetime.now(dt.timezone.utc).isoformat(), 'response': payload}
        except Exception as error:
            last = error
            time.sleep(attempt + 1)
    return {'source_url': url, 'params': params, 'error': str(last)}


def page(artist, start):
    path = OUT / f'music-vocadb-artist{artist}-start{start}.json'
    archive = OUT / 'music-vocadb-catalog.zip'
    if archive.exists():
        with zipfile.ZipFile(archive) as source:
            if path.name in source.namelist():
                return json.loads(source.read(path.name))
    if path.exists():
        data = json.loads(path.read_text(encoding='utf-8'))
        if 'response' in data:
            return data
    result = get('https://vocadb.net/api/songs', {
        'artistId[]': artist, 'maxResults': 100, 'start': start,
        'fields': 'Names,PVs,Artists,WebLinks', 'getTotalCount': 'true',
    })
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Artist {artist} start {start}: {len(result.get("response", {}).get("items", []))} records', flush=True)
    time.sleep(0.3)
    return result


def catalog(artist):
    first = page(artist, 0)
    count = first.get('response', {}).get('totalCount', 0)
    print(f'Artist {artist}: {count} songs, {math.ceil(count / 100)} pages', flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda start: page(artist, start), range(100, count, 100)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('artists', nargs='+', type=int)
    args = parser.parse_args()
    for artist in args.artists:
        catalog(artist)
