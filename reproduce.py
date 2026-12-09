#!/usr/bin/env python3
"""
Reproduces the figures cited about PM2.5 readings near Holly Ridge, Louisiana.

Usage:
    python3 reproduce.py                       # compute from the CSV snapshot in ./data
    python3 reproduce.py --download            # re-download the four AirBeam records from AirCasting, then compute
    python3 reproduce.py --download-official   # re-download the official hourly data from AirNow, then compute
                                               # (about 3,150 files of roughly 0.7 MB each; slow)

Standard library only. Python 3.8+.

AirBeam timestamps are local clock time (US Central), as AirCasting publishes them.
Official-monitor timestamps are the UTC beginning of each hour, as AirNow publishes them.
"""
import csv, json, math, os, sys, subprocess, urllib.request, calendar
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
AIRCASTING = "https://aircasting.org/api/v3/fixed_measurements?stream_id={sid}&start_time={t0}&end_time={t1}"
AIRNOW = "https://files.airnowtech.org/airnow/{y}/{ymd}/HourlyData_{ymdh}.dat"

# AirCasting stream IDs for the four sessions posted under the username "Drew Hawkins".
# "story_monitor" is the unit the story reports figures from (session 1969544).
# The three other units are named here by AirCasting session ID.
AIRBEAM = {"story_monitor": 2913029, "unit_1969379": 2912716, "unit_1969363": 2912648, "unit_1969351": 2912600}

# Reference point for distances: Holly Ridge, to two decimal places (about half a mile).
REF_LAT, REF_LON = 32.55, -91.66
MONROE = "220730004"          # AirNow site ID of the nearest official monitor
MIN_COVERAGE = 0.75           # an official monitor is used if it reported at least this share of hours

# Periods. The story monitor's first reading is 1:26 pm Central (CDT) on July 22, 2026.
PUBLICATION_DAY_END = datetime(2026, 11, 23, 23, 59, 59)   # story published Nov. 23, 2026
PUBLICATION_TIME = datetime(2026, 11, 23, 17, 17)          # time shown on the article page (5:17 pm CST)
END = datetime(2026, 12, 7, 23, 59, 59)                    # last complete day in the snapshot
END_LABEL = "Dec. 7"
OCT1 = datetime(2026, 10, 1)
SNAPSHOT_FROM = datetime(2026, 7, 20)
SNAPSHOT_TO = datetime(2026, 12, 8)                        # exclusive

# The same periods for official monitors, as UTC hour beginnings.
OFF_START = datetime(2026, 7, 22, 18)       # hour beginning 1 pm CDT July 22, which contains the story monitor's first reading
OFF_END = datetime(2026, 12, 8, 5)          # hour beginning 11 pm CST Dec. 7
OFF_END_PUB = datetime(2026, 11, 24, 5)     # hour beginning 11 pm CST Nov. 23
AFTER_PUB = datetime(2026, 11, 24)          # first full day after publication
DST_ENDS_UTC = datetime(2026, 11, 1, 7)     # clocks went back at 2 am CDT on Nov. 1


# ---------- download ----------
def get(url, timeout=240):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.read()
    except Exception:
        return subprocess.run(["curl", "-sL", "-m", str(timeout), "--retry", "3", url], capture_output=True).stdout

def ms(dt):
    return calendar.timegm(dt.timetuple()) * 1000

def download_airbeam():
    os.makedirs(DATA, exist_ok=True)
    for name, sid in AIRBEAM.items():
        rows, t = [], SNAPSHOT_FROM
        while t < SNAPSHOT_TO:
            t2 = min(t + timedelta(days=7), SNAPSHOT_TO)
            for m in json.loads(get(AIRCASTING.format(sid=sid, t0=ms(t), t1=ms(t2) - 1)).decode("utf-8")):
                rows.append((datetime(1970, 1, 1) + timedelta(milliseconds=m["time"]), float(m["value"])))
            t = t2
        rows.sort(key=lambda r: r[0])
        with open(os.path.join(DATA, f"airbeam_{name}.csv"), "w", newline="") as f:
            w = csv.writer(f); w.writerow(["local_time", "pm25_ug_m3"])
            w.writerows((t.strftime("%Y-%m-%d %H:%M:%S"), v) for t, v in rows)
        print(f"downloaded airbeam_{name}: {len(rows)} readings")

