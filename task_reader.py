
import os
from pathlib import Path

import gspread
from dotenv import load_dotenv


def main():
    # Load environment variables
    load_dotenv()

    credentials_file = os.getenv(
        "GOOGLE_SERVICE_ACCOUNT_FILE"
    )

    spreadsheet_id = os.getenv("GOOGLE_SHEET_ID")

    worksheet_name = os.getenv(
        "GOOGLE_WORKSHEET",
        "Tasks"
    )

    # Validate configuration
    if not credentials_file or not spreadsheet_id:
        raise ValueError(
            "Check your .env configuration."
        )

    if not Path(credentials_file).is_file():
        raise FileNotFoundError(
            f"Credentials not found: {credentials_file}"
        )

    # Connect to Google Sheets
    client = gspread.service_account(
        filename=credentials_file
    )

    spreadsheet = client.open_by_key(spreadsheet_id)
    worksheet = spreadsheet.worksheet(worksheet_name)

    # Read all task records
    records = worksheet.get_all_records()

    # Find pending tasks
    pending_tasks = [
        task for task in records
        if str(task["Status"]).strip().lower() == "pending"
    ]

    print("Google Sheets connected successfully!")
    print("Spreadsheet:", spreadsheet.title)
    print("Worksheet:", worksheet.title)

    print("\nTotal tasks:", len(records))
    print("Pending tasks:", len(pending_tasks))

    print("\nPending task records:")

    for task in pending_tasks:
        print(
            f"Task ID: {task['Task_ID']} | "
            f"Keyword: {task['Keyword']}"
        )


if __name__ == "__main__":
    main()
