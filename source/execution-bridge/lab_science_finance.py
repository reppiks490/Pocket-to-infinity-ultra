"""Deterministic finance models. Rates are fractions. Monetary results are unrounded estimates."""

from datetime import date
from math import ceil, exp, expm1, fsum, log, log1p, sqrt
from statistics import NormalDist, fmean, stdev

from lab_core import require, tool


def _rate(rate):
    require(-1 < rate <= 10, "Rate must exceed -1 and be at most 10")
    return log1p(rate)


def _annuity_factor(rate, periods):
    require(1 <= periods <= 1200, "Use 1 to 1200 periods")
    exponent = periods * _rate(rate)
    require(abs(exponent) <= 600, "Growth factor exceeds numerical range")
    return -expm1(-exponent) / rate if rate else periods


def _cash(flows):
    require(len(flows) >= 2 and flows[0] < 0 and min(flows[1:]) >= 0 and max(flows) > 0,
            "Expected one initial outlay followed by nonnegative receipts")


def _yield(flows):
    # A single sign change makes the discounted return monotone. Scale by
    # the largest discount factor so negative trial rates cannot overflow.
    _cash(flows)
    def value(x):
        shift = max(0, -(len(flows)-1)*x)
        return fsum(c * exp(-i*x-shift) for i, c in enumerate(flows))

    low, high = -20, 20
    require(value(low) > 0 > value(high), "Yield lies outside the search interval")
    for _ in range(80):
        mid = (low + high) / 2
        if value(mid) > 0:
            low = mid
        else:
            high = mid
    return expm1((low + high)/2)


@tool("finance.loan_schedule", "Amortize a fixed-rate loan with monthly overpayments and a nominal decimal APR.",
      {"principal": 1200, "apr": 0, "months": 12, "extra": 100},
      {"payment": 100, "months_paid": 6, "total_interest": 0})
def loan_schedule(principal: float, apr: float, months: int, extra: float = 0):
    require(principal > 0 and 0 <= apr <= 1 and extra >= 0 and 1 <= months <= 480,
            "Use positive principal, APR from 0 to 1, 1 to 480 months and nonnegative extra")
    rate = apr / 12
    payment = principal / _annuity_factor(rate, months)
    rows = []
    balance = principal
    # Principal repayments grow geometrically. Computing their first term
    # directly avoids cancellation when the loan is long and APR is high.
    initial_paid = payment*exp(-months*log1p(rate)) + extra
    for month in range(1, months+1):
        interest = balance * rate
        paid = min(balance, initial_paid*exp((month-1)*log1p(rate)))
        if month == months or balance - paid < 1e-12 * principal:
            paid = balance
        balance -= paid
        rows.append(dict(month=month, interest=interest, principal=paid, balance=balance))
        if balance == 0:
            break
    return dict(payment=payment, months_paid=len(rows), schedule=rows,
                total_interest=fsum(row["interest"] for row in rows))


@tool("finance.savings_goal", "Solve the end-of-period deposit needed for a future savings target at a decimal rate.",
      {"balance": 100, "goal": 331, "rate": 0.1, "periods": 2}, {"deposit": 100})
def savings_goal(balance: float, goal: float, rate: float, periods: int):
    require(min(balance, goal) >= 0, "Balances cannot be negative")
    factor = _annuity_factor(rate, periods)
    growth = exp(periods*log1p(rate))
    deposit = max(0, (goal / growth - balance) / factor)
    return dict(deposit=deposit, projected=balance*growth + deposit*factor*growth,
                contributions=periods*deposit)


@tool("finance.compound_rates", "Convert a nominal decimal rate to effective annual and equivalent continuous rates.",
      {"nominal": 0.1, "per_year": 2}, {"effective": 0.1025})
def compound_rates(nominal: float, per_year: int):
    require(1 <= per_year <= 366 and -1 < nominal <= 10, "Invalid rate or compounding frequency")
    continuous = per_year * log1p(nominal / per_year)
    return dict(continuous=continuous, effective=expm1(continuous))


