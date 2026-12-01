"""Write schedule.csv (for IFTTT applets) and pinterest_bulk.csv (Pinterest's own
bulk uploader, the no-IFTTT fallback) from pins.json.

Also writes pinterest_video_bulk.csv: the video pins, which IFTTT can't post, for one
upload in Pinterest (Settings > Import content). Keep that file within 30 days of the upload.

Usage: python3 make_schedule.py OWNER/REPO START_DATE [--days 1,3,5] [--time 20:30]
                                [--video-start YYYY-MM-DD] [--video-days 2]
START_DATE is YYYY-MM-DD; days are ISO weekdays (Mon=1). Times are America/New_York.
"""
import argparse, csv, datetime as dt, json, os
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDER_FIRST = ["s01", "r01", "s05", "s02", "r02", "s08", "s04", "r03", "s14"]  # holiday and winter pins go out in December

ap = argparse.ArgumentParser()
ap.add_argument("repo")
ap.add_argument("start")
ap.add_argument("--days", default="1,3,5")
ap.add_argument("--time", default="20:30")
ap.add_argument("--video-start")
ap.add_argument("--video-days", default="2")
a = ap.parse_args()
data = json.load(open(os.path.join(ROOT, "pins.json"), encoding="utf-8"))
pins = {p["id"]: p for p in data["pins"]}
ORDER_LAST = ["s06"]  # the one text-only Solen quote goes last: art and activity pins lead for parents
order = ORDER_FIRST + [i for i in pins if i not in ORDER_FIRST + ORDER_LAST] + ORDER_LAST
days = {int(x) for x in a.days.split(",")}
hh, mm = map(int, a.time.split(":"))
et = ZoneInfo("America/New_York")
d = dt.date.fromisoformat(a.start)
rows = []
for pid in order:
    while d.isoweekday() not in days:
        d += dt.timedelta(days=1)
    when = dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=et)
    p = pins[pid]
    rows.append(dict(id=pid, when_et=when.strftime("%Y-%m-%dT%H:%M"),
                     when_utc=when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
                     board=data["boards"][p["board"]], title=p["title"], description=p["description"],
                     link=data["links"][p["link"]],
                     image_url=f"https://raw.githubusercontent.com/{a.repo}/main/pins/{pid}.png",
                     keywords=", ".join(p.get("keywords", []))))
    d += dt.timedelta(days=1)
with open(os.path.join(ROOT, "schedule.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
with open(os.path.join(ROOT, "pinterest_bulk.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Title", "Media URL", "Pinterest board", "Thumbnail", "Description", "Link", "Publish date", "Keywords"])
    for r in rows:
        w.writerow([r["title"], r["image_url"], r["board"], "", r["description"], r["link"], r["when_utc"], r["keywords"]])
print(len(rows), "pins from", rows[0]["when_et"], "to", rows[-1]["when_et"])

vd = dt.date.fromisoformat(a.video_start or a.start)
vdays = {int(x) for x in a.video_days.split(",")}
vrows = []
for v in data.get("video_pins", []):
    while vd.isoweekday() not in vdays:
        vd += dt.timedelta(days=1)
    when = dt.datetime(vd.year, vd.month, vd.day, hh, mm, tzinfo=et)
    vrows.append([v["title"], f"https://raw.githubusercontent.com/{a.repo}/main/videos/{v['video']}.mp4",
                  data["boards"][v["board"]], str(v["thumb_seconds"]), v["description"], data["links"][v["link"]],
                  when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"), ", ".join(v["keywords"])])
    vd += dt.timedelta(days=1)
with open(os.path.join(ROOT, "pinterest_video_bulk.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Title", "Media URL", "Pinterest board", "Thumbnail", "Description", "Link", "Publish date", "Keywords"])
    w.writerows(vrows)
print(len(vrows), "video pins", vrows[0][6] if vrows else "", "to", vrows[-1][6] if vrows else "", "UTC")
