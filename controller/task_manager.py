
import os
import re
from pathlib import Path
from datetime import datetime, timezone

import gspread
from dotenv import load_dotenv


# Project configuration
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


def normalize_header(value):
    """Normalize spreadsheet column names."""
    value = value.strip().lower()
    value = re.sub(r"[\s-]+", "_", value)
    return re.sub(r"_+", "_", value)


class TaskManager:
    """Manage automation tasks stored in Google Sheets."""

    def __init__(self):
        credentials = os.getenv(
            "GOOGLE_SERVICE_ACCOUNT_FILE"
        )

        spreadsheet_id = os.getenv("GOOGLE_SHEET_ID")

        worksheet_name = os.getenv(
            "GOOGLE_WORKSHEET", "Tasks"
        )

        if not credentials or not spreadsheet_id:
            raise ValueError(
                "Missing Google Sheets configuration in .env"
            )

        credentials_path = Path(credentials)

        if not credentials_path.is_absolute():
            credentials_path = PROJECT_ROOT / credentials_path

        if not credentials_path.is_file():
            raise FileNotFoundError(
                f"Credentials not found: {credentials_path}"
            )

        # Connect to Google Sheets
        client = gspread.service_account(
            filename=str(credentials_path)
        )

        spreadsheet = client.open_by_key(spreadsheet_id)

        self.sheet = spreadsheet.worksheet(worksheet_name)

        print("Google Sheets connected successfully!")

    def get_columns(self):
        """Find spreadsheet column positions."""

        headers = self.sheet.row_values(1)

        columns = {
            normalize_header(header): index + 1
            for index, header in enumerate(headers)
        }

        def find_column(*names, required=True):
            for name in names:
                key = normalize_header(name)

                if key in columns:
                    return columns[key]

            if required:
                raise ValueError(
                    f"Missing spreadsheet column: {names}"
                )

            return None

        return {
            "task_id": find_column(
                "Task_ID",
                "Task ID",
                "ID",
                required=False
            ),

            "keyword": find_column(
                "Keyword",
                "Task"
            ),

            "status": find_column(
                "Status"
            ),

            "result": find_column(
                "Result",
                required=False
            ),

            "updated_at": find_column(
                "Updated_At",
                "Updated At",
                required=False
            ),

            "target_url": find_column(
                "Target_URL",
                "Target URL",
                "URL"
            ),
        }

    def next_pending_task(self, claim=False):
        """Find the next pending task."""

        columns = self.get_columns()

        rows = self.sheet.get_all_values()

        if len(rows) <= 1:
            print("No tasks found.")
            return None

        # Find the next pending task
        for row_number, row in enumerate(
            rows[1:],
            start=2
        ):

            status_col = columns["status"] - 1
            keyword_col = columns["keyword"] - 1
            target_col = columns["target_url"] - 1

            status = (
                row[status_col]
                if len(row) > status_col
                else ""
            )

            if status.strip().lower() != "pending":
                continue

            keyword = (
                row[keyword_col]
                if len(row) > keyword_col
                else ""
            )

            target_url = (
                row[target_col].strip()
                if len(row) > target_col
                else ""
            )

            # Skip tasks without a URL
            if not target_url:
                print(
                    f"Skipping row {row_number}: "
                    "Target_URL is empty."
                )
                continue

            # Read task ID
            id_col = columns["task_id"]

            task_id = (
                row[id_col - 1]
                if id_col and len(row) >= id_col
                else str(row_number)
            )

            # Create task dictionary
            task = {
                "task_id": task_id,
                "keyword": keyword,
                "target_url": target_url,
                "row_number": row_number,
            }

            # Claim task when requested
            if claim:

                self.sheet.update_cell(
                    row_number,
                    columns["status"],
                    "In Progress"
                )

                self.update_timestamp(
                    row_number,
                    columns
                )

                print("Task claimed successfully.")

            return task

        print("No pending tasks available.")

        return None

    def update_timestamp(self, row_number, columns):
        """Update task modification timestamp."""

        timestamp_col = columns["updated_at"]

        if timestamp_col:

            timestamp = datetime.now(
                timezone.utc
            ).isoformat(timespec="seconds")

            self.sheet.update_cell(
                row_number,
                timestamp_col,
                timestamp
            )

    def complete_task(self, task, result):
        """Mark a task as completed."""

        columns = self.get_columns()

        row_number = task["row_number"]

        if columns["result"]:

            self.sheet.update_cell(
                row_number,
                columns["result"],
                str(result)[:45000]
            )

        self.sheet.update_cell(
            row_number,
            columns["status"],
            "Completed"
        )

        self.update_timestamp(
            row_number,
            columns
        )

        print(
            f"Task {task['task_id']} completed."
        )

    def fail_task(self, task, error):
        """Mark a task as failed."""

        columns = self.get_columns()

        row_number = task["row_number"]

        if columns["result"]:

            error_message = (
                f"ERROR: {str(error)[:450]}"
            )

            self.sheet.update_cell(
                row_number,
                columns["result"],
                error_message
            )

        self.sheet.update_cell(
            row_number,
            columns["status"],
            "Failed"
        )

        self.update_timestamp(
            row_number,
            columns
        )

        print(
            f"Task {task['task_id']} failed."
        )

    def get_pending_tasks(self, limit=1000):
        """Load pending tasks from Google Sheets."""

        if limit < 1:
            raise ValueError("Limit must be at least 1.")

        columns = self.get_columns()
        rows = self.sheet.get_all_values()

        tasks = []

        for row_number, row in enumerate(rows[1:], start=2):

            status_col = columns["status"] - 1
            keyword_col = columns["keyword"] - 1
            target_col = columns["target_url"] - 1

            status = (
                row[status_col]
                if len(row) > status_col else ""
            )

            if status.strip().lower() != "pending":
                continue

            keyword = (
                row[keyword_col]
                if len(row) > keyword_col else ""
            )

            target_url = (
                row[target_col].strip()
                if len(row) > target_col else ""
            )

            if not target_url:
                print(f"Skipping row {row_number}: URL missing.")
                continue

            id_col = columns["task_id"]

            task_id = (
                row[id_col - 1]
                if id_col and len(row) >= id_col
                else str(row_number)
            )

            tasks.append({
                "task_id": task_id,
                "keyword": keyword,
                "target_url": target_url,
                "row_number": row_number
            })

            if len(tasks) >= limit:
                break

        return tasks

    def claim_task(self, task):
        """Mark a pending task as In Progress."""

        from gspread import Cell

        columns = self.get_columns()
        row_number = task["row_number"]

        cells = [
            Cell(
                row=row_number,
                col=columns["status"],
                value="In Progress"
            )
        ]

        if columns["updated_at"]:
            timestamp = datetime.now(
                timezone.utc
            ).isoformat(timespec="seconds")

            cells.append(
                Cell(
                    row=row_number,
                    col=columns["updated_at"],
                    value=timestamp
                )
            )

        self.sheet.update_cells(
            cells,
            value_input_option="RAW"
        )

        print(f"Task {task['task_id']} claimed.")