@tool("finance.xnpv", "Discount dated cash flows with Actual/365 day count, ISO dates and a decimal annual rate.",
      {"dates": ["2023-01-01", "2024-01-01"], "flows": [-90, 110], "rate": 0.1}, {"npv": 10})
def xnpv(dates: list[str], flows: list[float], rate: float):
    require(len(dates) == len(flows) >= 2, "Supply matching dates and flows")
    try:
        days = [date.fromisoformat(s) for s in dates]
    except ValueError:
        require(False, "Use valid ISO calendar dates")
    require(days == sorted(days) and all(day.isoformat() == s for day, s in zip(days, dates)),
            "Use ascending YYYY-MM-DD dates")
    k = _rate(rate) / 365
    require(abs(k*(days[-1]-days[0]).days) <= 600, "Discount factor exceeds numerical range")
    discounted = [v * exp(-k*(d-days[0]).days) for v, d in zip(flows, days)]
    return dict(npv=fsum(discounted), discounted=discounted)


@tool("finance.irr", "Solve periodic internal rate of return for a single outlay followed by receipts.",
      {"flows": [-100, 10, 110]}, {"irr": 0.1})
def irr(flows: list[float]):
    return dict(irr=_yield(flows))


@tool("finance.mirr", "Modified internal rate of return using separate decimal borrowing and reinvestment rates.",
      {"flows": [-100, 50, 66], "borrowing": 0.08, "reinvest": 0.1}, {"mirr": 0.1})
def mirr(flows: list[float], borrowing: float, reinvest: float):
    require(flows and min(flows) < 0 < max(flows), "Include both receipts and outlays")
    n = len(flows)-1
    b, r = _rate(borrowing), _rate(reinvest)
    require(n*max(abs(b), abs(r)) <= 500, "Rate or horizon too large")
    cost = fsum(-x*exp(-i*b) for i, x in enumerate(flows) if x < 0)
    terminal = fsum(x*exp((n-i)*r) for i, x in enumerate(flows) if x > 0)
    return dict(mirr=expm1((log(terminal)-log(cost))/n), present_cost=cost, terminal_value=terminal)


@tool("finance.discounted_payback", "Find a project's fractional payback period by interpolating discounted receipts.",
      {"flows": [-100, 60, 80], "rate": 0}, {"periods": 1.5, "surplus": 40})
def discounted_payback(flows: list[float], rate: float):
    _cash(flows)
    k = _rate(rate)
    require(abs(k)*len(flows) <= 600, "Discount horizon too large")
    balance, periods = flows[0], None
    for i, x in enumerate(flows[1:], 1):
        cash = x*exp(-i*k)
        if periods is None and cash and cash >= -balance*(1-1e-14):
            periods = i-1 + min(1, -balance/cash)
        balance += cash
    return dict(periods=periods, surplus=balance, recovered=periods is not None)


@tool("finance.bond_risk", "Price a bond using decimal per-period coupon and yield rates and compute duration and convexity.",
      {"face": 100, "coupon": 0.1, "yield_rate": 0.1, "periods": 2},
      {"price": 100, "macaulay_duration": 1.909090909090909})
def bond_risk(face: float, coupon: float, yield_rate: float, periods: int):
    require(face > 0 and coupon >= 0 and 1 <= periods <= 512, "Invalid face value, coupon rate or term")
    k = _rate(yield_rate)
    require(abs(k)*periods <= 500, "Discount horizon too large")
    pv = [face*(coupon + (i == periods))*exp(-i*k) for i in range(1, periods+1)]
    price = fsum(pv)
    duration = fsum(i*v for i, v in enumerate(pv, 1))/price
    convexity = fsum(i*(i+1)*v for i, v in enumerate(pv, 1))/price/(1+yield_rate)**2
    return dict(price=price, macaulay_duration=duration,
                modified_duration=duration/(1+yield_rate), convexity=convexity)


