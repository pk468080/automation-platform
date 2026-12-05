import argparse
import time
from datetime import datetime, timedelta

from controller.task_manager import TaskManager
from browser.playwright_worker import WebsiteChecker
from database.db import AutomationDB
from utils.logger import get_logger


logger = get_logger()


def process_task(
    manager,
    database,
    worker,
    task,
    retry_attempts=3,
    retry_delay=2,
):
    """Claim, execute, and record one task."""
    run_id = database.start_run(task)
    task_id = task["task_id"]

    try:
        manager.claim_task(task)
    except Exception as error:
        database.finish_run(
            run_id,
            "Failed",
            error=f"Task claim failed: {error}",
        )
        logger.exception("Task %s could not be claimed", task_id)
        print(f"Could not claim task {task_id}: {error}")
        return "failed"

    logger.info("Task %s claimed", task_id)
    last_error = None

    for attempt in range(1, retry_attempts + 1):
        database.record_attempt(run_id, attempt)
        print(f"Task {task_id}: Attempt {attempt}/{retry_attempts}")

        try:
            result = worker.check_website(task["target_url"])
        except Exception as error:
            last_error = str(error)
            database.record_attempt(run_id, attempt, last_error)
            logger.exception("Task %s attempt %s failed", task_id, attempt)
            print("Worker error:", error)

            if attempt < retry_attempts:
                wait_time = retry_delay * attempt
                print(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
            continue

        # The website check succeeded. Save the result to Sheets first.
        try:
            manager.complete_task(task, result)
        except Exception as error:
            last_error = (
                "Website check succeeded, but the Google Sheets update failed: "
                f"{error}"
            )
            database.finish_run(
                run_id,
                "Failed",
                result=result,
                error=last_error,
            )
            logger.exception("Task %s result could not be saved to Sheets", task_id)
            print(last_error)
            return "failed"

        database.finish_run(run_id, "Completed", result=result)
        logger.info("Task %s completed", task_id)
        print("Result:", result)
        return "completed"

    # All browser attempts failed.
    final_error = last_error or "Unknown worker error"
    try:
        manager.fail_task(task, final_error)
    except Exception as error:
        logger.exception("Could not update failed task %s in Sheets", task_id)
        final_error = (
            f"{final_error}; Google Sheets failure update also failed: {error}"
        )

    database.finish_run(run_id, "Failed", error=final_error)
    return "failed"


def run_one(manager, database, retry_attempts, retry_delay):
    """Process the first pending task, if one exists."""
    tasks = manager.get_pending_tasks(limit=1)
    if not tasks:
        print("No pending tasks available.")
        return

    with WebsiteChecker() as worker:
        result = process_task(
            manager,
            database,
            worker,
            tasks[0],
            retry_attempts,
            retry_delay,
        )

    print("\nTask result:", result)


def run_batch(manager, database, limit, delay, retry_attempts, retry_delay):
    """Process up to `limit` pending tasks sequentially."""
    tasks = manager.get_pending_tasks(limit=limit)
    if not tasks:
        print("No valid pending tasks available.")
        return {"selected": 0, "completed": 0, "failed": 0}

    total = len(tasks)
    completed = 0
    failed = 0

    print("\nStarting batch processing")
    print("==========================")
    print("Tasks queued:", total)
    logger.info("Batch started. Tasks=%s", total)

    with WebsiteChecker() as worker:
        for index, task in enumerate(tasks, start=1):
            print(f"\nProgress: {index}/{total}")
            try:
                result = process_task(
                    manager,
                    database,
                    worker,
                    task,
                    retry_attempts,
                    retry_delay,
                )
            except Exception:
                failed += 1
                logger.exception(
                    "Unexpected controller error for task %s",
                    task.get("task_id", "unknown"),
                )
                print("Unexpected task-management error; stopping this batch.")
                break

            if result == "completed":
                completed += 1
            else:
                failed += 1

            if index < total and delay > 0:
                time.sleep(delay)

    print("\n========== BATCH SUMMARY ==========")
    print("Tasks selected:", total)
    print("Completed:", completed)
    print("Failed:", failed)
    print("===================================")

    logger.info(
        "Batch finished. Selected=%s Completed=%s Failed=%s",
        total,
        completed,
        failed,
    )
    return {"selected": total, "completed": completed, "failed": failed}


def run_schedule(
    manager,
    database,
    limit,
    interval_minutes,
    delay,
    retry_attempts,
    retry_delay,
):
    """Run a batch immediately, then repeat after each interval."""
    print("\nAutomatic Scheduler Started")
    print("============================")
    print("Batch limit:", limit)
    print("Interval:", interval_minutes, "minutes")
    print("Press CTRL+C to stop.")
    logger.info("Scheduler started. Interval=%s minutes", interval_minutes)

    try:
        while True:
            started_at = datetime.now().astimezone()
            print("\n================================")
            print("Scheduled batch started:")
            print(started_at.strftime("%Y-%m-%d %H:%M:%S %Z"))
            print("================================")
            logger.info("Scheduled batch started")

            try:
                run_batch(
                    manager,
                    database,
                    limit,
                    delay,
                    retry_attempts,
                    retry_delay,
                )
            except Exception:
                logger.exception("Scheduled batch encountered an error")
                print("Batch encountered an error. Scheduler will continue.")

            next_run = (
                datetime.now().astimezone()
                + timedelta(minutes=interval_minutes)
            )
            print("\nNext scheduled run:")
            print(next_run.strftime("%Y-%m-%d %H:%M:%S %Z"))
            logger.info("Next scheduled run: %s", next_run.isoformat())

            # Sleep in short increments so Ctrl+C is responsive.
            while True:
                remaining = (
                    next_run - datetime.now().astimezone()
                ).total_seconds()
                if remaining <= 0:
                    break
                time.sleep(min(remaining, 30))

    except KeyboardInterrupt:
        print("\nScheduler stopped by user.")
        logger.info("Scheduler stopped by user")


def show_stats(database):
    """Display SQLite execution totals."""
    summary = database.get_summary()
    print("\n========== DATABASE STATISTICS ==========")
    print("In Progress:", summary.get("In Progress", 0))
    print("Completed:", summary.get("Completed", 0))
    print("Failed:", summary.get("Failed", 0))
    print("Total executions:", sum(summary.values()))
    print("=========================================")


def show_history(database, limit):
    """Display recent SQLite execution records."""
    records = database.get_recent_history(limit)
    if not records:
        print("No execution history found.")
        return

    print("\n========== RECENT EXECUTION HISTORY ==========")
    for record in records:
        print("\nRun ID:", record["run_id"])
        print("Task ID:", record["task_id"])
        print("Keyword:", record["keyword"])
        print("Status:", record["status"])
        print("Attempts:", record["attempts"])
        print("Started:", record["started_at"])
        print("Finished:", record["finished_at"])
        if record["error"]:
            print("Error:", record["error"])
    print("\n==============================================")


def main():
    parser = argparse.ArgumentParser(
        description="Automation Platform task controller"
    )
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--run-one", action="store_true", help="Process one pending task")
    modes.add_argument("--run-batch", action="store_true", help="Process a batch of pending tasks")
    modes.add_argument("--schedule", action="store_true", help="Run batches repeatedly")
    modes.add_argument("--stats", action="store_true", help="Show SQLite execution statistics")
    modes.add_argument("--history", action="store_true", help="Show recent execution history")

    parser.add_argument("--limit", type=int, default=1000, help="Maximum tasks per batch")
    parser.add_argument("--delay", type=float, default=1.0, help="Seconds between tasks")
    parser.add_argument("--retry-attempts", type=int, default=3, help="Attempts per task")
    parser.add_argument("--retry-delay", type=float, default=2.0, help="Base retry delay in seconds")
    parser.add_argument(
        "--interval-minutes",
        type=int,
        default=60,
        help="Minutes between scheduled batches",
    )

    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit must be at least 1")
    if args.delay < 0:
        parser.error("--delay cannot be negative")
    if args.retry_attempts < 1:
        parser.error("--retry-attempts must be at least 1")
    if args.retry_delay < 0:
        parser.error("--retry-delay cannot be negative")
    if args.schedule and args.interval_minutes < 1:
        parser.error("--interval-minutes must be at least 1")

    database = AutomationDB()

    # These commands only need the local database, not Google Sheets.
    if args.stats:
        show_stats(database)
        return
    if args.history:
        show_history(database, args.limit)
        return

    manager = TaskManager()

    if args.run_one:
        run_one(manager, database, args.retry_attempts, args.retry_delay)
    elif args.run_batch:
        run_batch(
            manager,
            database,
            args.limit,
            args.delay,
            args.retry_attempts,
            args.retry_delay,
        )
    elif args.schedule:
        run_schedule(
            manager,
            database,
            args.limit,
            args.interval_minutes,
            args.delay,
            args.retry_attempts,
            args.retry_delay,
        )
    else:
        tasks = manager.get_pending_tasks(limit=1)
        if not tasks:
            print("No pending tasks.")
            return

        task = tasks[0]
        print("\nTask Preview")
        print("-------------------------")
        print("Task ID:", task["task_id"])
        print("Keyword:", task["keyword"])
        print("Target URL:", task["target_url"])
        print("Status: Pending (preview only)")


if __name__ == "__main__":
    main()
