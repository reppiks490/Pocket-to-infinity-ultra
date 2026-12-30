"""Offline public transport for one supplied service day.

Trips map IDs to ordered [stop, arrival_s, optional_departure_s] calls. Times
are integer seconds from the service-day origin, including hours beyond 24.
Walks are directed [from, to, seconds] links. They can be chained, including
before the first and after the last ride. A transfer buffer is additional to
walking and applies between rides only. All calls allow boarding and alighting.

The search scans each individual trip once per boarding round, with a separate
shortest-path closure for walking. It needs no route grouping, no assumed
non-overtaking order, external data, calendars, timezone rules or live feeds.
"""
from collections import defaultdict, namedtuple
import csv
from heapq import heappop, heappush
import io
import math
import re

from lab_core import Refused, require, tool


_TRIPS = {"Local": [["Market", 28800], ["Bay", 31000]],
          "Tram": [["Market", 29000], ["Pier", 29400, 29460], ["Park", 30000]],
          "Ferry": [["Quay", 29580], ["Bay", 30180]]}
_WALKS = [["Pier", "Quay", 90]]
_DAY = dict(trips=_TRIPS, walks=_WALKS, change_s=60)
_QUERY = dict(**_DAY, origin="Market", destination="Bay", ready_s=28800)
_LAST = 72*3600 - 1
_Network = namedtuple("_Network", "trips links stops change rides reverse")
_Label = namedtuple("_Label", "time rides prev leg")


def _id(name):
    require(type(name) is str and 1 <= len(name) <= 64 and name.isprintable() and name.strip() == name
            and name not in ("__proto__", "constructor", "prototype", "$ref"),
            "Use visible stop and trip IDs of 1–64 characters without surrounding spaces")
    return name


def _sec(value, low=0, high=_LAST):
    require(type(value) is int and low <= value <= high, f"Use integer seconds from {low} to {high}")
    return value


def _network(trips, walks, change, max_transfers, reverse=False):
    require(type(trips) is dict and len(trips) <= 256 and type(walks) is list and len(walks) <= 512
            and (trips or walks), "Supply up to 256 scheduled trips and 512 directed walking links")
    _sec(change, 0, 7200)
    require(type(max_transfers) is int and 0 <= max_transfers <= 6, "Allow between zero and six transfers")
    stops = set()
    links = defaultdict(list)
    runs = {}
    count = 0
    for key in trips:
        _id(key)
    for key in sorted(trips):
        calls = trips[key]
        require(type(calls) is list and 2 <= len(calls) <= 512,
                "Every trip needs at least two calls [stop, arrival_s, optional departure_s]")
        count += len(calls)
        require(count <= 1500, "Keep the timetable within 1500 calls")
        events = []
        for call in calls:
            require(type(call) is list and len(call) in (2, 3), "Use [stop, arrival_s] or [stop, arrival_s, departure_s]")
            stop, enter, leave = _id(call[0]), _sec(call[1]), _sec(call[-1])
            require(enter <= leave and (not events or events[-1][2] <= enter),
                    "Keep stop times chronological, including dwell. Use hours past 24 at midnight.")
            stops.add(stop)
            events.append((stop, enter, leave))
        # Negate time and swap arrival/departure to reuse the forward search.
        runs[key] = [(s, -d, -a) for s, a, d in reversed(events)] if reverse else events
    for edge in walks:
        require(type(edge) is list and len(edge) == 3, "Use directed walking links [from, to, seconds]")
        a, b, duration = _id(edge[0]), _id(edge[1]), _sec(edge[2], 1, 86400)
        require(a != b, "A walking link must connect different stops")
        stops.update((a, b))
        if reverse:
            a, b = b, a
        links[a].append((b, duration))
    require(len(stops) <= 512, "Use at most 512 distinct stops")
    return _Network(runs, {s: sorted(edges) for s, edges in links.items()}, stops, change, max_transfers+1, reverse)


def _walk(net, labels):
    """Multi-source Dijkstra in the current boarding round only."""
    heap = []
    for k, label in labels.items():
        heappush(heap, (label.time, k))
    while heap:
        now, stop = heappop(heap)
        prev = labels[stop]
        if now != prev.time:
            continue
        for other, cost in net.links.get(stop, ()):
            t = now + cost
            if net.reverse and t > 0:
                continue  # No departures before service-day zero.
            if other not in labels or t < labels[other].time:
                labels[other] = _Label(t, prev.rides, prev, (stop, other, now, t, None))
                heappush(heap, (t, other))
    return labels


