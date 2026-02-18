"""Application-wide constants for the quant backtesting tool."""

# ---------------------------------------------------------------------------
# Combinatorial / execution limits
# ---------------------------------------------------------------------------
MAX_COMBINATIONS: int = 10_000
MAX_EXECUTION_TIME_SECS: int = 600

# ---------------------------------------------------------------------------
# Fee and slippage defaults
# ---------------------------------------------------------------------------
DEFAULT_FEE_RATE: float = 0.001  # 0.1 %
DEFAULT_SLIPPAGE_RATE: float = 0.0005  # 0.05 %

STRESS_TEST_FEE_RATE: float = 0.002
STRESS_TEST_SLIPPAGE_RATE: float = 0.001

# ---------------------------------------------------------------------------
# Out-of-sample (OOS) validation thresholds
# ---------------------------------------------------------------------------
OOS_MIN_TRADES: int = 5
OOS_MDD_MULTIPLIER: float = 1.5
OOS_ROI_MULTIPLIER: float = 0.5

# ---------------------------------------------------------------------------
# Walk-forward split ratio  (IS portion)
# ---------------------------------------------------------------------------
IS_SPLIT_RATIO: float = 0.7  # 70 % in-sample, 30 % out-of-sample

# ---------------------------------------------------------------------------
# Supported data timeframes
# ---------------------------------------------------------------------------
SUPPORTED_TIMEFRAMES: list[str] = ["5m", "30m", "1h", "1d", "1w"]

# ---------------------------------------------------------------------------
# Storage paths
# ---------------------------------------------------------------------------
DB_PATH: str = "data/projects.db"
CACHE_DIR: str = "data/cache"
