"""Small nonstiff initial-value models with offline scheduled inputs.

Each interval is autonomous. An interval boundary is always a step boundary,
including when two successive forcings differ. The embedded error test is local.
Physical balance residuals and sampled extrema are reported separately.
"""
import html
import math

from lab_core import artifact, require, tool


# Dormand & Prince (1980), five/four embedded pair. The final stage is the
# derivative at the fifth-order solution. These models need no stage clock:
# every time-dependent input is held constant until its next explicit knot.
_STAGES = (
    (1/5,),
    (3/40, 9/40),
    (44/45, -56/15, 32/9),
    (19372/6561, -25360/2187, 64448/6561, -212/729),
    (9017/3168, -355/33, 46732/5247, 49/176, -5103/18656),
    (35/384, 0, 500/1113, 125/192, -2187/6784, 11/84),
)
_FOURTH = (5179/57600, 0, 7571/16695, 393/640, -92097/339200, 187/2100, 1/40)
_ERROR = tuple(x-y for x, y in zip((*_STAGES[-1], 0), _FOURTH))
_G = 9.80665
_CP = 4180


def _inside(value, lo=-1e9, hi=1e9):
    return type(value) in (int, float) and lo <= value <= hi


def _count(n, lo=2, hi=256):
    require(type(n) is int and lo <= n <= hi, f"Choose an integer from {lo} through {hi}")


def _schedule(rows, width, latest=1e8):
    require(1 <= len(rows) <= 96, "Use 1–96 intervals")
    t = 0
    for row in rows:
        require(len(row) == width and all(_inside(x) for x in row) and t < row[0] <= latest,
                f"Use {width} numeric fields per row and increasing positive end times up to {latest:g}")
        t = row[0]


def _trial(rhs, y, h, first):
    derivatives = [first]
    for weights in _STAGES:
        z = [v+h*math.fsum(a*b for a, b in zip(weights, slope))
             for v, slope in zip(y, zip(*derivatives))]
        require(all(abs(x) <= 1e50 for x in z), "State exceeded the finite integration range. Shorten the interval.")
        derivatives.append(rhs(z))
    error = [h*math.fsum(a*b for a, b in zip(_ERROR, slope)) for slope in zip(*derivatives)]
    return z, error, derivatives[-1]


def _cross_fraction(a, b, left, right, h):
    """Estimate one bracketed component crossing by cubic Hermite interpolation."""
    if b == 0:
        return 1.
    lo, hi = 0., 1.
    for _ in range(42):
        u = (lo+hi)/2
        v = 1-u
        value = v*v*((1+2*u)*a + u*h*left) + u*u*((1+2*v)*b - v*h*right)
        if (value < 0) == (a < 0):
            lo = u
        else:
            hi = u
    return (lo+hi)/2


