import logging
from pathlib import Path

from .grouping import GroupBuilder
from .layout import LayoutEngine
from .drawio import DrawIOExporter

logger = logging.getLogger(__name__)


class ERDGenerator:

    def __init__(self, output_dir: Path):

        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.layout_engine = LayoutEngine()
        self.exporter = DrawIOExporter()

    def generate_group(
        self,
        group,
    ):
        """
        Generate one DrawIO diagram file for one logical group.
        """

        logger.info("Generating '%s'...", group.name)

        diagram = self.layout_engine.generate(group)
        return diagram

    def generate_all(
        self,
        tables,
        file_name
    ):
        """
        Generate one DrawIO file per logical group.
        """

        builder = GroupBuilder(tables)

        groups = builder.build()

        logger.info(
            "Generating %d logical groups...",
            len(groups),
        )

        diagrams = []
        for group in groups.values():

            diagram = self.generate_group(group)
            diagrams.append(diagram)

        output_file = self.output_dir / f"{file_name}.drawio"

        self.exporter.export(
            diagrams,
            output_file,
        )

        logger.info("Generated %s", output_file.name)
        logger.info("Generation completed.")