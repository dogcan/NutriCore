"""NutriCore Yerel eğitim oturumu."""
from app.services.case_view import run


def main():
    run()


if __name__ == "__main__":
    import sys

    if not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    main()
