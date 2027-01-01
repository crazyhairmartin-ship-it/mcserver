"""Tells the server the names of the owners of Reece's pets, so the tooltip doesn't say "Owner: ???".

Run it while the server is STOPPED: it reads usernamecache.json when it starts and writes its own copy over it later.
Once is enough, until an owner in reece_pets.js changes."""
import json
import re
from pathlib import Path

PACK = Path(__file__).resolve().parents[2]
CACHE = PACK.parent / 'server' / 'data' / 'usernamecache.json'
SCRIPTS = PACK / 'kubejs' / 'server_scripts'


def owner_id(name):  # as reecePetOwner in reece_pets.js
    return '52656563-6500-4000-8000-' + name.encode()[:6].hex().ljust(12, '0')


def main():
    homes = (SCRIPTS / 'reece_families.js').read_text(encoding='utf-8')
    surname = {}
    for line in re.findall(r"^  \{ name: .*beds:.*$", homes, re.M):
        names = re.findall(r"'([A-Z][a-z]+)'", line)
        surname.update({first: names[0] for first in names[1:]})
    owners = re.findall(r"kind: '\w+', family: \['(\w+)'", (SCRIPTS / 'reece_pets.js').read_text(encoding='utf-8'))
    cache = json.loads(CACHE.read_text(encoding='utf-8'))
    for first in owners:
        cache[owner_id(first)] = 'Mother Rue' if first == 'Rue' else f'{first} {surname[first]}'
        print(owner_id(first), cache[owner_id(first)])
    CACHE.write_text(json.dumps(cache, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
