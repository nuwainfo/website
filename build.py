"""Build the Nuwa website; default is the faithful HTML snapshot."""
from __future__ import annotations
import argparse

def main():
    parser = argparse.ArgumentParser(description='Nuwa website builder')
    parser.add_argument('--mode', choices=('snapshot','editorial'), default='snapshot',
                        help='snapshot=faithful current site, editorial=proposed rewritten Markdown site')
    args = parser.parse_args()
    if args.mode == 'snapshot':
        from build_snapshot import build
        build()
    else:
        from build_editorial import build
        build()

if __name__ == '__main__': main()