@tool("finance.growing_perpetuity", "Value a perpetual income stream from its next payment, discount and growth fractions.",
      {"payment": 50, "discount": 0.08, "growth": 0.03}, {"value": 1000})
def growing_perpetuity(payment: float, discount: float, growth: float):
    require(payment >= 0 and discount > growth > -1, "Need payment >= 0 and discount > growth > -1")
    return dict(value=payment/(discount-growth))


@tool("finance.inflation_path", "Deflate nominal amounts to first-period purchasing power using a price index.",
      {"amounts": [100, 120, 150], "index": [100, 120, 125]}, {"real": [100, 100, 120]})
def inflation_path(amounts: list[float], index: list[float]):
    require(len(amounts) == len(index) > 0 and min(index) > 0, "One positive price index per amount")
    return dict(real=[a*index[0]/i for a, i in zip(amounts, index)], inflation=index[-1]/index[0]-1)


@tool("finance.time_weighted", "Chain investment returns with external deposits or withdrawals at period end.",
      {"balances": [100, 160, 176], "cash": [50, 0]}, {"total": 0.21, "returns": [0.1, 0.1]})
def time_weighted(balances: list[float], cash: list[float]):
    require(len(balances) == len(cash)+1 >= 2 and min(balances[:-1]) > 0 and balances[-1] >= 0,
            "Include initial balance, positive opening values and one end flow per period")
    gross = [(b-c)/a for a, b, c in zip(balances, balances[1:], cash)]
    require(min(gross) >= 0, "Cannot lose more than the full investment")
    total = expm1(fsum(map(log, gross))) if min(gross) > 0 else -1
    return dict(total=total, returns=[x-1 for x in gross])


def _weights(weights, n):
    require(len(weights) == n > 0 and min(weights) >= 0 and abs(fsum(weights)-1) < 1e-10,
            "Long-only weights must match assets and sum to 1")


@tool("finance.rebalance", "Calculate fractional-unit portfolio trades to reach target weights after a cash flow.",
      {"units": [10, 5], "prices": [10, 10], "weights": [0.5, 0.5], "cash": 10},
      {"trades": [-2, 3], "value": 160})
def rebalance(units: list[float], prices: list[float], weights: list[float], cash: float = 0):
    _weights(weights, len(units))
    require(len(prices) == len(units) and min(prices) > 0 and min(units) >= 0, "Invalid prices or units")
    value = cash+fsum(q*p for q, p in zip(units, prices))
    require(value >= 0, "Withdrawal exceeds assets")
    targets = [w*value/p for w, p in zip(weights, prices)]
    return dict(value=value, targets=targets, trades=[t-q for t, q in zip(targets, units)])


@tool("finance.risk_contributions", "Attribute sample portfolio volatility to individual assets from rows of decimal returns.",
      {"weights": [0.5, 0.5], "returns": [[0, 0.1], [0.1, 0.1], [0.2, 0.1]]},
      {"volatility": 0.05, "contributions": [0.05, 0]})
def risk_contributions(weights: list[float], returns: list[list[float]]):
    require(len(returns) >= 2 and all(len(row) == len(weights) for row in returns),
            "Use at least two periods with matching asset counts")
    _weights(weights, len(weights))
    series = [fsum(r*w for r, w in zip(row, weights)) for row in returns]
    avg, sigma = fmean(series), stdev(series)
    require(sigma > 0, "Portfolio return must vary")
    def component(w, col):
        mean = fmean(col)
        return w*fsum((r-mean)*(p-avg) for r, p in zip(col, series))/(len(col)-1)/sigma
    contributions = [component(w, col) for w, col in zip(weights, zip(*returns))]
    return dict(volatility=sigma, contributions=contributions, mean_return=avg)


@tool("finance.performance_attribution", "Brinson-Fachler active return attribution by sector allocation, selection and interaction.",
      {"weights": [0.6, 0.4], "benchmark": [0.5, 0.5], "returns": [0.12, 0], "sector": [0.1, 0]},
      {"active": 0.022, "allocation": 0.01, "selection": 0.01, "interaction": 0.002})
