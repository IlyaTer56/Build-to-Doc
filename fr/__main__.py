"""Compact JSON/text query CLI for agents and humans."""
import argparse
import json
from .query import Build


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    p.add_argument('command', choices=['info', 'search', 'class', 'usages', 'configs', 'config', 'provenance', 'callers', 'callees'])
    p.add_argument('value', nargs='?')
    p.add_argument('--offset', type=int, default=0)
    p.add_argument('--length', type=int, default=8000)
    a = p.parse_args()
    with Build(a.build) as b:
        if a.command == 'info':
            r = b.info()
        elif a.command == 'configs':
            r = b.list_configs()
        else:
            if a.value is None:
                p.error('value is required')
            if a.command == 'config':
                r = b.read_config(a.value, a.offset, a.length)
            elif a.command in ('callers', 'callees'):
                r = getattr(b, a.command)(int(a.value, 0))
            else:
                method = {'search': 'search', 'class': 'get_class', 'usages': 'find_usages', 'provenance': 'config_details'}[a.command]
                r = getattr(b, method)(a.value)
        print(r if isinstance(r, str) else json.dumps(r, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
