from pathlib import Path
import logging

import pandas as pd

from .model import Table, Column, ForeignKey, UniqueConstraint

logger = logging.getLogger(__name__)


class MetadataParser:

    def __init__(self, input_dir: Path):
        self.input_dir = Path(input_dir)
        self.tables: dict[str, Table] = {}

    def parse(self) -> dict[str, Table]:
        logger.info("Parsing metadata...")

        self._parse_tables()
        self._parse_columns()
        self._parse_primary_keys()
        self._parse_foreign_keys()
        self._parse_unique_constraints()
        self._parse_categorization()

        logger.info("Metadata parsing completed.")

        return self.tables

    # ------------------------------------------------------------------
    # TABLES
    # ------------------------------------------------------------------

    def _parse_tables(self):

        file = self.input_dir / "erd_tables.csv"

        logger.info("Reading %s", file.name)

        df = pd.read_csv(file)

        for _, row in df.iterrows():

            table = Table(
                name=row["table_name"],
                schema=row["table_schema"]
            )

            if table.name in self.tables:
                logger.warning(
                    "Duplicate table detected: %s.%s",
                    table.schema,
                    table.name
                )

            self.tables[table.name] = table

        logger.info("Loaded %d tables.", len(self.tables))

    # ------------------------------------------------------------------
    # COLUMNS
    # ------------------------------------------------------------------

    def _parse_columns(self):

        file = self.input_dir / "erd_columns.csv"

        logger.info("Reading %s", file.name)

        df = pd.read_csv(file)

        for _, row in df.iterrows():

            table_name = row["table_name"]

            if table_name not in self.tables:
                logger.warning(
                    "Table '%s' not found while adding column '%s'.",
                    table_name,
                    row["column_name"]
                )
                continue

            table = self.tables[table_name]

            column = Column(
                name=row["column_name"],
                data_type=row["data_type"],
                ordinal_position=int(row["ordinal_position"]),
                nullable=(row["is_nullable"] == "YES"),
                default=row["column_default"],

                character_maximum_length=self._to_int(row["character_maximum_length"]),
                numeric_precision=self._to_int(row["numeric_precision"]),
                numeric_scale=self._to_int(row["numeric_scale"]),
            )

            table.columns[column.name] = column

        logger.info("Columns loaded.")

    # ------------------------------------------------------------------
    # PRIMARY KEYS
    # ------------------------------------------------------------------

    def _parse_primary_keys(self):

        file = self.input_dir / "erd_primarykeys.csv"

        logger.info("Reading %s", file.name)

        df = pd.read_csv(file)

        for _, row in df.iterrows():

            table_name = row["table_name"]
            column_name = row["column_name"]

            if table_name not in self.tables:
                logger.warning(
                    "PK references missing table '%s'.",
                    table_name
                )
                continue

            table = self.tables[table_name]

            if column_name not in table.columns:
                logger.warning(
                    "PK column '%s.%s' not found.",
                    table_name,
                    column_name
                )
                continue

            table.primary_keys.append(column_name)

            table.columns[column_name].is_primary_key = True

        logger.info("Primary keys loaded.")

    # ------------------------------------------------------------------
    # FOREIGN KEYS
    # ------------------------------------------------------------------

    def _parse_foreign_keys(self):

        file = self.input_dir / "erd_foreignkeys.csv"

        logger.info("Reading %s", file.name)

        df = pd.read_csv(file)

        for _, row in df.iterrows():

            source_table = row["source_table"]
            source_column = row["source_column"]

            if source_table not in self.tables:
                logger.warning(
                    "FK source table '%s' not found.",
                    source_table
                )
                continue

            table = self.tables[source_table]

            fk = ForeignKey(
                source_schema=row["source_schema"],
                source_table=row["source_table"],
                source_column=row["source_column"],
                target_schema=row["target_schema"],
                target_table=row["target_table"],
                target_column=row["target_column"],
                constraint_name=row["constraint_name"],
            )

            table.foreign_keys.append(fk)

            if source_column in table.columns:
                table.columns[source_column].is_foreign_key = True
            else:
                logger.warning(
                    "FK column '%s.%s' not found.",
                    source_table,
                    source_column
                )

        logger.info("Foreign keys loaded.")

    # ------------------------------------------------------------------
    # UNIQUE CONSTRAINTS
    # ------------------------------------------------------------------

    def _parse_unique_constraints(self):

        file = self.input_dir / "erd_uniqueconstraints.csv"

        logger.info("Reading %s", file.name)

        df = pd.read_csv(file)

        grouped = df.groupby(
            ["table_name", "constraint_name"],
            sort=False
        )

        for (table_name, constraint_name), group in grouped:

            if table_name not in self.tables:
                logger.warning(
                    "Unique constraint '%s' references missing table '%s'.",
                    constraint_name,
                    table_name
                )
                continue

            table = self.tables[table_name]

            columns = group["column_name"].tolist()

            table.unique_constraints.append(
                UniqueConstraint(
                    constraint_name=constraint_name,
                    columns=columns
                )
            )

            for column_name in columns:

                if column_name in table.columns:
                    table.columns[column_name].is_unique = True
                else:
                    logger.warning(
                        "Unique constraint column '%s.%s' not found.",
                        table_name,
                        column_name
                    )

        logger.info("Unique constraints loaded.")

    # ------------------------------------------------------------------
    # CATEGORIZATION
    # ------------------------------------------------------------------

    def _parse_categorization(self):

        file = self.input_dir / "TableCategorization.csv"

        logger.info("Reading %s", file.name)

        df = pd.read_csv(file)

        for _, row in df.iterrows():

            table_name = row["Table Name"]

            if table_name not in self.tables:
                logger.warning(
                    "Categorization references unknown table '%s'.",
                    table_name
                )
                continue

            table = self.tables[table_name]

            table.responsibility = row["Responsibility"]
            groups_info = row["Group"]
            for gr in groups_info.split(","):
                group = gr.strip()
                table.groups.append(group)

        logger.info("Categorization loaded.")

    # ------------------------------------------------------------------
    # VALIDATION
    # ------------------------------------------------------------------

    def validate(self):

        logger.info("========== Validation ==========")

        logger.info("Tables               : %d", len(self.tables))

        logger.info(
            "Columns              : %d",
            sum(len(t.columns) for t in self.tables.values())
        )

        logger.info(
            "Primary Keys         : %d",
            sum(len(t.primary_keys) for t in self.tables.values())
        )

        logger.info(
            "Foreign Keys         : %d",
            sum(len(t.foreign_keys) for t in self.tables.values())
        )

        logger.info(
            "Unique Constraints   : %d",
            sum(len(t.unique_constraints) for t in self.tables.values())
        )

        missing_pk = [
            t.name
            for t in self.tables.values()
            if not t.primary_keys
        ]

        if missing_pk:
            logger.warning(
                "Tables without primary key: %s",
                ", ".join(missing_pk)
            )

        logger.info("Validation completed.")
    
    @staticmethod
    def _to_int(value):

        if pd.isna(value):
            return None

        return int(value)