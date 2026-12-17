# DrawioERDGenerator

Generates draw.io ER diagrams (XML) from database metadata exported as CSV. Python (pandas, lxml).

Input: CSV files in `input/` with tables, columns, primary keys, foreign keys, unique constraints and a table categorisation.

Run: `pip install -r requirement.txt`, then `python generate.py`. The diagram is written to `output/`.

The code is in `erd/`: parser, grouping, layout and the draw.io writer.
