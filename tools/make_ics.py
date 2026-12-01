#!/usr/bin/env python3
"""从 plan.json 生成 calendar.ics,供苹果日历等订阅。用法: python3 tools/make_ics.py"""
import json, re, html, datetime as dt, os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))

def txt(s):
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s)

def esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

def fold(line):
    b = line.encode("utf-8"); out = []; cur = b""
    for ch in line:
        c = ch.encode("utf-8")
        if len(cur) + len(c) > (75 if not out else 74):
            out.append(cur); cur = b""
        cur += c
    out.append(cur)
    return "\r\n ".join(x.decode("utf-8") for x in out)

stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//training-plan//5K//ZH", "CALSCALE:GREGORIAN",
     "METHOD:PUBLISH", "X-WR-CALNAME:5K训练课表", "X-WR-TIMEZONE:America/Los_Angeles",
     "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"]
for w in d["weeks"]:
    for x in w["days"]:
        if x["t"] == "rest" and (x.get("actual") or ["休息"])[0] in ("休息", "不安排训练"):
            continue
        y, m, dd = map(int, x["key"].split("-"))
        day = dt.date(y, m, dd)
        km = x.get("km") or 0
        head = x["title"] if x["title"].startswith(x["tag"]) else f"{x['tag']} · {x['title']}"
        summary = head + (f" · {km:g}公里" if km else "")
        if x.get("score") is not None:
            summary = f"✓{x['score']}分 " + summary
        elif x.get("status") == "skip":
            summary = "✗ " + summary
        desc = ["计划:"] + ["- " + txt(i) for i in x.get("plan", [])]
        if x.get("actual"):
            desc += ["", "实际:"] + ["- " + txt(i) for i in x["actual"]]
        if x.get("scoreNote"):
            desc += ["", f"评分 {x.get('score')}/10:{x['scoreNote']}"]
        desc += ["", "课表:https://plantatree2023.github.io/training-plan/"]
        L += ["BEGIN:VEVENT", f"UID:{x['key']}@training-plan", f"DTSTAMP:{stamp}",
              f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{day + dt.timedelta(1):%Y%m%d}",
              "TRANSP:TRANSPARENT", fold("SUMMARY:" + esc(summary)), fold("DESCRIPTION:" + esc("\n".join(desc))),
              "END:VEVENT"]
L.append("END:VCALENDAR")
open(os.path.join(root, "calendar.ics"), "w", encoding="utf-8", newline="").write("\r\n".join(L) + "\r\n")
print("events:", sum(1 for l in L if l == "BEGIN:VEVENT"))
