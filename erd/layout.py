import logging

from .config import (
    TABLE_WIDTH,
    HEADER_HEIGHT,
    ROW_HEIGHT,
    LEFT_MARGIN,
    TOP_MARGIN,
    HORIZONTAL_SPACING,
    VERTICAL_SPACING,
)

from .model import Diagram, Group, Table, TableLayout

logger = logging.getLogger(__name__)


class LayoutEngine:

    def generate(self, group: Group) -> Diagram:

        logger.info(
            "Generating layout for '%s'",
            group.name,
        )

        #
        # Change this to switch layout
        #
        # return self._render_horizontal(group)

        return self._render_vertical(group)

    def _table_height(self, table: Table) -> int:

        return HEADER_HEIGHT + len(table.columns) * ROW_HEIGHT

    def _layout_reference_tables(
        self,
        diagram: Diagram,
        group: Group,
        start: int,
        direction: str = "bottom",
    ):
        """
        Layout referenced (external) tables.

        direction:
            - "bottom": Place tables horizontally below the owned tables.
            - "right": Place tables vertically to the right of the owned tables.
        """

        referenced_tables = sorted(
            group.referenced_tables.values(),
            key=lambda t: (
                t.schema,
                t.name,
            ),
        )

        if not referenced_tables:
            return

        if direction == "bottom":

            current_x = LEFT_MARGIN
            current_y = start

            for table in referenced_tables:

                table_height = self._table_height(table)

                diagram.tables.append(
                    TableLayout(
                        table=table,
                        x=current_x,
                        y=current_y,
                        width=TABLE_WIDTH,
                        height=table_height,
                        is_reference=True,
                    )
                )

                current_x += TABLE_WIDTH + HORIZONTAL_SPACING

        elif direction == "right":

            current_x = start
            current_y = TOP_MARGIN

            for table in referenced_tables:

                table_height = self._table_height(table)

                diagram.tables.append(
                    TableLayout(
                        table=table,
                        x=current_x,
                        y=current_y,
                        width=TABLE_WIDTH,
                        height=table_height,
                        is_reference=True,
                    )
                )

                current_y += table_height + VERTICAL_SPACING

        else:

            raise ValueError(
                f"Unknown layout direction '{direction}'. "
                "Expected 'bottom' or 'right'."
            )

        logger.info(
            "%d tables positioned.",
            len(diagram.tables),
        )

    def _render_horizontal(self, group: Group) -> Diagram:
        """
        Generate table positions for one logical group.
        """

        logger.info(
            "Generating layout for '%s'",
            group.name,
        )

        diagram = Diagram(group=group)

        #
        # Group owned tables by responsibility
        #

        responsibility_groups = {
            "master": [],
            "business": [],
            "admin": [],
            "": [],
        }

        owned_tables = sorted(
            group.tables.values(),
            key=lambda t: (
                (t.responsibility or "").lower(),
                t.name,
            ),
        )

        for table in owned_tables:

            responsibility = (table.responsibility or "").lower()

            if responsibility not in responsibility_groups:
                responsibility = ""

            responsibility_groups[responsibility].append(table)

        #
        # Layout owned tables
        #

        current_y = TOP_MARGIN

        for responsibility in ("", "business", "admin", "master"):

            tables = responsibility_groups[responsibility]

            if not tables:
                continue

            current_x = LEFT_MARGIN
            max_height = 0

            for table in tables:

                table_height = self._table_height(table)

                diagram.tables.append(
                    TableLayout(
                        table=table,
                        x=current_x,
                        y=current_y,
                        width=TABLE_WIDTH,
                        height=table_height,
                        is_reference=False,
                    )
                )

                current_x += TABLE_WIDTH + HORIZONTAL_SPACING

                max_height = max(max_height, table_height)

            current_y += max_height + VERTICAL_SPACING

        self._layout_reference_tables(
            diagram,
            group,
            current_y,
            direction="bottom",
        )

        return diagram

    def _render_vertical(self, group: Group) -> Diagram:
        """
        Layout tables vertically by responsibility.

        Each responsibility occupies one column.
        Tables belonging to the same responsibility are stacked vertically.
        """

        logger.info(
            "Generating vertical layout for '%s'",
            group.name,
        )

        diagram = Diagram(group=group)

        #
        # Group owned tables by responsibility
        #

        responsibility_groups = {
            "master": [],
            "business": [],
            "admin": [],
            "": [],
        }

        owned_tables = sorted(
            group.tables.values(),
            key=lambda t: (
                (t.responsibility or "").lower(),
                t.name,
            ),
        )

        for table in owned_tables:

            responsibility = (table.responsibility or "").lower()

            if responsibility not in responsibility_groups:
                responsibility = ""

            responsibility_groups[responsibility].append(table)

        #
        # Layout owned tables
        #

        current_x = LEFT_MARGIN
        max_bottom = TOP_MARGIN
        max_right = LEFT_MARGIN

        for responsibility in ("", "business", "admin", "master"):

            tables = responsibility_groups[responsibility]

            if not tables:
                continue

            current_y = TOP_MARGIN

            for table in tables:

                table_height = self._table_height(table)

                diagram.tables.append(
                    TableLayout(
                        table=table,
                        x=current_x,
                        y=current_y,
                        width=TABLE_WIDTH,
                        height=table_height,
                        is_reference=False,
                    )
                )

                current_y += table_height + VERTICAL_SPACING

            max_bottom = max(max_bottom, current_y)

            current_x += TABLE_WIDTH + HORIZONTAL_SPACING
            max_right = current_x


        #
        # Layout referenced tables below everything
        #

        self._layout_reference_tables(
            diagram,
            group,
            max_right,
            direction="right",
        )

        logger.info(
            "%d tables positioned.",
            len(diagram.tables),
        )

        return diagram