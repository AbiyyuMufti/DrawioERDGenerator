import logging

from .model import Column, Group, Table

logger = logging.getLogger(__name__)


class GroupBuilder:

    def __init__(self, tables: dict[str, Table]):

        self.tables = tables

    def build(self) -> dict[str, Group]:

        logger.info("Building logical groups...")

        groups: dict[str, Group] = {}

        # ---------------------------------------------------------
        # Step 1
        # Build groups from categorization
        # ---------------------------------------------------------

        for table in self.tables.values():

            for group_name in table.groups:

                if group_name not in groups:
                    groups[group_name] = Group(name=group_name)

                groups[group_name].tables[table.name] = table

        # ---------------------------------------------------------
        # Step 2
        # Add referenced tables
        # ---------------------------------------------------------

        for group in groups.values():

            for table in group.tables.values():

                for fk in table.foreign_keys:

                    # Ignore references to tables that are already
                    # inside this logical group.

                    if fk.target_table in group.tables:
                        continue

                    # Ignore duplicate references

                    if fk.target_table in group.referenced_tables:
                        continue

                    # If target table exists in metadata
                    # (same database)

                    if fk.target_table in self.tables:

                        group.referenced_tables[fk.target_table] = \
                            self.tables[fk.target_table]

                    else:

                        #
                        # External schema
                        #
                        placeholder = Table(
                            name=fk.target_table,
                            schema=fk.target_schema,
                        )

                        placeholder.columns[fk.target_column] = Column(
                            name=fk.target_column,
                            ordinal_position=1,
                            data_type="",
                            nullable=False,
                        )

                        placeholder.columns[fk.target_column].is_primary_key = True

                        group.referenced_tables[
                            placeholder.name
                        ] = placeholder

        logger.info(
            "Built %d logical groups.",
            len(groups)
        )

        return groups
    
def validate_group(groups):
    logging.info("")
    logging.info("========== GROUPS ==========")

    for group in groups.values():

        logging.info("")
        logging.info(group.name)

        logging.info(
            "Owned tables (%d)",
            len(group.tables)
        )

        for table in group.tables.values():

            logging.info(
                "   %s",
                table.name
            )

        logging.info(
            "Referenced tables (%d)",
            len(group.referenced_tables)
        )

        for table in group.referenced_tables.values():

            logging.info(
                "   %s.%s",
                table.schema,
                table.name
            )        