def airnow_hour(utc, wanted):
    """PM2.5 rows for the wanted site IDs from one AirNow hourly file."""
    raw = get(AIRNOW.format(y=utc.strftime("%Y"), ymd=utc.strftime("%Y%m%d"), ymdh=utc.strftime("%Y%m%d%H")), 90)
    out = []
    for line in raw.decode("latin-1").splitlines():
        f = line.split("|")
        if len(f) > 7 and f[5] == "PM2.5" and f[2] in wanted:
            out.append((f[2], utc, float(f[7])))
    return out

def download_official(start=datetime(2026, 7, 21, 0), end=OFF_END, path=None):
    sites = load_sites()
    hours = []
    t = start
    while t <= end:
        hours.append(t); t += timedelta(hours=1)
    print(f"downloading {len(hours)} AirNow hourly files ...")
    with ThreadPoolExecutor(8) as ex:
        chunks = list(ex.map(lambda h: airnow_hour(h, sites), hours))
    rows = sorted(r for c in chunks for r in c)
    with open(path or os.path.join(DATA, "official_hourly.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["aqs_id", "site", "utc_hour_beginning", "pm25_ug_m3"])
        w.writerows((a, sites[a]["site"], u.strftime("%Y-%m-%d %H:%M"), v) for a, u, v in rows)
    print(f"downloaded official data: {len(rows)} site-hours")


# ---------- load ----------
def load_airbeam(name):
    with open(os.path.join(DATA, f"airbeam_{name}.csv"), newline="") as f:
        r = csv.reader(f); next(r)
        return [(datetime.strptime(t, "%Y-%m-%d %H:%M:%S"), float(v)) for t, v in r]

def miles(lat1, lon1, lat2, lon2):
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lon2 - lon1)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 3958.7613 * math.asin(math.sqrt(h))

def load_sites():
    with open(os.path.join(DATA, "official_sites.csv"), newline="") as f:
        sites = {r["aqs_id"]: r for r in csv.DictReader(f)}
    for s in sites.values():
        s["miles"] = miles(REF_LAT, REF_LON, float(s["latitude"]), float(s["longitude"]))
    return sites

def load_official():
    out = defaultdict(dict)
    with open(os.path.join(DATA, "official_hourly.csv"), newline="") as f:
        r = csv.reader(f); next(r)
        for aqs, _site, t, v in r:
            out[aqs][datetime.strptime(t, "%Y-%m-%d %H:%M")] = float(v)
    return out


# ---------- arithmetic ----------
def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)

def median(xs):
    xs = sorted(xs); n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2

def corr(x, y):
    mx, my = mean(x), mean(y)
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y)) ** 0.5

def between(rows, a=None, b=None):
    return [(t, v) for t, v in rows if (a is None or t >= a) and (b is None or t <= b)]

def hourly_means(rows):
    g = defaultdict(list)
    for t, v in rows: g[t.replace(minute=0, second=0)].append(v)
    return {k: mean(v) for k, v in g.items()}

def daily_means(rows):
    g = defaultdict(list)
    for t, v in rows: g[t.date()].append(v)
    return {k: mean(v) for k, v in g.items()}

def monthly_means(rows):
    g = defaultdict(list)
    for t, v in rows: g[(t.year, t.month)].append(v)
    return {k: mean(v) for k, v in sorted(g.items())}

def central(utc):
    return utc - timedelta(hours=5 if utc < DST_ENDS_UTC else 6)

def flat_share(rows, min_run=120):
    """Share of readings that sit inside a run of >= min_run consecutive identical values."""
    seen, vals = set(), []
    for t, v in rows:
        if t not in seen:
            seen.add(t); vals.append(v)
    inside, longest, i = 0, 0, 0
    while i < len(vals):
        j = i
        while j < len(vals) and vals[j] == vals[i]: j += 1
        if j - i >= min_run: inside += j - i
        longest = max(longest, j - i); i = j
    return 100 * inside / len(vals), longest

