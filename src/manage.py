#!/usr/bin/env python
"""Point d'entrée en ligne de commande de Django."""
import os
import sys


def main():
    """Exécute les tâches d'administration Django."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Impossible d'importer Django. Vérifie que l'environnement virtuel (.venv) est activé."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
