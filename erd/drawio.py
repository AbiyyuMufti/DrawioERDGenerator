import logging
import uuid
from pathlib import Path
from xml.etree import ElementTree as ET
from .config import HEADER_HEIGHT, PAGE_HEIGHT, PAGE_WIDTH, ROW_HEIGHT
from .model import Column

logger = logging.getLogger(__name__)

class DrawIOExporter:

    def __init__(self):
        self.cell_ids = {}
        self.column_ids = {}

    # # ===== Public API =====
    def export(
        self,
        diagrams: list,
        output_file: Path,
    ):
        """
        Export a diagram to a DrawIO file.
        """
        mxfile = self._create_document()
        for diagram in diagrams:
            logger.info(
                "Exporting '%s'...",
                diagram.group.name,
            )

            self._create_page(
                mxfile,
                diagram,
            )

            ET.ElementTree(mxfile).write(
                output_file,
                encoding="utf-8",
                xml_declaration=True,
            )

            logger.info(
                "Saved to %s",
                output_file,
            )

    # # ===== XML =====
    def _create_document(self):
        """
        Create the DrawIO document.
        """

        return ET.Element(
            "mxfile",
            host="app.diagrams.net",
            version="26.0.11",
            agent="Digital OEE ERD Generator",
        )

    def _create_page(
        self,
        mxfile,
        diagram,
    ):
        """
        Create one DrawIO page.
        """

        page = ET.SubElement(
            mxfile,
            "diagram",
            id=self._id(),
            name=diagram.group.name,
        )

        model = ET.SubElement(
            page,
            "mxGraphModel",
            dx="1600",
            dy="900",
            grid="1",
            gridSize="10",
            guides="1",
            tooltips="1",
            connect="1",
            arrows="1",
            fold="1",
            page="1",
            pageScale="1",
            pageWidth=str(PAGE_WIDTH),
            pageHeight=str(PAGE_HEIGHT),
            math="0",
            shadow="0",
        )

        root = self._create_root(model)

        self._render_tables(
            root,
            diagram,
        )

        self._render_relationships(
            root,
            diagram,
        )

    def _create_root(
        self,
        model,
    ):
        """
        Create the DrawIO root element.
        """

        root = ET.SubElement(
            model,
            "root",
        )

        ET.SubElement(
            root,
            "mxCell",
            id="0",
        )

        ET.SubElement(
            root,
            "mxCell",
            id="1",
            parent="0",
        )

        return root

    # # ===== Rendering =====
    def _render_tables(
        self,
        root,
        diagram,
    ):

        self.cell_ids.clear()
        self.column_ids.clear()

        for layout in diagram.tables:
            self._render_table(root, layout)

    def _render_table(self, root, layout):
        """
        Render one complete table.
        """

        table = layout.table

        table_id = self._id()

        self.cell_ids[layout.id] = table_id

        total_height = HEADER_HEIGHT + len(table.columns) * ROW_HEIGHT

        #
        # Table Body
        #

        body = self._cell(
            parent=root,
            id=table_id,
            style=self._get_table_style(table),
            vertex=True,
        )

        self._geometry(
            body,
            layout.x,
            layout.y,
            layout.width,
            total_height,
        )

        self._render_header(
            root,
            table_id,
            layout,
        )

        self._render_rows(
            root,
            table_id,
            layout,
        )

    def _render_header(
        self,
        root,
        table_id,
        layout,
    ):
        """
        Render the table header.
        """

        table = layout.table

        header = self._cell(
            parent=root,
            id=self._id(),
            value=table.name,
            style=self._get_header_style(table),
            vertex=True,
            parent_id=table_id,
        )

        self._geometry(
            header,
            # layout.x,
            0,
            # layout.y,
            0,
            layout.width,
            HEADER_HEIGHT,
        )

    def _render_rows(
        self,
        root,
        table_id,
        layout,
    ):
        """
        Render every column.
        """

        table = layout.table

        # y = layout.y + HEADER_HEIGHT
        y = HEADER_HEIGHT

        for column in table.ordered_columns:

            row = self._cell(
                parent=root,
                id=self._id(),
                value=self._column_text(column),
                style=self._get_row_style(column),
                vertex=True,
                parent_id=table_id,
            )
            
            key = (
                f"{table.schema}."
                f"{table.name}."
                f"{column.name}"
            )
            self.column_ids[key] = row.attrib["id"]

            self._geometry(
                row,
                # layout.x,
                0,
                y,
                layout.width,
                ROW_HEIGHT,
            )

            y += ROW_HEIGHT



    def _render_relationships(
        self,
        root,
        diagram,
    ):
        """
        Render all foreign key relationships.
        """
        layout_lookup = {
            layout.id: layout for layout in diagram.tables
        }

        relationship_count = 0

        for layout in diagram.tables:

            table = layout.table


            for fk in table.foreign_keys:

                source_key = (
                    f"{fk.source_schema}."
                    f"{fk.source_table}."
                    f"{fk.source_column}"
                )

                target_key = (
                    f"{fk.target_schema}."
                    f"{fk.target_table}."
                    f"{fk.target_column}"
                )

                source_layout = layout

                target_layout = layout_lookup.get(
                    f"{fk.target_schema}.{fk.target_table}"
                )

                source_id = self.column_ids.get(source_key)
                target_id = self.column_ids.get(target_key)

                if target_layout is None:
                    logger.warning(
                        "Target layout not found: %s",
                        target_key,
                    )
                    continue


                if source_id is None:
                    logger.warning(
                        "Source column not found: %s",
                        source_key,
                    )
                    continue

                if target_id is None:
                    logger.warning(
                        "Target column not found: %s",
                        target_key,
                    )
                    continue

                self._edge(
                    parent=root,
                    id=self._id(),
                    source=source_id,
                    target=target_id,
                    style=self._get_edge_style(
                        source_layout,
                        target_layout,                        
                    ),
                )

                relationship_count += 1

                logger.debug(
                    "%s.%s -> %s.%s",
                    fk.source_table,
                    fk.source_column,
                    fk.target_table,
                    fk.target_column,
                )

        logger.info(
            "Rendered %d relationships.",
            relationship_count,
        )

    # # ===== Styling =====
    def _get_table_style(self, table) -> str:
        """
        Style for the table body.
        """

        return (
            "shape=rectangle;"
            f"fillColor={self._table_color(table)};"
            "strokeColor=#404040;"
            "strokeWidth=1;"
            "rounded=0;"
            "whiteSpace=wrap;"
            "html=1;"
        )

    def _get_header_style(self, table) -> str:
        """
        Style for the table header.
        """

        return (
            "shape=rectangle;"
            f"fillColor={self._header_color(table)};"
            "strokeColor=#404040;"
            "strokeWidth=1;"
            "fontStyle=1;"
            "fontColor=#FFFFFF;"
            "align=left;"
            "spacingLeft=8;"
            "verticalAlign=middle;"
            "rounded=0;"
            "whiteSpace=wrap;"
            "html=1;"
        )
    
    def _get_row_style(self, column) -> str:
        """
        Style for one column row.
        """

        return (
            "shape=rectangle;"
            "fillColor=#FFFFFF;"
            "strokeColor=#D0D0D0;"
            "strokeWidth=1;"
            "align=left;"
            "spacingLeft=8;"
            "verticalAlign=middle;"
            "rounded=0;"
            "whiteSpace=wrap;"
            "html=1;"
        )
    
    def _get_edge_style(
        self,
        source_layout,
        target_layout,
    ) -> str:
        """
        Return a Draw.io edge style based on the relative
        position of the source and target tables.
        """

        dx = target_layout.x - source_layout.x
        dy = target_layout.y - source_layout.y

        #
        # Horizontal connection
        #

        if abs(dx) >= abs(dy):

            if dx >= 0:
                # Source -> Right
                exit_x = 1
                entry_x = 0
            else:
                # Source -> Left
                exit_x = 0
                entry_x = 1

            exit_y = 0.5
            entry_y = 0.5

        #
        # Vertical connection
        #

        else:

            exit_x = 0.5
            entry_x = 0.5

            if dy >= 0:
                # Source -> Bottom
                exit_y = 1
                entry_y = 0
            else:
                # Source -> Top
                exit_y = 0
                entry_y = 1

        return (
            "edgeStyle=orthogonalEdgeStyle;"
            "orthogonalLoop=1;"
            "jettySize=20;"
            "rounded=1;"
            "html=1;"
            "endArrow=ERmany;"
            "startArrow=ERone;"
            "strokeWidth=1.5;"
            "strokeColor=#404040;"
            f"exitX={exit_x};"
            f"exitY={exit_y};"
            f"entryX={entry_x};"
            f"entryY={entry_y};"
        )       

    def _table_color(self, table) -> str:
        """
        Background color of the table body.
        """

        if table.schema == "mms":
            return "#D6EAF8"      # Light Blue

        if table.schema == "generic":
            return "#E8DAEF"      # Light Purple

        responsibility = (table.responsibility or "").lower()

        if responsibility == "master":
            return "#FDEBD0"      # Light Orange

        if responsibility == "business":
            return "#D5F5E3"      # Light Green

        if responsibility == "admin":
            return "#F5B7B1"      # Light Red

        return "#FFFFFF"
    
    def _header_color(self, table) -> str:
        """
        Background color of the table header.
        """

        if table.schema == "mms":
            return "#5DADE2"

        if table.schema == "generic":
            return "#AF7AC5"

        responsibility = (table.responsibility or "").lower()

        if responsibility == "master":
            return "#F5B041"

        if responsibility == "business":
            return "#58D68D"

        if responsibility == "admin":
            return "#EC7063"

        return "#D5DBDB"

    # ===== Helpers =====

    def _column_text(
        self,
        column: Column,
    ) -> str:
        """
        Format a column label using HTML styling.
        """

        parts = []

        #
        # PK / FK Badge
        #

        if column.is_primary_key:
            parts.append('<font color="#D35400"><b>PK</b></font> ')
        elif column.is_foreign_key:
            parts.append('<font color="#2980B9"><b>FK</b></font> ')

        #
        # Column Name
        #

        parts.append(f"<b>{column.name}</b>")

        #
        # Data Type
        #
        parts.append(f' : <font color="#555555"><i>{column.formatted_data_type}</i></font>')

        #
        # Nullable
        #

        if not column.nullable:
            parts.append(' <font color="#888888">NOT NULL</font>')

        # #
        # # Default Value
        # #
        # if column.default:
        #     parts.append(
        #         f' <font color="#888888">DEFAULT {column.default}</font>'
        #     )

        return "".join(parts)

    def _cell(
        self,
        parent,
        id: str,
        value: str = "",
        style: str = "",
        vertex: bool = False,
        edge: bool = False,
        source: str = None,
        target: str = None,
        parent_id: str = "1",
    ):
        """
        Create a DrawIO mxCell.
        """

        attributes = {
            "id": id,
            "value": value,
            "style": style,
            "parent": parent_id,
        }

        if vertex:
            attributes["vertex"] = "1"

        if edge:
            attributes["edge"] = "1"

        if source is not None:
            attributes["source"] = source

        if target is not None:
            attributes["target"] = target

        return ET.SubElement(
            parent,
            "mxCell",
            **attributes
        )
    
    def _geometry(
        self,
        cell,
        x: int,
        y: int,
        width: int,
        height: int,
    ):
        """
        Add geometry to an mxCell.
        """

        return ET.SubElement(
            cell,
            "mxGeometry",
            x=str(x),
            y=str(y),
            width=str(width),
            height=str(height),
            **{"as": "geometry"},
        )
    
    def _edge(
        self,
        parent,
        id: str,
        source: str,
        target: str,
        style: str,
    ):
        """
        Create an edge between two cells.
        """

        cell = self._cell(
            parent=parent,
            id=id,
            style=style,
            edge=True,
            source=source,
            target=target,
        )

        ET.SubElement(
            cell,
            "mxGeometry",
            relative="1",
            **{"as": "geometry"},
        )

        return cell
    
    def _id(self) -> str:
        return uuid.uuid4().hex