def _scan(net, start, when, skip=None):
    require(_id(start) in net.stops, "Choose an existing start stop")
    clock = -_sec(when) if net.reverse else _sec(when)
    prev = _walk(net, {start: _Label(clock, 0, None, None)})
    frontier = {s: [v] for s, v in prev.items()}
    for rides in range(1, net.rides+1):
        current = {}
        buffer = net.change if rides > 1 else 0
        for trip, calls in net.trips.items():
            if trip == skip:
                continue
            board = None
            for stop, arrival, departure in calls:
                if board is not None:
                    if stop not in current or arrival < current[stop].time:
                        leg = (board, stop, boarded, arrival, trip)
                        current[stop] = _Label(arrival, rides, prev[board], leg)
                elif stop in prev and prev[stop].time + buffer <= departure:
                    board, boarded = stop, departure
        _walk(net, current)
        # A previous round can wait for any departure available to a slower
        # label with extra boardings. Keep only strict improvements.
        prev = {}
        for stop, label in current.items():
            best = frontier.setdefault(stop, [])
            if not best or label.time < best[-1].time:
                prev[stop] = label
                best.append(label)
        if not prev:
            break
    return frontier


def _journey(label, reverse=False):
    legs = []
    state = label
    while state.leg is not None:
        a, b, departure, arrival, trip = state.leg
        if reverse:
            a, b, departure, arrival = b, a, -arrival, -departure
        legs.append({"from": a, "to": b, "departure_s": departure, "arrival_s": arrival,
                     "mode": "ride" if trip else "walk", "trip": trip})
        state = state.prev
    if not reverse:
        legs.reverse()
    instant = -label.time if reverse else label.time
    begin = legs[0]["departure_s"] if legs else instant
    end = legs[-1]["arrival_s"] if legs else instant
    walk = sum(e["arrival_s"]-e["departure_s"] for e in legs if e["mode"] == "walk")
    ride = sum(e["arrival_s"]-e["departure_s"] for e in legs if e["mode"] == "ride")
    return dict(departure_s=begin, arrival_s=end, transfers=max(0, label.rides-1),
                boardings=label.rides, walking_s=walk, riding_s=ride, between_legs_s=end-begin-walk-ride, legs=legs)


def _pair(net, start, end, when):
    require(_id(end) in net.stops, "Choose an existing endpoint")
    labels = _scan(net, start, when).get(end, ())
    # Walking alone and one direct ride both entail zero transfers.
    frontier = {max(0, v.rides-1): v for v in labels}
    choices = [_journey(label, net.reverse) for label in reversed(frontier.values())]
    best = choices[0] if choices else {}
    return dict(reachable=bool(choices), departure_s=best.get("departure_s"), arrival_s=best.get("arrival_s"),
                transfers=best.get("transfers"), pareto=choices, change_s=net.change,
                convention="Service-day seconds. Directed walks. Change buffer in addition to walking between rides.")


@tool("transit.earliest", "Find earliest arrival and Pareto journeys by arrival and transfers for scheduled trips and directed walks in seconds",
      _QUERY, {"reachable": True, "arrival_s": 30180, "transfers": 1,
               "pareto": [{"arrival_s": 30180, "walking_s": 90}, {"arrival_s": 31000, "transfers": 0}]})
def earliest(trips: dict, origin: str, destination: str, ready_s: int, walks: list[list] = [],
             change_s: int = 0, max_transfers: int = 3):
    net = _network(trips, walks, change_s, max_transfers)
    return _pair(net, origin, destination, ready_s)


@tool("transit.latest_departure", "Run an arrive-by timetable search for the latest feasible departure and alternatives with fewer transfers",
      dict(**_DAY, origin="Market", destination="Bay", arrive_by_s=31000),
      {"departure_s": 29000, "arrival_s": 30180, "pareto": [{"transfers": 1}, {"transfers": 0}]})
def latest_departure(trips: dict, origin: str, destination: str, arrive_by_s: int, walks: list[list] = [],
                     change_s: int = 0, max_transfers: int = 3):
    net = _network(trips, walks, change_s, max_transfers, reverse=True)
    return _pair(net, destination, origin, arrive_by_s)


@tool("transit.isochrones", "Group scheduled stop arrivals into cumulative travel-time budgets from a single origin, including walking",
      dict(**_DAY, origin="Market", ready_s=28800, budgets_s=[600, 900, 1500]),
      {"bands": [{"count": 2}, {"count": 3}, {"count": 5}], "unreachable": []})