def site_stats(off, sites, end):
    """Each official monitor's average and coverage over OFF_START..end."""
    total = int((end - OFF_START).total_seconds() // 3600) + 1
    st = {}
    for aqs, hrs in off.items():
        vals = [(t, v) for t, v in hrs.items() if OFF_START <= t <= end]
        if vals:
            st[aqs] = dict(avg=mean(v for _, v in vals), cov=len(vals) / total, last=max(t for t, _ in vals),
                           miles=sites[aqs]["miles"], site=sites[aqs]["site"], state=sites[aqs]["state"])
    return st, total

def summarize(st, ids, j):
    a = [st[i]["avg"] for i in ids]
    return (f"{len(a):2d} monitors | mean {mean(a):5.2f} | median {median(a):5.2f} | range {min(a):5.2f} to {max(a):5.2f} | "
            f"{sum(1 for x in a if x > j)} above the story monitor's average, {sum(1 for x in a if x < j)} below")


def main():
    if "--download" in sys.argv: download_airbeam()
    if "--download-official" in sys.argv: download_official()
    J = load_airbeam("story_monitor"); sites = load_sites(); off = load_official()
    first = J[0][0]
    out = []
    def p(s=""): out.append(s); print(s)

    p("PM2.5 near Holly Ridge, Louisiana: figures and how they are computed")
    p(f"Story monitor: {len(J)} readings, first {first}, last {J[-1][0]}")
    p()

    # --- 1. Regional comparison
    j_end = between(J, None, END); jmean = mean(v for _, v in j_end)
    st, total = site_stats(off, sites, OFF_END)
    ok = sorted((a for a in st if st[a]["cov"] >= MIN_COVERAGE), key=lambda a: st[a]["miles"])
    within = lambda mi: [a for a in ok if st[a]["miles"] <= mi]
    p(f"1. Regional comparison, July 22 (story monitor's first reading) through {END_LABEL}")
    p(f"   Story monitor, average of all readings:  {jmean:.2f}")
    p(f"   Monroe, the nearest official monitor:    {st[MONROE]['avg']:.2f}")
    p(f"   Official monitors within 150 miles:      {summarize(st, within(150), jmean)}")
    p(f"   Official monitors within 200 miles:      {summarize(st, within(200), jmean)}")
    p()
    p(f"   Every AirNow site within 205 miles that reported hourly PM2.5 in the period ({total} hours):")
    p(f"      {'site':28s} {'state':5s} {'miles':>5s} {'average':>8s} {'hours reported':>15s}   last hour reported (UTC)")
    for a in sorted(st, key=lambda a: st[a]["miles"]):
        s = st[a]; flag = "" if s["cov"] >= MIN_COVERAGE else "   <- excluded, under 75% of hours"
        p(f"      {s['site']:28s} {s['state']:5s} {s['miles']:5.0f} {s['avg']:8.2f} {100 * s['cov']:14.0f}%   {s['last']:%Y-%m-%d %H:%M}{flag}")
    none = [f"{s['site']} ({s['state']}, {s['miles']:.0f} mi, {s['airnow_status'].lower()})" for a, s in sorted(sites.items(), key=lambda x: x[1]["miles"]) if a not in st]
    p(f"   Listed by AirNow for PM2.5 but no hourly PM2.5 in the period: {'; '.join(none)}")
    p()
    p("   The same comparison under other choices:")
    for mi in (100, 125, 150, 175, 200, 205):
        p(f"      within {mi} miles:              {summarize(st, within(mi), jmean)}")
    p(f"      ten nearest:                   {summarize(st, ok[:10], jmean)}")
    p(f"      within 150 miles, no Monroe:   {summarize(st, [a for a in within(150) if a != MONROE], jmean)}")
    full = [a for a in within(150) if st[a]["last"] >= OFF_END - timedelta(days=5)]
    p(f"      within 150 miles, only monitors still reporting in the last five days: {summarize(st, full, jmean)}")
    # Matched hours: official monitors averaged only over clock hours in which the story monitor reported
    jhours = set(hourly_means(j_end))
    def matched(a):
        return mean(v for t, v in off[a].items() if OFF_START <= t <= OFF_END and central(t) in jhours)
    p(f"   Counting only hours when the story monitor was reporting (it was offline Sept. 11 to 24):")
    p(f"      Monroe:                        {matched(MONROE):.2f}")
    p(f"      within 150 miles:              mean {mean(matched(a) for a in within(150)):.2f}")
    # Same clock hours at both sites: hours in which the story monitor and Monroe both reported
    jh_m = hourly_means(j_end)
    mon_m = {central(t): v for t, v in off[MONROE].items() if OFF_START <= t <= OFF_END}
    for label, end in [("5:17 pm Nov. 23", PUBLICATION_TIME), (END_LABEL, END)]:
        both = [k for k in jh_m if k in mon_m and k <= end]
        p(f"   Hours when both reported, through {label}: {len(both)} hours | story monitor {mean(jh_m[k] for k in both):.2f} | Monroe {mean(mon_m[k] for k in both):.2f}")
    st_pub, _ = site_stats(off, sites, OFF_END_PUB)
    jpub_mean = mean(v for _, v in between(J, None, PUBLICATION_DAY_END))
    ok_pub = [a for a in st_pub if st_pub[a]["cov"] >= MIN_COVERAGE]
    p(f"   Through Nov. 23 instead (story monitor average {jpub_mean:.2f}, Monroe {st_pub[MONROE]['avg']:.2f}):")
    for mi in (150, 200):
        p(f"      within {mi} miles:              {summarize(st_pub, [a for a in ok_pub if st_pub[a]['miles'] <= mi], jpub_mean)}")
    p()
    p("   Monthly averages (story monitor / Monroe), by local calendar month:")
    jm = monthly_means(j_end)
    mm = monthly_means([(central(t), v) for t, v in off[MONROE].items() if OFF_START <= t <= OFF_END])
    for k in jm: p(f"      {k[0]}-{k[1]:02d}:  {jm[k]:5.2f} / {mm[k]:5.2f}")
    p()

    # --- 2. Short-term standard
    d = daily_means(j_end); top = max(d, key=d.get)
    p("2. EPA 24-hour standard is 35 (annual standard is 9.0)")
    p(f"   Highest calendar-day average at the story monitor: {d[top]:.2f} on {top}")
    p(f"   Days above 35:                                    {sum(1 for v in d.values() if v > 35)} of {len(d)}")
    p()

    # --- 3. Record at publication
    j_pub = between(J, None, PUBLICATION_DAY_END); h = hourly_means(j_pub)
    j_pubt = between(J, None, PUBLICATION_TIME)
    p("3. Story monitor record at publication (Nov. 23)")
    p(f"   Average through end of day Nov. 23:               {mean(v for _, v in j_pub):.2f}")
    p(f"   Average through 5:17 pm Nov. 23:                  {mean(v for _, v in j_pubt):.2f}")
    p(f"   Share of hourly averages at or above 9:           {100 * sum(1 for v in h.values() if v >= 9) / len(h):.1f}%  ({len(h)} hours)")
    p(f"   Share of individual readings at or above 9:       {100 * sum(1 for _, v in j_pub if v >= 9) / len(j_pub):.1f}%")
    p(f"   Average from Oct. 1 through 5:17 pm Nov. 23:      {mean(v for _, v in between(J, OCT1, PUBLICATION_TIME)):.2f}")
    p(f"   Average from Oct. 1 through {END_LABEL}:              {mean(v for _, v in between(J, OCT1, END)):.2f}")
    p()

    # --- 4. Other units
    p(f"4. The three other Holly Ridge units, each over its own record through {END_LABEL}")
    jd = {k: v for k, v in daily_means(j_end).items()}
    jn = defaultdict(int)
    for t, _ in j_end: jn[t.date()] += 1
    for name in ["unit_1969363", "unit_1969351", "unit_1969379", "story_monitor"]:
        rows = between(load_airbeam(name), None, END); m = mean(v for _, v in rows); share, longest = flat_share(rows)
        extra = ""
        if name != "story_monitor":
            un = defaultdict(int)
            for t, _ in rows: un[t.date()] += 1
            ud = daily_means(rows)
            days = [k for k in ud if k in jd and un[k] >= 720 and jn[k] >= 720]
            extra = f" | story monitor's average is {jmean / m:.2f} times this | daily correlation with story monitor {corr([jd[k] for k in days], [ud[k] for k in days]):.2f} ({len(days)} days)"
        p(f"   {name:13s} average {m:.2f} | last reading {rows[-1][0]} | {share:4.1f}% of readings in runs of 2+ hours at one value{extra}")
    p("   All AirBeam readings are whole numbers, so long runs at one value are expected when levels are low.")
    p()

    # --- 5. Running average
    p("5. Story monitor running average from the first reading (average of all readings up to each moment)")
    s, n, best, best_t, last_118 = 0.0, 0, 0.0, None, None
    for t, v in j_pub:
        s += v; n += 1; ra = s / n
        if ra >= 11.75: last_118 = t
        if t >= first + timedelta(days=2) and ra > best: best, best_t = ra, t
    p(f"   Peak after the first two days:                    {best:.2f} at {best_t}")
    p(f"   Last moment it was 11.75 or higher:               {last_118}")
    p(f"   Value at end of day Nov. 23:                      {s / n:.2f}")
    hits = []
    day = (first + timedelta(days=2)).date()
    while day <= PUBLICATION_DAY_END.date():
        rows = between(J, None, datetime(day.year, day.month, day.day, 23, 59, 59))
        for label, val in [("all readings", mean(v for _, v in rows)), ("hourly averages", mean(hourly_means(rows).values())), ("daily averages", mean(daily_means(rows).values()))]:
            if 11.75 <= val < 11.85: hits.append((str(day), label, round(val, 2)))
        day += timedelta(days=1)
    p(f"   End dates (July 24 on) where the average from the first reading rounds to 11.8: {hits if hits else 'none'}")
    p()

    # --- 6. The story's test applied to Monroe
    p("6. Share of hourly values at or above 9 since July 22, as of each date (story monitor hourly averages / Monroe hourly values)")
    mon = {central(t): v for t, v in off[MONROE].items() if OFF_START <= t <= OFF_END}
    jh_all = hourly_means(j_end)
    def share(h, end): 
        v = [x for t, x in h.items() if t <= end]; return 100 * sum(1 for x in v if x >= 9) / len(v)
    for label, end in [("Aug. 31", datetime(2026, 8, 31, 23, 59, 59)), ("Sept. 30", datetime(2026, 9, 30, 23, 59, 59)), ("Oct. 31", datetime(2026, 10, 31, 23, 59, 59)), ("Nov. 23", PUBLICATION_DAY_END), (END_LABEL, END)]:
        p(f"   through {label:9s} story monitor {share(jh_all, end):5.1f}% | Monroe {share(mon, end):5.1f}%")
    behind, day = 0, datetime(2026, 7, 29, 23, 59, 59)
    while day <= END:
        behind += share(mon, day) < share(jh_all, day); day += timedelta(days=1)
    p(f"   Days from July 29 on when Monroe's share was below the story monitor's share: {behind}")
    p()

    # --- 7. Short spikes
    p("7. Short spikes at the story monitor")
    tmax, vmax = max(j_end, key=lambda r: r[1])
    p(f"   Highest single reading:                           {vmax:.0f} at {tmax}")
    hmax = max(jh_all, key=jh_all.get)
    p(f"   Highest hourly average:                           {jh_all[hmax]:.1f} in the hour beginning {hmax} (Monroe that hour: {mon.get(hmax, float('nan')):.1f})")
    over = [v for _, v in j_end if v > 35]
    p(f"   Readings above 35:                                {len(over)} of {len(j_end)} ({100 * len(over) / len(j_end):.2f}%)")
    p(f"   Average through {END_LABEL} without them:              {mean(v for _, v in j_end if v <= 35):.2f} (with them: {jmean:.2f})")
    p()

    # --- 8. Since publication
    p(f"8. Since the story was published: Nov. 24 through {END_LABEL} (story monitor average of all readings / Monroe average of hourly values)")
    j_after = between(J, AFTER_PUB, END)
    m_after = [(t, v) for t, v in mon.items() if t >= AFTER_PUB]
    p(f"   Whole period:                                     {mean(v for _, v in j_after):.2f} / {mean(v for _, v in m_after):.2f}")
    jd_after = daily_means(j_after); md_after = daily_means(m_after)
    higher = sum(1 for k in jd_after if k in md_after and jd_after[k] > md_after[k])
    p(f"   Days the story monitor's daily average was above Monroe's: {higher} of {len([k for k in jd_after if k in md_after])}")
    p("   Daily averages:")
    for k in sorted(jd_after):
        p(f"      {k}:  {jd_after[k]:5.2f} / {md_after.get(k, float('nan')):5.2f}")
    after = [r for r in j_end if r[0] >= AFTER_PUB]
    t2, v2 = max(after, key=lambda r: r[1])
    h2 = max((k for k in jh_all if k >= AFTER_PUB), key=jh_all.get)
    p(f"   Highest single reading in this period:            {v2:.0f} at {t2}")
    p(f"   Highest hourly average in this period:            {jh_all[h2]:.1f} in the hour beginning {h2} (Monroe that hour: {mon.get(h2, float('nan')):.1f})")
    p()

    # --- 9. Windows that reproduce the story's figures
    # Using only readings available at publication (through 5:17 pm Nov. 23), find periods that contain
    # the story's highest reading (252), have an average of all readings that rounds to 11.8, and have a
    # share of hourly averages at or above 9 that rounds to 68%.
    p("9. Periods in the record at publication that reproduce the story's figures (average 11.8, 68% of hours at or above 9, highest reading 252)")
    rec = between(J, None, PUBLICATION_TIME)
    tpk, vpk = max(rec, key=lambda r: r[1])
    p(f"   Highest reading in the record at publication:     {vpk:.0f} at {tpk}")
    hsum, hcnt = defaultdict(float), defaultdict(int)
    for t, v in rec:
        k = t.replace(minute=0, second=0, microsecond=0); hsum[k] += v; hcnt[k] += 1
    hours = sorted(hsum)
    ps, pn, pg = [0.0], [0], [0]
    for k in hours:
        ps.append(ps[-1] + hsum[k]); pn.append(pn[-1] + hcnt[k]); pg.append(pg[-1] + (hsum[k] / hcnt[k] >= 9))
    ipk = hours.index(tpk.replace(minute=0, second=0, microsecond=0))
    def stats(i, j):   # hours[i] through hours[j], inclusive
        avg = (ps[j + 1] - ps[i]) / (pn[j + 1] - pn[i]); sh = 100 * (pg[j + 1] - pg[i]) / (j + 1 - i)
        return avg, sh
    is_avg = lambda a: 11.75 <= a < 11.85
    is_share = lambda s: 67.5 <= s < 68.5
    # Whole calendar days
    first_i, last_i = {}, {}
    for i, k in enumerate(hours):
        first_i.setdefault(k.date(), i); last_i[k.date()] = i
    days = sorted(first_i)
    p("   Whole calendar days containing the 252 reading, with an average that rounds to 11.8:")
    whole = 0
    for a in days:
        for b in days:
            i, j = first_i[a], last_i[b]
            if i > ipk or j < ipk: continue
            avg, sh = stats(i, j)
            if is_avg(avg):
                whole += is_share(sh)
                p(f"      {a} to {b} ({(b - a).days + 1:2d} days): average {avg:.2f} | {sh:.2f}% of hours at or above 9")
    p(f"   Whole-day periods that match all three figures:   {whole}")
    # Any clock-hour boundaries
    hits = []
    for i in range(ipk + 1):
        for j in range(ipk, len(hours)):
            avg, sh = stats(i, j)
            if is_avg(avg) and is_share(sh): hits.append((hours[i], hours[j]))
    p(f"   Periods starting and ending on any clock hour that match all three figures: {len(hits)}")
    if hits:
        length = lambda h: (h[1] - h[0]).total_seconds() / 86400 + 1 / 24
        p(f"      earliest start {min(h[0] for h in hits)} | latest start {max(h[0] for h in hits)}")
        p(f"      earliest end   {min(h[1] for h in hits)} | latest end   {max(h[1] for h in hits)}  (hour beginning)")
        p(f"      shortest {min(map(length, hits)):.1f} days | longest {max(map(length, hits)):.1f} days")
    with open(os.path.join(HERE, "results.txt"), "w") as f: f.write("\n".join(out) + "\n")

if __name__ == "__main__":
    main()
