#!/bin/sh
# The whole show with captions and no voices. Needs only Python. Costs nothing.
cd "$(dirname "$0")" && LINDA_SILENT=1 python3 -m parlour.server