def isochrones(trips: dict, origin: str, ready_s: int, budgets_s: list[int], walks: list[list] = [],
               change_s: int = 0, max_transfers: int = 3):
    net = _network(trips, walks, change_s, max_transfers)
    require(1 <= len(budgets_s) <= 32 and list(map(_sec, budgets_s)) == sorted(set(budgets_s)),
            "Give 1–32 strictly increasing time budgets in seconds")
    arrivals = _scan(net, origin, ready_s)
    order = sorted((v[-1].time, k, max(0, v[-1].rides-1)) for k, v in arrivals.items())
    bands, pos = [], 0
    for budget in budgets_s:
        new = []
        while pos < len(order) and order[pos][0] <= ready_s + budget:
            t, stop, transfers = order[pos]
            new.append(dict(stop=stop, arrival_s=t, elapsed_s=t-ready_s, transfers=transfers))
            pos += 1
        bands.append(dict(budget_s=budget, count=pos, newly_reached=new))
    return dict(bands=bands, beyond_budget=[s for t, s, k in order[pos:]],
                unreachable=sorted(net.stops-arrivals.keys()), total_stops=len(net.stops))


@tool("transit.meeting_point", "Choose the earliest common rendezvous stop for several origins and reconstruct each person's journey",
      dict(**_DAY, origins=["Market", "Quay"], ready_s=28800),
      {"stop": "Quay", "meeting_s": 29490, "common_stops": 2, "wait_s": [0, 690]})
def meeting_point(trips: dict, origins: list[str], ready_s: int, walks: list[list] = [],
                  change_s: int = 0, max_transfers: int = 3):
    net = _network(trips, walks, change_s, max_transfers)
    require(2 <= len(origins) <= 8 and len(set(origins)) == len(origins), "Provide 2–8 distinct origins")
    labels = [_scan(net, s, ready_s) for s in origins]
    common = set.intersection(*(set(d) for d in labels))
    if not common:
        return dict(common_stops=0, stop=None, meeting_s=None, journeys=[], wait_s=[])
    def score(stop):
        times = [d[stop][-1].time for d in labels]
        return max(times), sum(times), stop
    t, _, stop = min(map(score, common))
    journeys = [_journey(d[stop][-1]) for d in labels]
    return dict(common_stops=len(common), stop=stop, meeting_s=t, origins=origins, journeys=journeys,
                wait_s=[t-r["arrival_s"] for r in journeys], tie_break="Least total travel time, then stop ID")


@tool("transit.cancellations", "Remove each trip used by the earliest journey in turn and measure rerouting delay or lost service",
      _QUERY, {"baseline_s": 30180, "impacts": [{"trip": "Tram", "delay_s": 820}, {"trip": "Ferry", "delay_s": 820}]})
def cancellations(trips: dict, origin: str, destination: str, ready_s: int, walks: list[list] = [],
                  change_s: int = 0, max_transfers: int = 3):
    net = _network(trips, walks, change_s, max_transfers)
    require(_id(destination) in net.stops, "Choose an existing destination")
    labels = _scan(net, origin, ready_s).get(destination)
    if not labels:
        return dict(reachable=False, baseline_s=None, impacts=[])
    baseline = labels[-1].time
    impacts = []
    used = dict.fromkeys(e["trip"] for e in _journey(labels[-1])["legs"] if e["trip"])
    for trip in used:
        alt = _scan(net, origin, ready_s, skip=trip).get(destination)
        t = alt[-1].time if alt else None
        impacts.append(dict(trip=trip, reachable=bool(alt), arrival_s=t, delay_s=t-baseline if alt else None,
                            replacement=_journey(alt[-1]) if alt else None))
    return dict(reachable=True, baseline_s=baseline, impacts=impacts)


@tool("transit.profile", "Compute exact earliest arrival intervals for every integer departure second in a window, including direct walking",
      dict(**_DAY, origin="Market", destination="Bay", start_s=28800, end_s=29100),
      {"intervals": [{"first_s": 28800, "last_s": 29000, "arrival_first_s": 30180},
                     {"first_s": 29001, "last_s": 29100, "mode": "unreachable"}]})
