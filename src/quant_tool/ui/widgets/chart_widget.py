"""Reusable OHLCV + equity-curve chart widget backed by pyqtgraph."""

from __future__ import annotations

import pyqtgraph as pg
from PySide6.QtWidgets import QVBoxLayout, QWidget


class ChartWidget(QWidget):
    """Plots an OHLCV candlestick chart with trade markers using pyqtgraph."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._plot_widget = pg.PlotWidget(title="Price Chart")
        self._plot_widget.setLabel("left", "Price (USDT)")
        self._plot_widget.setLabel("bottom", "Bar Index")
        self._plot_widget.showGrid(x=True, y=True, alpha=0.3)
        layout.addWidget(self._plot_widget)

        self._curve = self._plot_widget.plot(pen=pg.mkPen("#4FC3F7", width=2))
        self._buy_scatter: pg.ScatterPlotItem | None = None
        self._sell_scatter: pg.ScatterPlotItem | None = None

    def plot_equity(self, equity_curve: list[float]) -> None:
        """Update the chart with new equity data."""
        self._curve.setData(equity_curve)

    def plot_ohlcv(self, df, trades: list | None = None) -> None:
        """Plot close price line with buy/sell markers from trades.

        Parameters
        ----------
        df:
            DataFrame with at least a 'close' column.
        trades:
            List of Trade objects with entry_price, exit_price, side attributes.
        """
        self._plot_widget.clear()

        if df is None or df.empty:
            return

        close = df["close"].tolist()
        x = list(range(len(close)))

        # Draw close price line
        self._plot_widget.plot(
            x,
            close,
            pen=pg.mkPen("#4FC3F7", width=2),
            name="Close",
        )

        # Draw trade markers if provided
        if trades:
            buy_x, buy_y = [], []
            sell_x, sell_y = [], []

            for trade in trades:
                # Find closest bar index for entry
                entry_price = getattr(trade, "entry_price", None)
                exit_price = getattr(trade, "exit_price", None)

                if entry_price is not None:
                    # Find index of bar closest to entry price
                    idx = self._find_nearest_idx(close, entry_price)
                    buy_x.append(idx)
                    buy_y.append(entry_price)

                if exit_price is not None:
                    idx = self._find_nearest_idx(close, exit_price)
                    sell_x.append(idx)
                    sell_y.append(exit_price)

            if buy_x:
                buy_scatter = pg.ScatterPlotItem(
                    x=buy_x,
                    y=buy_y,
                    symbol="t1",  # triangle up
                    size=12,
                    brush=pg.mkBrush("#00E676"),
                    pen=pg.mkPen(None),
                    name="Buy",
                )
                self._plot_widget.addItem(buy_scatter)

            if sell_x:
                sell_scatter = pg.ScatterPlotItem(
                    x=sell_x,
                    y=sell_y,
                    symbol="t",  # triangle down
                    size=12,
                    brush=pg.mkBrush("#FF5252"),
                    pen=pg.mkPen(None),
                    name="Sell",
                )
                self._plot_widget.addItem(sell_scatter)

    def _find_nearest_idx(self, values: list[float], target: float) -> int:
        """Return index of value in list closest to target."""
        if not values:
            return 0
        return min(range(len(values)), key=lambda i: abs(values[i] - target))

    def clear(self) -> None:
        """Remove all plotted data."""
        self._plot_widget.clear()