class _Adaptive:
    def __init__(self, initial, rtol=1e-9, atol=1e-11, limit=12000):
        require(_inside(rtol, 1e-12, 1e-3) and _inside(atol, 1e-14, 1e-3),
                "Use relative tolerance 1e-12–1e-3 and absolute tolerance 1e-14–1e-3")
        _count(limit, 1, 12000)
        self.y = list(initial)
        self.t = 0.
        self.rtol, self.atol, self.limit = rtol, atol, limit
        self.accepted = self.rejected = self.evaluations = 0
        self.largest = self.ratio = 0.
        self.smallest = math.inf
        self.next_step = None
        self.status = "completed"

    def advance(self, end, rhs, cap=math.inf, observe=None, partial=False, ceiling=None):
        """Integrate to one output or forcing knot. No accepted step straddles it."""
        derivative = None
        while self.t < end:
            left = end-self.t
            h = min(left, cap, self.next_step or left/4)
            if self.accepted+self.rejected >= self.limit:
                self.status = "step_limit"
            elif self.t+h <= self.t:
                self.status = "time_resolution"
            if self.status != "completed":
                if partial:
                    return False
                require(False, f"Integration stopped at {self.t:.9g} ({self.status}). Shorten or rescale the simulation.")
            if derivative is None:
                derivative = rhs(self.y)
                self.evaluations += 1
            z, err, last = _trial(rhs, self.y, h, derivative)
            self.evaluations += 6
            ratio = max(abs(d)/(self.atol+self.rtol*max(abs(a), abs(b))) for a, b, d in zip(self.y, z, err))
            require(math.isfinite(ratio), "Nonfinite integration error. Reduce the simulation range.")
            factor = 5 if ratio == 0 else max(.15, min(5, .9*ratio**(-.2)))
            self.next_step = h*factor
            if ratio > 1:
                self.rejected += 1
                continue
            # A monotonically filling reservoir may reach its rim inside
            # this accepted step. Reintegrate from the left endpoint to
            # locate the event and carry the other state components to it.
            hit = ceiling is not None and self.y[0] < ceiling <= z[0]
            if hit:
                lo, hi = 0., h
                for _ in range(42):
                    mid = (lo+hi)/2
                    point, event_error, _ = _trial(rhs, self.y, mid, derivative)
                    self.evaluations += 6
                    if point[0] < ceiling:
                        lo = mid
                    else:
                        hi, z, err = mid, point, event_error
                h = hi
                ratio = max(abs(d)/(self.atol+self.rtol*max(abs(a), abs(b))) for a, b, d in zip(self.y, z, err))
                if ratio > 1:
                    self.rejected += 1
                    self.next_step = h/2
                    continue
                z[0] = ceiling
            self.accepted += 1
            self.ratio = max(self.ratio, ratio)
            self.largest = max(self.largest, h)
            self.smallest = min(self.smallest, h)
            if observe is not None:
                observe(self.t, h, self.y, z, derivative, last)
            self.t = end if h == left else self.t+h
            self.y, derivative = z, last
            if hit:
                self.next_step = None
                return True
        return True

    def report(self):
        return dict(method="Dormand-Prince 5(4)", status=self.status, rtol=self.rtol, atol=self.atol,
                    accepted=self.accepted, rejected=self.rejected, evaluations=self.evaluations,
                    min_step=self.smallest if self.accepted else None, max_step=self.largest,
                    max_accepted_error_ratio=self.ratio if self.accepted else None,
                    scope="Componentwise embedded local error estimate. Global accuracy can differ.")


def _table(columns, rows, sim, **info):
    return dict(columns=columns, rows=rows, accuracy=sim.report(), **info)


@tool("dynamics.linear_schedule", "Adaptively integrate y′ = A y + b with forcing [until, b...] and extra sample times. Return partial status on step exhaustion and optional CSV",
      dict(matrix=[[-1]], initial=[0], forcing=[[1, 1], [2, 0]], times=[.5, 1.5]),
      {"completed": True, "state": [.23254415793482963], "reached": 2, "accuracy": {"status": "completed"}})
def linear_schedule(matrix: list[list[float]], initial: list[float], forcing: list[list[float]],
                    times: list[float], rtol: float = 1e-8, atol: float = 1e-10,
                    max_steps: int = 12000, csv_output: bool = False):
    n = len(initial)
    require(1 <= n <= 12 and len(matrix) == n and all(len(r) == n and all(_inside(x) for x in r) for r in matrix)
            and all(_inside(x) for x in initial), "Use a square matrix and a matching initial vector of length 1–12")
    _schedule(forcing, n+1)
    end = forcing[-1][0]
    require(len(times) <= 192 and all(_inside(x, 0, end) for x in times)
            and times == sorted(set(times)), "Extra sample times must be distinct, ordered and within the schedule")
    require(type(csv_output) is bool)
    sim = _Adaptive(initial, rtol, atol, max_steps)
    rows = [[0, *initial]]
    index = 0
    for t in sorted(({r[0] for r in forcing} | set(times)) - {0}):
        while t > forcing[index][0]:
            index += 1
        offset = forcing[index][1:]
        def rhs(y):
            return [v+math.fsum(a*b for a, b in zip(r, y)) for v, r in zip(offset, matrix)]
        if not sim.advance(t, rhs, partial=True):
            if sim.t != rows[-1][0]:
                rows.append([sim.t, *sim.y])
            break
        rows.append([t, *sim.y])
    columns = ["time"]+[f"y{i}" for i in range(n)]
    report = dict(accuracy=sim.report(), completed=sim.status == "completed", state=sim.y,
                  reached=sim.t, requested_end=end, columns=columns, samples=len(rows))
    if csv_output:
        text = ",".join(columns)+"\r\n"+"".join(",".join(map(str, r))+"\r\n" for r in rows)
        return artifact("trajectory.csv", "text/csv", text, **report)
    return dict(**report, rows=rows)