def performance_attribution(weights: list[float], benchmark: list[float],
                            returns: list[float], sector: list[float]):
    _weights(weights, len(returns))
    _weights(benchmark, len(returns))
    require(len(sector) == len(weights), "Supply one benchmark return per sector")
    index = fsum(b*s for b, s in zip(benchmark, sector))
    rows = [[(w-b)*(s-index), b*(r-s), (w-b)*(r-s)] for w, b, r, s in zip(weights, benchmark, returns, sector)]
    allocation, selection, interaction = map(fsum, zip(*rows))
    return dict(active=allocation+selection+interaction, allocation=allocation,
                selection=selection, interaction=interaction, components=rows)


@tool("finance.tail_loss", "Estimate historical value at risk and expected shortfall with fractional tail weighting.",
      {"returns": [-0.2, -0.1, 0, 0.2], "confidence": 0.625}, {"var": 0.1, "shortfall": 1/6})
def tail_loss(returns: list[float], confidence: float):
    require(returns and 0 < confidence < 1, "Supply returns and a confidence fraction inside (0, 1)")
    losses = sorted((-r for r in returns), reverse=True)
    mass = len(returns)*(1-confidence)
    if round(mass) >= 1 and abs(round(mass)-mass) < 1e-12:
        mass = round(mass)
    n = ceil(mass)
    return dict(var=losses[n-1], shortfall=(fsum(losses[:n-1]) + (mass-(n-1))*losses[n-1])/mass)


@tool("finance.sharpe_sortino", "Annualize sample Sharpe and downside Sortino ratios with a common periodic hurdle.",
      {"returns": [-0.1, 0.1, 0.3], "hurdle": 0, "per_year": 4},
      {"sharpe": 1, "sortino": 3.4641016151377544})
def sharpe_sortino(returns: list[float], hurdle: float, per_year: int):
    require(len(returns) >= 2 and per_year > 0, "Use two or more returns and positive annual frequency")
    excess = [r-hurdle for r in returns]
    numerator = sqrt(per_year)*fmean(excess)
    total = stdev(excess)
    downside = sqrt(fmean(min(0, r)**2 for r in excess))
    return dict(sharpe=numerator/total if total else None, sortino=numerator/downside if downside else None)


@tool("finance.black_scholes", "Black-Scholes European call and put with annual volatility and continuous dividend yield.",
      {"spot": 100, "strike": 100, "years": 1, "rate": 0.05, "sigma": 0.2},
      {"call": 10.450583572185565, "put": 5.573526022256971})
def black_scholes(spot: float, strike: float, years: float, rate: float, sigma: float, dividend: float = 0):
    require(min(spot, strike, years, sigma) > 0 and years*max(abs(rate), abs(dividend)) < 500,
            "Positive spot, strike, term, volatility and bounded discount factors required")
    vol = sigma*sqrt(years)
    d1 = (log(spot)-log(strike)+(rate-dividend)*years)/vol + vol/2
    d2 = d1-vol
    s, k = spot*exp(-dividend*years), strike*exp(-rate*years)
    cdf = NormalDist().cdf
    return dict(call=max(0, s*cdf(d1)-k*cdf(d2)), put=max(0, k*cdf(-d2)-s*cdf(-d1)),
                call_delta=exp(-dividend*years)*cdf(d1))


@tool("finance.depreciation", "Double-declining balance depreciation with a straight-line switch and salvage floor.",
      {"cost": 1000, "salvage": 100, "life": 4}, {"expense": [500, 250, 125, 25]})
def depreciation(cost: float, salvage: float, life: int):
    require(cost >= salvage >= 0 and 1 <= life <= 200, "Invalid cost, salvage or useful life")
    values, expense = [], []
    for remaining in range(life, 0, -1):
        charge = min(cost-salvage, max(cost*(2/life), (cost-salvage)/remaining))
        cost = max(salvage, cost-charge)
        values.append(cost)
        expense.append(charge)
    return dict(expense=expense, book_values=values)


