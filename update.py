#!/usr/bin/env python3
"""Rebuilds the public list of US nurse hiring events from the file NursingJobs.Now publishes: README.md, one page per state
with several, and the same rows as data. Standard library only.

    LIST=events python3 update.py

Which events are on it, their hours and their addresses come from that file (https://nursingjobs.now/nurse-hiring-events.json).
This script only lays them out, leaves out what is over, and writes nothing when the file looks broken.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request

SOURCE = os.environ.get("SOURCE", "https://nursingjobs.now/nurse-hiring-events.json")
SITE = "https://nursingjobs.now"
# A list built from a file on disk may be ahead of the site, so it names no page of ours the site may not serve yet. The
# daily run reads the live file and adds them.
LIVE = SOURCE.startswith("http")
OWNER = "founden-bot"
ROOT = os.environ.get("ROOT", os.path.dirname(os.path.abspath(__file__)))
LISTS = {"events": {"repo": "Nurse-Hiring-Events", "title": "Nurse Hiring Events and Job Fairs", "tag": "utm_source=github&utm_medium=nurse-events-list", "email": "Email me the events"}}
EMAIL_FORM = "#program-alert"  # where the page's own email form stands (apps/app/src/components/EmailJump.tsx)
FEWEST = 5       # fewer events than this is a broken file, not a list
STATE_MIN = 3    # a state has its own page from this many events
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def text(value):
    return re.sub(r"\s+", " ", str(value or "")).replace("|", ", ").replace("[", "(").replace("]", ")").replace("<", "").replace(">", "").strip()


def day(iso):
    return f"{MONTHS[int(iso[5:7]) - 1][:3]} {int(iso[8:10])}, {iso[:4]}"


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def main():
    me = LISTS["events"]

    def link(url):
        base, _, section = url.partition("#")
        return f"{base}{'&' if '?' in base else '?'}{me['tag']}{'#' + section if section else ''}"

    if SOURCE.startswith("http"):
        req = urllib.request.Request(SOURCE, headers={"User-Agent": "nursingjobsnow-public-list/1.0", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=90) as r:
            doc = json.load(r)
    else:
        with open(SOURCE) as f:
            doc = json.load(f)
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    events = [e for e in doc["events"] if (e["ends"] or e["starts"])[:10] >= today]
    if len(events) < FEWEST:
        sys.exit(f"{len(events)} events read: keeping the last list")
    month, read = doc["month"], day(doc["read"])
    employers = {e["employer"] for e in events}
    online = [e for e in events if e["online"]]
    grads = [e for e in events if {"New graduates", "Students"} & set(e["for"])]
    aides = [e for e in events if {"LPNs", "CNAs"} & set(e["for"])]
    states = {}
    for e in events:
        if e["state_name"]:
            states.setdefault(e["state_name"], []).append(e)
    ranked = sorted(states.items(), key=lambda x: (-len(x[1]), x[0]))

    def rows(some):
        out = ["| When | Event | Employer | Where | Sign up by |", "|---|---|---|---|---|"]
        for e in some:
            target = link(e["posting"] or e["jobs"])
            out.append(f"| {text(e['when'])} | [{text(e['title'])}]({target}) | {text(e['employer'])} | {text(e['where'])} | {text(e['sign_up_by_words'])} |")
        return out

    written = {}

    def page(path, title, description, lines):
        # GitHub Pages makes the README the home page only when it carries no front matter.
        head = [] if path == "README.md" else ["---", f"title: {json.dumps(title)}", f"description: {json.dumps(description)}", "---", ""]
        written[path] = "\n".join([*head, f"# {title}", "", *lines, ""])

    for name, some in ranked:
        if len(some) >= STATE_MIN:
            page(f"states/{slug(name)}.md", f"Nurse Hiring Events and Job Fairs in {name}, {month}",
                 f"{len(some)} coming days on which employers in {name} meet nurses to hire them. Updated every day.",
                 [f"**{len(some)} events ahead, the soonest first. Updated {read}.**", "", *rows(some), "",
                  f"An online event is listed under the state its jobs are in. [The next events by email]({link(SITE + '/nurse-hiring-events' + EMAIL_FORM)}) · [All events](../README.md)"])

    first = events[0]
    page("README.md", f"{me['title']}, {month}",
         f"{len(events)} coming days on which US hospitals, clinics and nursing homes meet RNs, LPNs, CNAs and new graduates to hire them. Updated every day.",
         [f"The days US hospitals, dialysis clinics and nursing homes meet nurses to hire them: hiring events, career fairs, open houses and information sessions, in person and online.", "",
          f"**{len(events)} events at {len(employers)} employers, {len(online)} of them online. Updated {read}.** Next: {text(first['title'])}, {text(first['employer'])}, {text(first['when'])}.", "",
          f"[NursingJobs.Now]({link(SITE + ('/nurse-hiring-events' if LIVE else '/new-grad-nurse-jobs'))}) reads the employers' own event calendars and job postings every day, and this list follows. An event leaves the list when it is over. Events by invitation only are not on it.", "",
          "Where an event was announced in a job posting, its name opens that posting, which says how to sign up. For the others it opens the employer's open jobs: sign up on the employer's careers site, under Events. Confirm the hour before you travel.", "",
          *([f"- All events in your calendar app: [subscribe or download]({doc['calendar']})",
             f"- The next events by email: [nursingjobs.now/nurse-hiring-events]({link(SITE + '/nurse-hiring-events' + EMAIL_FORM)})"] if LIVE else []),
          f"- New graduate? [New grad nurse jobs and residencies, 2027](https://github.com/{OWNER}/2027-New-Grad-Nurse-Jobs)",
          f"- Open jobs by state: [registered nurses](https://github.com/{OWNER}/Registered-Nurse-Jobs-2027), [nurse practitioners](https://github.com/{OWNER}/Nurse-Practitioner-Jobs-2027), [LPNs and LVNs](https://github.com/{OWNER}/LPN-LVN-Jobs-2027), [CNAs and patient care techs](https://github.com/{OWNER}/CNA-and-Patient-Care-Tech-Jobs-2027), [travel nurses](https://github.com/{OWNER}/Travel-Nurse-Jobs-2027)",
          f"- Want to become a nursing assistant? [Paid CNA training by state](https://github.com/{OWNER}/Paid-CNA-Training-by-State-2027)",
          f"- Still in school? [Nurse externships, summer 2027](https://github.com/{OWNER}/Summer-2027-Nurse-Externships)",
          "- The same list as data: [data/events.json](data/events.json), free to reuse with credit (CC BY 4.0)", "",
          "## Every event, the soonest first", "", *rows(events), "",
          *(["## Online events", "", *rows(online), ""] if online else []),
          *(["## For new graduate nurses and nursing students", "", *rows(grads), ""] if grads else []),
          *(["## For LPNs and nursing assistants", "", *rows(aides), ""] if aides else []),
          "## By state", "",
          ", ".join(f"[{n}](states/{slug(n)}.md) ({len(s)})" if len(s) >= STATE_MIN else f"{n} ({len(s)})" for n, s in ranked), "",
          "## What to bring", "",
          "Printed copies of your resume, your license number and state (or your graduation and NCLEX dates), your BLS card, a photo ID for the front desk, and the names of two people who will speak for you."])

    base = f"https://{OWNER}.github.io/{me['repo']}/"
    written["data/events.json"] = json.dumps({"source": doc["source"], "read": doc["read"], "events": events}, indent=1, ensure_ascii=False) + "\n"
    written["data/pages.txt"] = "\n".join([base] + sorted(base + p[:-3] + ".html" for p in written if p.startswith("states/"))) + "\n"
    old = os.path.join(ROOT, "states")
    for name in os.listdir(old) if os.path.isdir(old) else []:
        if f"states/{name}" not in written:
            os.remove(os.path.join(old, name))
    for path, body in written.items():
        full = os.path.join(ROOT, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(body)
    print(f"{len(events)} events, {len(ranked)} states, {sum(p.startswith('states/') for p in written)} state pages")


if __name__ == "__main__":
    main()