@tool("dynamics.pendulum_motion", "Simulate nonlinear damped pendulum motion from rest with measured periods, energy loss and zero-crossing times",
      dict(length_m=1, angle_deg=60, duration_s=6, samples=60),
      {"period_s": 2.153242351, "initial_energy_j_kg": 4.903325, "dissipated_j_kg": 0})
def pendulum_motion(length_m: float, angle_deg: float, duration_s: float, drag_per_s: float = 0,
                    samples: int = 120):
    require(_inside(length_m, .01, 100) and _inside(angle_deg, -179, 179) and abs(angle_deg) >= .01
            and _inside(drag_per_s, 0, 100), "Use a 0.01–100 m pendulum, nonzero release angle and nonnegative drag")
    small = 2*math.pi*math.sqrt(length_m/_G)
    require(_inside(duration_s, 1e-5, small*80), "Limit the run to 80 small-angle periods")
    _count(samples)
    sim = _Adaptive([math.radians(angle_deg), 0., 0.])
    def rhs(y):
        a, w, _ = y
        return [w, -(_G/length_m)*math.sin(a)-drag_per_s*w, drag_per_s*(length_m*w)**2]
    def energy(a, w):
        return .5*(length_m*w)**2+2*_G*length_m*math.sin(a/2)**2
    initial = energy(sim.y[0], 0)
    crossings = []
    def observe(t, h, a, b, start, finish):
        if a[0] > 0 >= b[0] and max(abs(a[0]), abs(b[0])) > 1e-8:
            crossings.append(t+h*_cross_fraction(a[0], b[0], start[0], finish[0], h))
    rows, residual = [], 0.
    for i in range(samples+1):
        sim.advance(duration_s*i/samples, rhs, small/24, observe)
        a, w, loss = sim.y
        e = energy(a, w)
        rows.append([sim.t, math.degrees(a), w, e, loss])
        residual = max(residual, abs(e+loss-initial))
    periods = [b-a for a, b in zip(crossings, crossings[1:])]
    return _table(["time_s", "angle_deg", "rate_rad_s", "mechanical_j_kg", "lost_j_kg"], rows, sim,
                  period_s=math.fsum(periods)/len(periods) if periods else None, periods_s=periods,
                  downward_crossings_s=crossings, initial_energy_j_kg=initial, dissipated_j_kg=sim.y[2],
                  max_balance_error_j_kg=residual, small_angle_period_s=small,
                  model="Point mass on a rigid link. Linear angular drag. Periods use consecutive resolved downward crossings.")


@tool("dynamics.binary_orbit", "Trace two bound stars around their barycenter with sampled separations and orbital invariant checks",
      dict(primary_solar=1, secondary_solar=1, axis_au=2, eccentricity=.5, samples=100),
      {"period_years": 2, "periapsis_au": 1, "apoapsis_au": 3, "final_separation_au": 1})
