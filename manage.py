import os
import sys


def main():
    """Run Django's management commands."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "hire_project.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