def profile(trips: dict, origin: str, destination: str, start_s: int, end_s: int,
            walks: list[list] = [], change_s: int = 0, max_transfers: int = 3):
    net = _network(trips, walks, change_s, max_transfers)
    require(_id(origin) in net.stops and _id(destination) in net.stops and _sec(start_s) <= _sec(end_s),
            "Check stops and inclusive service-day window")
    access = _walk(net, {origin: _Label(0, 0, None, None)})
    walk = access[destination].time if destination in access else None
    # A first boarding is lost exactly one second after its last possible
    # start. Between losses the best scheduled arrival cannot change.
    ends = {end_s}
    for calls in net.trips.values():
        for stop, _, dep in calls[:-1]:
            if stop in access:
                last = dep - access[stop].time
                if start_s <= last < end_s:
                    ends.add(last)
    work = sum(map(len, net.trips.values())) + len(walks) + len(net.stops)
    require(len(ends)*net.rides*work <= 1500000 and len(ends) <= 256,
            "Reduce this window or timetable to limit the number of boarding events")
    intervals = []
    def emit(a, b, mode, value, transfers):
        if a > b:
            return
        if intervals:
            last = intervals[-1]
            if (last["mode"] == mode and last["transfers"] == transfers
                    and (mode != "ride" or last["arrival_last_s"] == value)):
                last["last_s"] = b
                if mode == "walk":
                    last["arrival_last_s"] = b+walk
                return
        intervals.append(dict(first_s=a, last_s=b, mode=mode, transfers=transfers,
                              arrival_first_s=a+walk if mode == "walk" else value,
                              arrival_last_s=b+walk if mode == "walk" else value))
    first = start_s
    for last in sorted(ends):
        result = _scan(net, origin, last).get(destination)
        if not result:
            emit(first, last, "unreachable", None, None)
        elif result[-1].rides == 0:
            emit(first, last, "walk", None, 0)
        else:
            t = result[-1].time
            if walk is not None:
                emit(first, min(last, t-walk), "walk", None, 0)
                first = max(first, t-walk+1)
            emit(first, last, "ride", t, result[-1].rides-1)
        first = last+1
    return dict(intervals=intervals, walking_s=walk,
                convention="Inclusive service-day seconds. Walking arrival rises one second per second. Ride arrival is constant.")


_CSV = ("trip_id,stop_id,stop_sequence,arrival_time,departure_time\n"
        "N1,Library,20,24:14:30,24:14:30\nN1,Square,10,23:59:00,23:59:15\n")


def _clock(s):
    match = re.fullmatch(r"([0-9]{1,2}):([0-5][0-9]):([0-5][0-9])", s)
    require(match, "Use GTFS times H:MM:SS or HH:MM:SS through 71:59:59")
    h, m, sec = map(int, match.groups())
    return _sec(h*3600 + m*60 + sec)


@tool("transit.gtfs_times", "Convert preselected GTFS stop_times CSV rows with unrestricted fixed stops into ordered service-day trips",
      {"text": _CSV}, {"trips": {"N1": [["Square", 86340, 86355], ["Library", 87270, 87270]]}, "calls": 2})
def gtfs_times(text: str):
    require(type(text) is str and 1 <= len(text) <= 32768 and "\x00" not in text)
    reader = csv.reader(io.StringIO(text.removeprefix("\ufeff"), newline=""), strict=True)
    groups = defaultdict(dict)
    try:
        fields = next(reader, [])
        required = {"trip_id", "stop_id", "stop_sequence", "arrival_time", "departure_time"}
        require(required.issubset(fields) and len(fields) == len(set(fields)) <= 64,
                "Provide unique GTFS columns including trip_id, stop_id, stop_sequence, arrival_time, departure_time")
        for row in reader:
            if not row:
                continue
            require(len(row) == len(fields), "Each CSV row must match the header")
            record = dict(zip(fields, row))
            require(all(record.get(k, "") in ("", "0") for k in ("pickup_type", "drop_off_type"))
                    and all(record.get(k, "") in ("", "1") for k in ("continuous_pickup", "continuous_drop_off"))
                    and all(not record.get(k) for k in ("start_pickup_drop_off_window", "end_pickup_drop_off_window",
                                                       "location_group_id", "location_id")),
                    "Only fixed, unrestricted boarding and alighting at named stops are supported")
            seq = record["stop_sequence"]
            require(re.fullmatch("[0-9]{1,10}", seq), "Use nonnegative integer stop_sequence")
            calls = groups[_id(record["trip_id"])]
            require(int(seq) not in calls, "Repeated stop_sequence within a trip")
            calls[int(seq)] = [_id(record["stop_id"]), _clock(record["arrival_time"]), _clock(record["departure_time"])]
    except csv.Error:
        raise Refused("Malformed GTFS CSV") from None
    trips = {k: [calls[i] for i in sorted(calls)] for k, calls in sorted(groups.items())}
    net = _network(trips, [], 0, 0)
    return dict(trips=trips, calls=sum(map(len, trips.values())), stops=len(net.stops),
                scope="One prefiltered service day. No calendar, frequency, timezone or missing-time expansion.")