def binary_orbit(primary_solar: float, secondary_solar: float, axis_au: float, eccentricity: float,
                 cycles: float = 1, samples: int = 160):
    require(_inside(primary_solar, .01, 200) and _inside(secondary_solar, .01, 200)
            and _inside(axis_au, .01, 100000) and _inside(eccentricity, 0, .9) and _inside(cycles, .01, 6),
            "Use positive stellar masses, an elliptic orbit up to e=0.9 and 0.01–6 cycles")
    _count(samples)
    total = primary_solar+secondary_solar
    period = math.sqrt(axis_au**3/total)
    speed = math.sqrt((1+eccentricity)/(1-eccentricity))
    sim = _Adaptive([1-eccentricity, 0., 0., speed], 2e-11, 1e-13)
    def gravity(y):
        x, z, vx, vz = y
        r = math.hypot(x, z)
        require(r > 1e-6, "Encountered an unresolved separation")
        return [vx, vz, -x/r**3, -z/r**3]
    rows, energy_error, angular_error = [], 0., 0.
    momentum = math.sqrt(1-eccentricity**2)
    for i in range(samples+1):
        sim.advance(math.tau*cycles*i/samples, gravity, .1)
        x, y, vx, vy = sim.y
        r = math.hypot(x, y)
        energy_error = max(energy_error, abs((vx*vx+vy*vy)-2/r+1))
        angular_error = max(angular_error, abs(x*vy-y*vx-momentum)/momentum)
        a, b = -axis_au*secondary_solar/total, axis_au*primary_solar/total
        rows.append([period*cycles*i/samples, a*x, a*y, b*x, b*y, axis_au*r, math.tau*axis_au*math.hypot(vx, vy)/period])
    return _table(["time_years", "primary_x_au", "primary_y_au", "secondary_x_au", "secondary_y_au",
                   "separation_au", "relative_speed_au_year"], rows, sim, period_years=period,
                  periapsis_au=axis_au*(1-eccentricity), apoapsis_au=axis_au*(1+eccentricity),
                  final_separation_au=rows[-1][5], max_relative_energy_drift=energy_error,
                  max_relative_angular_momentum_drift=angular_error,
                  model="Isolated Newtonian point masses, relative semimajor axis, start at periapsis. "
                        "G = 4π² in AU, years and solar masses. Solver step sizes use mean anomaly in radians.")


@tool("dynamics.solar_collector", "Integrate a solar absorber and water store with convection, nonlinear radiation, heat exchange and draw-off [until_s, irradiance_W_m2, air_C, draw_L_s, inlet_C]",
      dict(area_m2=2, storage_l=120, initial_c=[20, 20], weather=[[1800, 800, 18, 0, 15], [3600, 350, 17, .01, 15]]),
      {"absorbed_kwh": .8625, "draw_l": 18, "accuracy": {"status": "completed"}})
def solar_collector(area_m2: float, storage_l: float, initial_c: list[float], weather: list[list[float]],
                    absorption: float = .75, panel_j_k: float = 16000, exchange_w_k: float = 85,
                    convection_w_m2k: float = 5, emissivity: float = .85, storage_w_k: float = 2):
    require(_inside(area_m2, .1, 100) and _inside(storage_l, 1, 5000) and len(initial_c) == 2
            and _inside(initial_c[0], -50, 250) and _inside(initial_c[1], 0, 100),
            "Supply a panel area, water volume and [absorber °C, liquid water °C]")
    require(_inside(absorption, 0, 1) and _inside(emissivity, 0, 1) and _inside(panel_j_k, 100, 1e7)
            and all(_inside(x, 0, 1e4) for x in (exchange_w_k, convection_w_m2k, storage_w_k)),
            "Check optical fractions, thermal capacity and nonnegative conductances")
    _schedule(weather, 5, 604800)
    require(all(_inside(g, 0, 2000) and _inside(air, -60, 70) and _inside(rate, 0, 10)
                and _inside(tin, 0, 100) for _, g, air, rate, tin in weather),
            "Use [until_s, solar W/m², ambient °C, draw L/s, cold supply °C] within one week")
    sim = _Adaptive([*initial_c, 0., 0.])
    rows = [[0, *initial_c, 0, 0, 0]]
    incident = drawn = 0.
    def check(t, h, before, after, left, right):
        require(-273.15 < after[0] <= 500 and 0 <= after[1] <= 100,
                "Simulation left the liquid-water or absorber temperature range")
    for end, solar, air, rate, inlet in weather:
        dt = end-sim.t
        incident += dt*solar*area_m2
        drawn += dt*rate
        def thermal(y):
            plate, tank = y[:2]
            require(abs(plate) < 1e12, "Integration unstable. Reduce thermal time-scale differences.")
            radiation = emissivity*5.670374419e-8*((plate+273.15)**4-(air+273.15)**4)
            external = area_m2*(convection_w_m2k*(plate-air)+radiation)
            transfer = exchange_w_k*(plate-tank)
            tank_loss = storage_w_k*(tank-air)
            delivered = rate*_CP*(tank-inlet)
            return [(area_m2*absorption*solar-external-transfer)/panel_j_k,
                    (transfer-tank_loss-delivered)/(storage_l*_CP), delivered, external+tank_loss]
        sim.advance(end, thermal, observe=check)
        plate, tank, delivered, loss = sim.y
        rows.append([end, plate, tank, incident*absorption/3.6e6, delivered/3.6e6, loss/3.6e6])
    stored = panel_j_k*(plate-initial_c[0])+storage_l*_CP*(tank-initial_c[1])
    return _table(["time_s", "absorber_c", "tank_c", "absorbed_kwh", "delivered_kwh", "ambient_loss_kwh"],
                  rows, sim, absorbed_kwh=incident*absorption/3.6e6, draw_l=drawn,
                  stored_change_kwh=stored/3.6e6, balance_error_j=incident*absorption-stored-loss-delivered,
                  model="Well-mixed tank at 1 kg/L. Bidirectional exchanger, radiative surroundings at air temperature. "
                        "Signed net heat delivered above incoming water. No phase change.")


