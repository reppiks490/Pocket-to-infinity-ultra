"""Offline smoke for nautilus_trader: import + construct backtest engine/config.
No venue connection, no data download, no orders."""
import nautilus_trader
from nautilus_trader.backtest.engine import BacktestEngine, BacktestEngineConfig
from nautilus_trader.config import LoggingConfig
from nautilus_trader.model.identifiers import TraderId, Venue
from nautilus_trader.model.objects import Money, Currency
from nautilus_trader.model.enums import AccountType, OmsType
from nautilus_trader.backtest.models import FillModel

print("nautilus_version:", getattr(nautilus_trader, "__version__", "unknown"))

config = BacktestEngineConfig(
    trader_id=TraderId("SMOKE-001"),
    logging=LoggingConfig(log_level="ERROR"),
)
engine = BacktestEngine(config=config)
print("engine_constructed:", type(engine).__name__)
print("trader_id:", engine.trader_id)

engine.add_venue(
    venue=Venue("SIM"),
    oms_type=OmsType.NETTING,
    account_type=AccountType.MARGIN,
    starting_balances=[Money(100_000, Currency.from_str("USD"))],
    fill_model=FillModel(),
)
print("venue_added: SIM (simulated, offline)")
engine.dispose()
print("SMOKE PASS nautilus_trader offline, no venue connection/orders")
