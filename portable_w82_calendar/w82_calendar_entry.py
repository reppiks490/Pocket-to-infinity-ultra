"""Fixed W82 calendar algorithms, passive civil time arithmetic only."""
from w82_calendar import calendar_tools,timezones
from w82_calendar.core import OPS,routes
from pocket_executor import Refused
NAMES=frozenset(OPS)
def checked(n,a):
    if n not in NAMES:raise Refused('Unknown calendar operation')
    op=OPS[n]
    return op.call(op.validate(a))