@tool("dynamics.reservoir", "Route [until_s, inflow_m³_s] pulses through a tank with depth-dependent area, gravity discharge and spill or dry events",
      dict(base_m2=2, rim_m2=2, height_m=1, initial_m=0, outlet_m2=0, inflows=[[5, .6], [12, 0]]),
      {"stored_m3": 2, "spilled_m3": 1, "events": [{"kind": "spill_start", "time_s": 3.333333333333}]})
def reservoir(base_m2: float, rim_m2: float, height_m: float, initial_m: float,
              outlet_m2: float, inflows: list[list[float]], discharge: float = .62):
    require(_inside(base_m2, .01, 1e5) and _inside(rim_m2, base_m2, 1e5)
            and _inside(height_m, .01, 100) and _inside(initial_m, 0, height_m),
            "Use positive cross sections widening toward the rim and a valid initial depth")
    require(_inside(outlet_m2, 0, .05*base_m2) and _inside(discharge, .01, 1),
            "Use an outlet up to 5% of base area and a discharge coefficient from 0.01 to 1")
    _schedule(inflows, 2, 604800)
    require(all(_inside(q, 0, 1e4) for t, q in inflows), "Provide nonnegative inflows in cubic metres per second")
    slope = (rim_m2-base_m2)/height_m
    k = discharge*outlet_m2*math.sqrt(2*_G)
    rim_flow = k*math.sqrt(height_m)
    def volume(h):
        return h*(base_m2+.5*slope*h)
    sim = _Adaptive([initial_m, 0.])
    supplied = spilled = 0.
    events = []
    rows = [[0, initial_m, volume(initial_m), 0, 0, 0]]
    spilling = False
    for end, incoming in inflows:
        supplied += incoming*(end-sim.t)
        h = sim.y[0]
        sim.next_step = None
        if not incoming and k and h:
            # With no inflow, u = sqrt(h) removes the singular derivative
            # at empty. Integrating dt/du also gives the exact dry time.
            u = math.sqrt(h)
            empty = sim.t+2*u*(base_m2+slope*h/3)/k
            sim.y[0] = u
            sim.advance(min(end, empty), lambda y: [-k/(2*(base_m2+slope*y[0]**2)), k*y[0]])
            sim.y[0] = max(0, sim.y[0])**2
            if empty <= end:
                events.append(dict(kind="dry", time_s=empty))
                sim.y[0] = 0.
                sim.t = end
        elif h < height_m or incoming < rim_flow:
            def rates(y):
                depth = max(0, y[0])
                out = k*math.sqrt(depth)
                return [(incoming-out)/(base_m2+slope*depth), out]
            sim.advance(end, rates, ceiling=height_m if incoming > rim_flow else None)
        if sim.t < end:
            # The level is pinned at the rim for the remaining pulse.
            if incoming > rim_flow and not spilling:
                events.append(dict(kind="spill_start", time_s=sim.t))
            dt = end-sim.t
            spilled += max(0, incoming-rim_flow)*dt
            sim.y[1] += dt*rim_flow
            sim.t = end
            spilling = incoming > rim_flow
        else:
            spilling = False
        require(-1e-8 <= sim.y[0] <= height_m+1e-8, "Level could not be resolved. Adjust the interval scale.")
        sim.y[0] = min(height_m, max(0, sim.y[0]))
        rows.append([end, sim.y[0], volume(sim.y[0]), supplied, sim.y[1], spilled])
    stored = volume(sim.y[0])
    return _table(["time_s", "depth_m", "stored_m3", "inflow_m3", "drained_m3", "spilled_m3"], rows, sim,
                  stored_m3=stored, drained_m3=sim.y[1], spilled_m3=spilled, events=events,
                  balance_error_m3=volume(initial_m)+supplied-sim.y[1]-spilled-stored,
                  model="Cross-sectional area linear in depth. Small bottom orifice and free overflow at rim.")


