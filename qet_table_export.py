#!/usr/bin/env python3
"""Shared table writers for the QET extractors.

Every export from this project hits the same two Excel problems, so they are
solved once here:

1. IEC 81346 designations begin with the product prefix "-", so a cell holding
   "-KA1" is read by Excel as the formula =-KA1 (a reference to cell KA1) and
   displays 0. A .csv carries no type information, so Excel must guess and there
   is no way to prevent this in CSV without adding a marker character. Writing a
   .xlsx alongside solves it properly: a worksheet stores the type with the
   value, so the literal text survives.

2. A .csv without a byte-order mark is decoded by Excel using the ANSI codepage,
   turning "0.75mm²" into "0.75mmÂ²". Writing UTF-8 *with* BOM fixes it, and
   pandas/csv read it back cleanly via encoding="utf-8-sig".

Values are always written literally -- no apostrophes, no ="" wrappers.
"""

import csv
from typing import List, Sequence

# Excel column width cap, so a long UUID or type URL cannot swamp the sheet
MAX_COLUMN_WIDTH = 42


def write_csv(output_file: str, headers: Sequence[str], rows: Sequence[Sequence]) -> bool:
    """Write a CSV with literal values, UTF-8 with BOM so Excel decodes it."""
    try:
        with open(output_file, 'w', newline='', encoding='utf-8-sig') as handle:
            writer = csv.writer(handle)
            writer.writerow(list(headers))
            writer.writerows([['' if value is None else str(value) for value in row]
                              for row in rows])
        print(f"Successfully exported {len(rows)} rows to {output_file}")
        return True
    except Exception as exc:
        print(f"Error writing CSV file: {exc}")
        return False


def write_xlsx(output_file: str, headers: Sequence[str], rows: Sequence[Sequence],
               sheet_title: str = 'Sheet1') -> bool:
    """Write a workbook whose data cells are all explicitly typed as text."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
    except ImportError:
        print("openpyxl is not installed; skipping .xlsx "
              "(install it with: pip install openpyxl)")
        return False

    try:
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = sheet_title

        sheet.append(list(headers))
        for cell in sheet[1]:
            cell.font = Font(bold=True)

        text_rows: List[List[str]] = [['' if value is None else str(value) for value in row]
                                      for row in rows]
        for row in text_rows:
            sheet.append(row)

        # Type every data cell as text so nothing is re-interpreted on open.
        # openpyxl itself parses a leading "=" as a formula, so pin the type too.
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.number_format = '@'
                if isinstance(cell.value, str) and cell.value.startswith('='):
                    cell.data_type = 's'

        sheet.freeze_panes = 'A2'
        for index, header in enumerate(headers, start=1):
            longest = max([len(str(header))] +
                          [len(row[index - 1]) for row in text_rows]) + 2
            column = sheet.cell(row=1, column=index).column_letter
            sheet.column_dimensions[column].width = min(longest, MAX_COLUMN_WIDTH)

        workbook.save(output_file)
        print(f"Successfully exported {len(rows)} rows to {output_file}")
        return True
    except Exception as exc:
        print(f"Error writing XLSX file: {exc}")
        return False