@tool("transit.headways", "Integrate waiting time for uniformly arriving passengers over a stop's scheduled departures and a finite time window",
      dict(trips={"L": [["A", 600], ["B", 680]], "M": [["A", 900], ["C", 950]]},
           stop="A", start_s=0, end_s=900),
      {"mean_wait_s": 250, "max_wait_s": 600, "p95_wait_s": 555, "departures_s": [600, 900]})
def headways(trips: dict, stop: str, start_s: int, end_s: int):
    net = _network(trips, [], 0, 0)
    require(_id(stop) in net.stops and _sec(start_s) < _sec(end_s), "Check stop and service window")
    times = sorted(d for calls in net.trips.values() for s, a, d in calls[:-1] if s == stop and d >= start_s)
    require(times and times[-1] >= end_s, "Include a boarding departure at or after the window end")
    left, spans, departures = start_s, [], []
    for t in sorted(set(times)):
        departures.append(t)
        right = min(end_s, t)
        if right > left:
            spans.append((t-right, t-left))
        if right == end_s:
            break
        left = right
    seconds = end_s-start_s
    mean = sum(hi**2-lo**2 for lo, hi in spans)/(2*seconds)
    peak = max(hi for lo, hi in spans)
    lo, hi = 0, peak
    for _ in range(48):
        mid = (lo+hi)/2
        if sum(max(0, min(b, mid)-a) for a, b in spans) < .95*seconds:
            lo = mid
        else:
            hi = mid
    return dict(mean_wait_s=mean, max_wait_s=peak, p95_wait_s=hi, departures_s=departures,
                headways_s=[t-s for s, t in zip(departures, departures[1:])],
                convention="Continuous uniform arrivals. All supplied departures are interchangeable. Simultaneous times count once.")


def _geo(lon, lat):
    require(type(lon) in (int, float) and type(lat) in (int, float) and -180 <= lon <= 180 and -90 <= lat <= 90,
            "Give finite [longitude, latitude] in degrees")
    return math.radians(lon), math.radians(lat)


def _distance(a, b):
    x, y = a
    u, v = b
    h = math.sin((v-y)/2)**2 + math.cos(y)*math.cos(v)*math.sin((u-x)/2)**2
    return 12742017.6 * math.asin(math.sqrt(min(1, h)))


@tool("transit.stop_access", "Measure weighted access and backup stop coverage from [ID,lon,lat] stops and [lon,lat,weight] demand",
      dict(stops=[["A", 0, 0], ["B", .004, 0]], demand=[[0, 0, 4], [0, .02, 1]], radius_m=500),
      {"covered_weight": 4, "backup_weight": 4, "coverage": .8, "unserved": [1]})
def stop_access(stops: list[list], demand: list[list[float]], radius_m: float):
    require(stops and demand and len(stops)*len(demand) <= 100000 and type(radius_m) in (int, float)
            and .01 <= radius_m <= 100000, "Use up to 100000 point pairs and a radius of 0.01–100000 m")
    sites = {}
    for row in stops:
        require(len(row) == 3 and _id(row[0]) not in sites, "Provide unique [stop, longitude, latitude] entries")
        sites[row[0]] = _geo(row[1], row[2])
    assigned = {s: 0 for s in sites}
    total, covered, backup, unserved, nearest = 0, 0, 0, [], []
    for i, row in enumerate(demand):
        require(len(row) == 3 and type(row[2]) in (float, int) and 0 <= row[2] <= 1e12,
                "Use demand rows [longitude, latitude, nonnegative weight]")
        p, weight = _geo(*row[:2]), row[2]
        distances = [(_distance(p, q), name) for name, q in sites.items()]
        d, stop = min(distances)
        count = sum(m <= radius_m for m, _ in distances)
        nearest.append(dict(stop=stop, distance_m=d, within_radius=count))
        total += weight
        if count:
            covered += weight
            assigned[stop] += weight
            if count > 1:
                backup += weight
        else:
            unserved.append(i)
    require(total > 0, "Supply positive total demand")
    return dict(covered_weight=covered, total_weight=total, backup_weight=backup, coverage=covered/total,
                unserved=unserved, nearest=nearest, assigned_weight=assigned,
                model="Straight-line spherical distances only. Nearest stop takes covered weight, ties by stop ID.")