@tool("dynamics.transient_queue", "Evolve a finite waiting system under changing arrival and service rates [until_hours, arrivals_h, service_h_per_server, servers]",
      dict(capacity=1, initial=0, schedule=[[1, 1, 1, 1]]),
      {"final_probabilities": [.5676676416183064, .43233235838169365], "arrivals": 1, "blocked": .2838338208091532})
def transient_queue(capacity: int, initial: int, schedule: list[list[float]]):
    _count(capacity, 1, 32)
    _count(initial, 0, capacity)
    _schedule(schedule, 4, 8760)
    require(all(_inside(a, 0, 1e5) and _inside(s, 0, 1e5) and type(c) is int and 0 <= c <= 128
                for end, a, s, c in schedule),
            "Use nonnegative hourly rates and an integer number of active servers, 0–128")
    sim = _Adaptive([float(k == initial) for k in range(capacity+1)]+[0., 0., 0.])
    rows = [[0, initial, float(initial == capacity), 0, 0, 0]]
    arrivals = 0.
    for end, arrival, service, servers in schedule:
        arrivals += (end-sim.t)*arrival
        down = [service*min(i, servers) for i in range(capacity+1)]
        def rates(y):
            # Net probability flux from state i into i+1.
            net = [arrival*y[i]-down[i+1]*y[i+1] for i in range(capacity)]
            deriv = [-net[0]]+[a-b for a, b in zip(net, net[1:])]+[net[-1]]
            return deriv + [arrival*y[capacity], math.fsum(x*s for x, s in zip(y, down)),
                            math.fsum((i-servers)*y[i] for i in range(servers+1, capacity+1))]
        sim.advance(end, rates, cap=.8/(arrival+down[-1]) if arrival+down[-1] else math.inf)
        p = sim.y[:-3]
        require(min(p) >= -1e-10 and abs(math.fsum(p)-1) <= 1e-8, "Probability conservation check failed")
        blocked, served, waiting = sim.y[-3:]
        expected = math.fsum(i*v for i, v in enumerate(p))
        rows.append([end, expected, p[-1], blocked, served, waiting])
    return _table(["time_h", "mean_present", "probability_full", "blocked", "served", "waiting_person_hours"],
                  rows, sim, final_probabilities=p, arrivals=arrivals, served=served, blocked=blocked,
                  waiting_person_hours=waiting, flow_error=initial+arrivals-blocked-served-expected,
                  model="Transient M/M/c/K. Capacity includes service. Counts are expectations. "
                        "Staff changes immediately change the service rate for the current occupancy.")


@tool("dynamics.replenishment", "Simulate capacity-limited ordering, pipeline delays, backorders and cumulative stock costs for changing daily demand",
      dict(initial_stock=40, initial_pipeline=20, target_stock=40, lead_days=2, adjust_days=1, max_order_day=20,
           demand=[[3, 10], [7, 10]]),
      {"ordered": 70, "delivered": 70, "net_stock": 40, "pipeline": 20, "stock_unit_days": 280})
