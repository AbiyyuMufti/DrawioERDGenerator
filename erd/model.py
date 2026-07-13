from dataclasses import dataclass, field

from erd.config import TABLE_WIDTH


@dataclass
class Column:

    # Basic Information
    name: str
    data_type: str
    ordinal_position: int

    # SQL Definition
    nullable: bool
    default: str | None = None

    character_maximum_length: int | None = None
    numeric_precision: int | None = None
    numeric_scale: int | None = None

    # Constraints
    is_primary_key: bool = False
    is_foreign_key: bool = False
    is_unique: bool = False

    @property
    def formatted_data_type(self) -> str:

        datatype = self.data_type

        if self.character_maximum_length is not None:
            return f"{datatype}({self.character_maximum_length})"

        if self.numeric_precision is not None:

            if self.numeric_scale is not None:
                return f"{datatype}({self.numeric_precision},{self.numeric_scale})"

            return f"{datatype}({self.numeric_precision})"

        return datatype    

@dataclass
class ForeignKey:

    source_schema: str
    source_table: str
    source_column: str

    target_schema: str
    target_table: str
    target_column: str

    constraint_name: str


@dataclass
class UniqueConstraint:
    constraint_name: str
    columns: list[str]


@dataclass
class Table:
    name: str
    schema: str

    responsibility: str = ""

    groups: list[str] = field(default_factory=list)

    columns: dict[str, Column] = field(default_factory=dict)

    primary_keys: list[str] = field(default_factory=list)

    foreign_keys: list[ForeignKey] = field(default_factory=list)

    unique_constraints: list[UniqueConstraint] = field(default_factory=list)

    @property
    def is_external(self) -> bool:
        return self.schema != "oee"

    @property
    def color_group(self) -> str:

        if self.schema == "mms":
            return "mms"

        if self.schema == "generic":
            return "generic"

        if self.responsibility.lower().startswith("master"):
            return "master"

        if self.responsibility.lower().startswith("business"):
            return "business"

        if self.responsibility.lower().startswith("admin"):
            return "admin"

        return "default"
    
    def get_column(self, name: str) -> Column:
        return self.columns[name]

    @property
    def ordered_columns(self) -> list[Column]:
        return sorted(
            self.columns.values(),
            key=lambda c: c.ordinal_position
        )

    @property
    def height(self) -> int:
        from .config import HEADER_HEIGHT, ROW_HEIGHT
        return HEADER_HEIGHT + ROW_HEIGHT * len(self.columns)

@dataclass
class Group:
    name: str

    # Tables that belong to this logical group
    tables: dict[str, Table] = field(default_factory=dict)

    # Referenced tables outside the group
    referenced_tables: dict[str, Table] = field(default_factory=dict)

    @property
    def all_tables(self) -> dict[str, Table]:
        return {
            **self.tables,
            **self.referenced_tables
        }
    
@dataclass
class TableLayout:

    table: Table

    x: int = 0
    y: int = 0

    width: int = TABLE_WIDTH
    height: int = 0

    is_reference: bool = False

    @property
    def id(self):
        return f"{self.table.schema}.{self.table.name}"

@dataclass
class Diagram:
    group: Group

    tables: list[TableLayout] = field(default_factory=list)

    width: int = 1600
    height: int = 1200