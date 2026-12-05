
from research.experiment_config import ExperimentConfig


def create_experiment():

    print("\nSEO Research Platform")
    print("=" * 45)

    try:

        project_name = input("Project name: ").strip()
        target_url = input("Target website URL: ").strip()
        keyword = input("Target keyword: ").strip()
        country = input("Target country: ").strip()

        print("\nDevice types:")
        print("desktop / mobile / tablet / mixed")

        device = input("Device type [mixed]: ").strip() or "mixed"

        mode = input(
            "Browser mode [visible]: "
        ).strip() or "visible"

        sessions = int(
            input("Local simulation sessions [2000]: ") or "2000"
        )

        duration = int(
            input("Session duration in seconds [180]: ") or "180"
        )

        config = ExperimentConfig(
            project_name=project_name,
            target_url=target_url,
            keyword=keyword,
            country=country,
            device_type=device,
            browser_mode=mode,
            simulation_sessions=sessions,
            session_duration=duration
        )

        file_path = config.save()

        print("\nExperiment created successfully!")
        print("=" * 45)
        print(f"Project: {project_name}")
        print(f"Website: {target_url}")
        print(f"Keyword: {keyword}")
        print(f"Country: {country}")
        print(f"Devices: {device}")
        print(f"Browser: {mode}")
        print(f"Local simulation sessions: {sessions}")
        print(f"Duration: {duration} seconds")
        print(f"Configuration saved: {file_path}")

    except ValueError as error:

        print(f"\nConfiguration error: {error}")


if __name__ == "__main__":
    create_experiment()