def replenishment(initial_stock: float, initial_pipeline: float, target_stock: float, lead_days: float,
                  adjust_days: float, max_order_day: float, demand: list[list[float]],
                  holding_cost: float = 0, shortage_cost: float = 0):
    require(_inside(initial_stock) and all(_inside(x, 0) for x in
            (initial_pipeline, target_stock, max_order_day, holding_cost, shortage_cost))
            and _inside(lead_days, .01, 365) and _inside(adjust_days, .01, 365),
            "Use a nonnegative pipeline, target, daily capacity and costs, with positive lag and adjustment time")
    _schedule(demand, 2, 3660)
    require(all(rate >= 0 for end, rate in demand), "Use [until day, nonnegative units per day]")
    sim = _Adaptive([initial_stock, initial_pipeline, 0., 0., 0., 0.])
    rows = [[0, *sim.y]]
    requested = 0.
    for end, rate in demand:
        requested += rate*(end-sim.t)
        desired = target_stock+rate*lead_days
        def rates(y):
            stock, pipeline = y[:2]
            order = max(0, min(max_order_day, rate+(desired-stock-pipeline)/adjust_days))
            delivery = pipeline/lead_days
            return [delivery-rate, order-delivery, order, delivery, max(0, stock), max(0, -stock)]
        sim.advance(end, rates, cap=min(lead_days, adjust_days))
        rows.append([end, *sim.y])
    stock, pipeline, orders, deliveries, held, short = sim.y
    return _table(["day", "net_stock", "pipeline", "ordered", "delivered", "stock_unit_days", "backlog_unit_days"],
                  rows, sim, ordered=orders, delivered=deliveries, net_stock=stock, pipeline=pipeline,
                  demand_units=requested, stock_unit_days=held, backlog_unit_days=short,
                  cost=held*holding_cost+short*shortage_cost,
                  balance_error=initial_stock+initial_pipeline+orders-requested-stock-pipeline,
                  model="Continuous units. Deliveries follow an exponential lag. Negative stock is backlog. "
                        "Orders correct inventory position toward target stock plus demand during lead time.")


def _range(values):
    low, high = min(values), max(values)
    pad = (high-low)*.08 if high > low else max(1, abs(low)*.05)
    return low-pad, high+pad


@tool("dynamics.phase_svg", "Plot a trajectory in a phase plane beside both time traces. Use simulation rows with increasing time in column zero",
      dict(rows=[[0, 1, 0], [1, .1, -.9], [2, -.8, -.1], [3, -.1, .7], [4, .6, .1]],
           x_label="Displacement", y_label="Velocity"),
      {"samples": 5, "time_range": [0, 4], "file": {"mime": "image/svg+xml"}})