@tool("finance.progressive_tax", "Apply supplied marginal tax brackets using lower thresholds starting at zero and decimal rates.",
      {"income": 1500, "thresholds": [0, 1000], "rates": [0.1, 0.2]}, {"tax": 200, "net": 1300})
def progressive_tax(income: float, thresholds: list[float], rates: list[float]):
    require(income >= 0 and len(thresholds) == len(rates) > 0 and thresholds[0] == 0
            and all(a < b for a, b in zip(thresholds, thresholds[1:])) and 0 <= min(rates) <= max(rates) <= 1,
            "Require nonnegative income, increasing thresholds from zero and matched rates from 0 to 1")
    amounts = [max(0, min(b, income)-a)*r for a, b, r in zip(thresholds, thresholds[1:]+[income], rates)]
    tax = fsum(amounts)
    return dict(tax=tax, net=income-tax, effective=tax/income if income else 0, amounts=amounts)


@tool("finance.break_even", "Find whole units and sales revenue required to cover fixed costs and a target profit.",
      {"price": 12, "cost": 5, "fixed": 100, "target": 20}, {"units": 18, "profit": 26})
def break_even(price: float, cost: float, fixed: float, target: float = 0):
    require(price > cost >= 0 and min(fixed, target) >= 0, "Positive unit margin and nonnegative costs required")
    # Decimal input preserves exact unit boundaries such as 0.3 / (0.3 - 0.2).
    from decimal import Decimal, ROUND_CEILING
    p, c, f, t = [Decimal(str(x)) for x in (price, cost, fixed, target)]
    n = ((f+t)/(p-c)).to_integral_value(rounding=ROUND_CEILING)
    require(n <= 10**15, "Required units exceed supported range")
    return dict(units=int(n), revenue=float(n*p), profit=float(n*(p-c)-f))


@tool("finance.cap_table", "Calculate post-money ownership after a priced equity round with a new option pool.",
      {"shares": [600, 400], "pre_money": 1000, "investment": 250, "pool_fraction": 0.1},
      {"founders": [0.42, 0.28], "investor": 0.2, "pool": 0.1})
def cap_table(shares: list[float], pre_money: float, investment: float, pool_fraction: float = 0):
    require(shares and min(shares) >= 0 and max(shares) > 0 and pre_money > 0 and investment >= 0,
            "Positive pre-money value and total shares required")
    post = pre_money+investment
    investor = investment/post
    retained = pre_money/post-pool_fraction
    require(pool_fraction >= 0 and retained > 0, "Option pool leaves no existing equity")
    total = fsum(shares)/retained
    return dict(founders=[s/total for s in shares], investor=investor, pool=pool_fraction,
                new_shares=investor*total, pool_shares=pool_fraction*total, post_money=post)


@tool("finance.cash_runway", "Project monthly cash balances and first funding gap under independent cost and sales growth.",
      {"cash": 500, "income": 100, "cost": 300, "months": 3},
      {"balances": [300, 100, -100], "first_deficit_month": 3, "funding_needed": 100})
def cash_runway(cash: float, income: float, cost: float, months: int,
                income_growth: float = 0, cost_growth: float = 0):
    require(min(cash, income, cost) >= 0 and 1 <= months <= 360
            and -1 <= min(income_growth, cost_growth) <= max(income_growth, cost_growth) <= 1,
            "Nonnegative starting values, 1 to 360 months and monthly growth between -1 and 1 required")
    balances = []
    for _ in range(months):
        cash += income-cost
        balances.append(cash)
        income *= 1+income_growth
        cost *= 1+cost_growth
    first = next((i for i, b in enumerate(balances, 1) if b < 0), None)
    return dict(balances=balances, first_deficit_month=first, funding_needed=max(0, -min(balances)))
