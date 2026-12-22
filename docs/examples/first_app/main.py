"""A list of projects in an ezqt-app window."""

import sys

from PySide6.QtWidgets import (
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ezqt_app import EzApplication, EzQt_App, init

PROJECTS = [
    ("Website", "Nina", "12 January"),
    ("Mobile app", "Omar", "3 March"),
    ("Price list", "Lena", "18 April"),
]


def main() -> None:
    init()
    app = EzApplication(sys.argv)

    window = EzQt_App().build()
    home = window.add_menu("Projects", "lucide:house")
    window.add_menu("Reports", "lucide:chart-line")
    window.add_menu("Team", "lucide:users")

    table = QTableWidget(len(PROJECTS), 3)
    table.setHorizontalHeaderLabels(["Project", "Owner", "Due"])
    for row, project in enumerate(PROJECTS):
        for column, text in enumerate(project):
            table.setItem(row, column, QTableWidgetItem(text))

    QVBoxLayout(home).addWidget(table)

    window.refresh_theme()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
