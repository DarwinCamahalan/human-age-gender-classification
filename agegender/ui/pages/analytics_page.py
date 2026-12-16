"""Graphs: age and gender shares of the logged captures, as donut charts or bars, for one day or all."""
from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QStackedLayout, QVBoxLayout, QWidget

from ...constants import AGE_COLORS, GENDER_COLORS, GENDERS
from ...core.log_store import filter_entries, load_entries, summarise, unique_dates
from ..theme import theme
from ..widgets.basics import Card, EmptyState, Segmented, make_label
from ..widgets.charts import BarChart, DonutChart


class AnalyticsPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("page")
        self._entries = []
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(14)

        head = QHBoxLayout()
        head.addWidget(make_label("Graphs", "title"))
        head.addStretch()
        date_label = make_label("Date:", "muted")
        head.addWidget(date_label)
        self._date = QComboBox()
        self._date.setAccessibleName("Date")
        self._date.setToolTip("Show one day, or everything captured")
        date_label.setBuddy(self._date)
        self._date.activated.connect(lambda _=0: self._render())
        head.addWidget(self._date)
        self._kind = Segmented(["Pie Chart", "Bar Graph"], name="Chart type")
        self._kind.changed.connect(lambda _: self._render())
        head.addSpacing(8)
        head.addWidget(self._kind)
        root.addLayout(head)

        kpis = QHBoxLayout()
        kpis.setSpacing(12)
        self._kpi_total, self._kpi_age, self._kpi_male, self._kpi_female = (make_label("0", "kpi") for _ in range(4))
        for title, value in (("Captured images", self._kpi_total), ("Most common age range", self._kpi_age),
                             ("Male", self._kpi_male), ("Female", self._kpi_female)):
            card = Card(title)
            value.setAccessibleName(title)
            card.body.addWidget(value)
            kpis.addWidget(card)
        root.addLayout(kpis)

        self._stack = QStackedLayout()
        charts = QWidget()
        row = QHBoxLayout(charts)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        self._age_title, self._gender_title = make_label("", "cardTitle"), make_label("", "cardTitle")
        self._age_donut, self._age_bars = DonutChart(), BarChart()
        self._gender_donut, self._gender_bars = DonutChart(), BarChart()
        for title, widgets, stretch in ((self._age_title, (self._age_donut, self._age_bars), 3),
                                        (self._gender_title, (self._gender_donut, self._gender_bars), 2)):
            card = Card()
            card.body.addWidget(title)
            for w in widgets:
                card.body.addWidget(w, 1)
            row.addWidget(card, stretch)
        self._stack.addWidget(charts)
        self._stack.addWidget(EmptyState("No data available for graphs", "Charts appear once images have been captured.", "chart-pie"))
        root.addLayout(self._stack, 1)

    def refresh(self) -> None:
        self._entries = load_entries()
        current = self._date.currentText() or "All"
        self._date.clear()
        self._date.addItems(["All", *unique_dates(self._entries)])
        self._date.setCurrentText(current if current in unique_dates(self._entries) else "All")
        self._render()

    def _render(self) -> None:
        entries = filter_entries(self._entries, date=self._date.currentText() or "All")
        s = summarise(entries)
        self._kpi_total.setText(str(s.total))
        self._kpi_age.setText(s.top_age)
        self._kpi_male.setText(str(s.by_gender["Male"]))
        self._kpi_female.setText(str(s.by_gender["Female"]))
        self._stack.setCurrentIndex(0 if s.total else 1)
        pie = self._kind.value() == "Pie Chart"
        self._age_title.setText("Age Range Percentage" if pie else "Age Range Quantity")
        self._gender_title.setText("Gender Percentage" if pie else "Gender Quantity")
        age_data = [(a, n, AGE_COLORS.get(a, theme.palette.muted)) for a, n in s.by_age.items()]
        gender_data = [(g, s.by_gender[g], GENDER_COLORS[g]) for g in GENDERS]
        self._age_donut.set_data(age_data)
        self._age_bars.set_data(age_data)
        self._gender_donut.set_data(gender_data)
        self._gender_bars.set_data(gender_data)
        for donut, bars in ((self._age_donut, self._age_bars), (self._gender_donut, self._gender_bars)):
            donut.setVisible(pie)
            bars.setVisible(not pie)
