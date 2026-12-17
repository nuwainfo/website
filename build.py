"""Build the corporate snapshot or the separate editorial candidate."""

import argparse

from build_snapshot import build as buildSnapshot
from build_editorial import build as buildEditorial


def main():
    parser = argparse.ArgumentParser(description='Nuwa website builder')
    parser.add_argument('--mode', choices=('snapshot', 'editorial'), default='snapshot')
    parser.add_argument('--production', action='store_true',
                        help='Prepare production metadata; deployment remains separate')
    args = parser.parse_args()

    if args.mode == 'editorial':
        if args.production:
            parser.error('Production metadata is supported for the corporate snapshot only')
        buildEditorial()
        return

    buildSnapshot(production=args.production)


if __name__ == '__main__':
    main()
