# TODO: SHOULD BE CONFIGURABLE LATER ON FOR GENERIC USAGE

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_DIR = PROJECT_ROOT / "input"

OUTPUT_DIR = PROJECT_ROOT / "output"


COLORS = {
    "master": "#FCE5CD",
    "business": "#D9EAD3",
    "admin": "#F4CCCC",
    "mms": "#D9EAF7",
    "generic": "#E4D7F5",
    "default": "#FFFFFF",
}

PAGE_WIDTH = 1600

PAGE_HEIGHT = 1200

TABLE_WIDTH = 260

HEADER_HEIGHT = 30

ROW_HEIGHT = 24

FONT_SIZE = 12

HORIZONTAL_SPACING = 80

VERTICAL_SPACING = 60

LEFT_MARGIN = 40

TOP_MARGIN = 40