def phase_svg(rows: list[list[float]], x_col: int = 1, y_col: int = 2,
              x_label: str = "Position", y_label: str = "Velocity", time_label: str = "Time"):
    _count(len(rows), 2, 320)
    width = len(rows[0])
    require(3 <= width <= 32 and all(len(row) == width and all(_inside(v, -1e12, 1e12) for v in row)
            for row in rows), "Supply a rectangular table of 3–32 finite columns")
    require(type(x_col) is type(y_col) is int and 1 <= x_col < width and 1 <= y_col < width and x_col != y_col,
            "Select two different state columns after the time column")
    require(all(type(label) is str and 1 <= len(label) <= 22 and label.isprintable() and label.strip()
                for label in (x_label, y_label, time_label)), "Use printable labels up to 22 characters")
    x_label, y_label, time_label = map(html.escape, (x_label, y_label, time_label))
    time = [row[0] for row in rows]
    require(all(a < b for a, b in zip(time, time[1:])), "Time must increase down the first column")
    u = [(t-time[0])/(time[-1]-time[0]) for t in time]
    x, y = [[row[k] for row in rows] for k in (x_col, y_col)]
    xmin, xmax = _range(x)
    ymin, ymax = _range(y)
    a = [(v-xmin)/(xmax-xmin) for v in x]
    b = [(v-ymin)/(ymax-ymin) for v in y]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 630" width="1040" height="630">',
        f'<title>{x_label} and {y_label} over {time_label}</title>',
        '<rect width="1040" height="630" fill="#f5f3ec"/>',
        '<g font-family="sans-serif" font-size="14" fill="#203d4e">',
        '<text x="46" y="46" font-size="25" font-weight="bold">State trajectory</text>',
        f'<text x="995" y="44" text-anchor="end">{len(rows)} samples</text>',
        '<path d="M46 66H995" stroke="#b1bfbc"/>',
        '<rect x="108" y="110" width="424" height="424" fill="#fffef9"/>',
        f'<text x="320" y="585" text-anchor="middle">{x_label}</text>',
        f'<text transform="translate(25 322) rotate(-90)" text-anchor="middle">{y_label}</text>'
    ]
    for i in range(5):
        xp, yp = 108+106*i, 534-106*i
        svg.append(f'<path d="M{xp} 110v424M108 {yp}h424" stroke="#d3ddda"/>'
                   f'<text x="{xp}" y="556" text-anchor="middle">{xmin+(xmax-xmin)*i/4:.3g}</text>'
                   f'<text x="98" y="{yp+5}" text-anchor="end">{ymin+(ymax-ymin)*i/4:.3g}</text>')
    if xmin < 0 < xmax:
        svg.append(f'<path d="M{108-424*xmin/(xmax-xmin):.2f} 110v424" stroke="#95aaa4"/>')
    if ymin < 0 < ymax:
        svg.append(f'<path d="M108 {534+424*ymin/(ymax-ymin):.2f}h424" stroke="#95aaa4"/>')
    points = [(108+424*f, 534-424*g) for f, g in zip(a, b)]
    for i, ((s, t), (v, w)) in enumerate(zip(points, points[1:])):
        part = (u[i]+u[i+1])/2
        ink = "rgb({},{},{})".format(*(round(k+(j-k)*part) for k, j in zip((1, 122, 129), (205, 75, 39))))
        svg.append(f'<path d="M{s:.2f},{t:.2f}L{v:.2f},{w:.2f}" stroke="{ink}" stroke-width="3.5" stroke-linecap="round"/>')
    for idx, color, label, pos, radius in ((0, "#017a81", "Start", 380, 7), (-1, "#cd4b27", "End", 467, 4)):
        s, t = points[idx]
        svg.append(f'<circle cx="{s:.2f}" cy="{t:.2f}" r="{radius}" fill="{color}" stroke="white"/>'
                   f'<circle cx="{pos}" cy="89" r="5" fill="{color}"/><text x="{pos+12}" y="94">{label}</text>')
    for values, label, color, top, lo, high in (
            (a, x_label, "#017a81", 132, xmin, xmax), (b, y_label, "#b94729", 375, ymin, ymax)):
        line = " ".join(f"{680+310*f:.2f},{top+155*(1-g):.2f}" for f, g in zip(u, values))
        svg.append(f'<text x="680" y="{top-15}" font-weight="bold">{label}</text>'
                   f'<rect x="680" y="{top}" width="310" height="155" fill="#fffef9" stroke="#d3ddda"/>'
                   f'<text x="667" y="{top+6}" text-anchor="end">{high:.3g}</text>'
                   f'<text x="667" y="{top+155}" text-anchor="end">{lo:.3g}</text>'
                   f'<path d="M680 {top+77.5}h310" stroke="#d3ddda" stroke-dasharray="5 4"/>'
                   f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round"/>'
                   f'<text x="680" y="{top+178}">{time[0]:.4g}</text>'
                   f'<text x="990" y="{top+178}" text-anchor="end">{time[-1]:.4g}</text>')
    svg.append(f'<text x="835" y="585" text-anchor="middle">{time_label}</text></g></svg>')
    return artifact("state-trajectory.svg", "image/svg+xml", "".join(svg), samples=len(rows),
                    time_range=[time[0], time[-1]], x_range=[min(x), max(x)], y_range=[min(y), max(y)])
