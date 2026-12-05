
import os
from pathlib import Path

import gspread
from dotenv import load_dotenv


def main():
    load_dotenv()

    credentials_file = os.getenv(
        "GOOGLE_SERVICE_ACCOUNT_FILE"
    )

    spreadsheet_id = os.getenv("GOOGLE_SHEET_ID")

    worksheet_name = os.getenv(
        "GOOGLE_WORKSHEET",
        "Tasks"
    )

    if not credentials_file or not spreadsheet_id:
        raise ValueError(
            "Check your .env configuration."
        )

    if not Path(credentials_file).is_file():
        raise FileNotFoundError(
            f"Credentials not found: {credentials_file}"
        )

    client = gspread.service_account(
        filename=credentials_file
    )

    spreadsheet = client.open_by_key(spreadsheet_id)
    worksheet = spreadsheet.worksheet(worksheet_name)

    headers = worksheet.row_values(1)
    records = worksheet.get_all_records()

    print("Google Sheets connected successfully!")
    print("Spreadsheet:", spreadsheet.title)
    print("Worksheet:", worksheet.title)
    print("Columns:", headers)
    print("Total tasks:", len(records))

    print("\nFirst five records:")

    for record in records[:5]:
        print(record)


if __name__ == "__main__":
    main()
