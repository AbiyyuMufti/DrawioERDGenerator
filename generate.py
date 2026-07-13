import logging
from pathlib import Path

from erd.generator import ERDGenerator
from erd.parser import MetadataParser


logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s",
)

logger = logging.getLogger(__name__)


def main():

    parser = MetadataParser(
        input_dir=Path("input")
    )

    tables = parser.parse()

    parser.validate()

    generator = ERDGenerator(
        output_dir=Path("output")
    )

    generator.generate_all(
        tables,
        file_name="OEE_Complete_ERD"
    )


if __name__ == "__main__":
    main()