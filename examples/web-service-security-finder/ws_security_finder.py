#!/usr/bin/env python3
"""Find what secures a Workday web-service (SOAP) operation on your own tenant.

    python ws_security_finder.py Get_Workers Put_Time_Clock_Events Hire_Employee
    python ws_security_finder.py --from-file operations.txt --out report.md
    python ws_security_finder.py --refresh Change_Job

A SOAP operation is secured in one of two places, and the name of the operation does not tell you which:

* a domain security policy, where a security group needs Get or Put (the integration permissions, which are separate
  from View and Modify);
* a business process security policy, where the operation is one of the process's initiating actions, listed as
  "<Operation> (Web Service)".

This script asks your tenant, through WQL, and reports for each operation you name: the domains that list it and
whether each policy is active, the security groups that hold Get or Put there, the kinds of group the domain accepts,
and any business process that lists the operation as a web service initiating action.

It only reads. Two WQL data sources are used: allDomains and allBusinessProcessTypes. Standard library only.

Set three environment variables before running:

    WORKDAY_API_HOST   the host your tenant's REST API answers on (as shown on your API client)
    WORKDAY_TENANT     the tenant name
    WORKDAY_TOKEN      a bearer access token whose user may query the two data sources
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DOMAIN_QUERY = ("SELECT domainName, webServiceOperations, get_OnlySecurityGroups, putSecurityGroups, allowedSecurityGroupTypes, "
                "policyIsActive, superDomain, usingParentPermissions FROM allDomains")
PROCESS_QUERY = ("SELECT businessProcessType, initiatingActionsForSecurityConfiguration, securityGroupTypesAllowedForInitiatingActions, "
                 "initiatedBy FROM allBusinessProcessTypes")
DOMAIN_PAGE = 10_000    # a few thousand rows in one page; it can take minutes to answer
PROCESS_PAGE = 200      # allBusinessProcessTypes is slow: larger pages timed out for the author
TIMEOUT = 600
KIND = re.compile(r"\s*\((Web Service|WS Background Process|DEPRECATED)\)\s*$")


def norm(name: str) -> str:
    """Put_Time_Clock_Events, "Put Time Clock Events (Web Service)" and Request_One-Time_Payment all compare equal to their words."""
    return re.sub(r"[^a-z0-9]+", " ", KIND.sub("", name).lower()).strip()


def names(value) -> list[str]:
    if not value:
        return []
    items = value if isinstance(value, list) else [value]
    return sorted({(i.get("descriptor") if isinstance(i, dict) else str(i)) or "" for i in items} - {""})


class Tenant:
    def __init__(self) -> None:
        missing = [k for k in ("WORKDAY_API_HOST", "WORKDAY_TENANT", "WORKDAY_TOKEN") if not os.environ.get(k)]
        if missing:
            sys.exit("Set these environment variables first: " + ", ".join(missing))
        host = os.environ["WORKDAY_API_HOST"].replace("https://", "").strip("/")
        self.base = f"https://{host}/ccx/api/wql/v1/{os.environ['WORKDAY_TENANT']}/data"
        self.headers = {"Authorization": f"Bearer {os.environ['WORKDAY_TOKEN']}", "Accept": "application/json"}

    def rows(self, query: str, page: int, label: str) -> list[dict]:
        out: list[dict] = []
        while True:
            url = self.base + "?" + urllib.parse.urlencode({"query": query, "limit": page, "offset": len(out)})
            body = self._get(url)
            batch = body.get("data") or []
            out += batch
            total = body.get("total") or 0
            print(f"  {label}: {len(out)} of {total}", file=sys.stderr, flush=True)
            if not batch or len(out) >= total:
                return out

    def _get(self, url: str) -> dict:
        for attempt in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=self.headers), timeout=TIMEOUT) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                text = exc.read().decode("utf-8", "replace")[:400]
                if exc.code in (401, 403):
                    sys.exit(f"Workday answered {exc.code}. The token's user needs access to the WQL data source in this query. {text}")
                if exc.code < 500 or attempt == 3:
                    sys.exit(f"Workday answered {exc.code}: {text}")
            except (urllib.error.URLError, TimeoutError) as exc:
                if attempt == 3:
                    sys.exit(f"No answer from Workday after four tries: {exc}")
            time.sleep(5 * (attempt + 1))
        return {}


def load(cache: Path, refresh: bool) -> tuple[list[dict], list[dict]]:
    cache.mkdir(parents=True, exist_ok=True)
    domains_file, processes_file = cache / "domains.json", cache / "business_processes.json"
    if refresh or not (domains_file.exists() and processes_file.exists()):
        tenant = Tenant()
        print("Reading your tenant (two WQL reads; the first run can take ten minutes or more)...", file=sys.stderr)
        domains_file.write_text(json.dumps(tenant.rows(DOMAIN_QUERY, DOMAIN_PAGE, "domains")), encoding="utf-8")
        processes_file.write_text(json.dumps(tenant.rows(PROCESS_QUERY, PROCESS_PAGE, "business process types")), encoding="utf-8")
    return json.loads(domains_file.read_text(encoding="utf-8")), json.loads(processes_file.read_text(encoding="utf-8"))


def index(domains: list[dict], processes: list[dict]) -> tuple[dict[str, list[dict]], dict[str, list[dict]]]:
    by_domain: dict[str, list[dict]] = {}
    for row in domains:
        for op in row.get("webServiceOperations") or []:
            by_domain.setdefault(norm(op.get("descriptor", "")), []).append({**row, "_listed_as": op.get("descriptor", "")})
    by_process: dict[str, list[dict]] = {}
    for row in processes:
        for action in row.get("initiatingActionsForSecurityConfiguration") or []:
            text = action.get("descriptor", "")
            if KIND.search(text):
                by_process.setdefault(norm(text), []).append({**row, "_listed_as": text})
    return by_domain, by_process


def report(operations: list[str], domains: list[dict], processes: list[dict]) -> str:
    by_domain, by_process = index(domains, processes)
    parents = {row.get("domainName"): row for row in domains}
    lines = ["# What secures each web-service operation on this tenant", "",
             f"Read from {len(domains)} domains and {len(processes)} business process types.", "", ""]
    summary = {"domain": 0, "process": 0, "inactive only": 0, "not found": 0}
    for operation in operations:
        key = norm(operation)
        in_domains, in_processes = by_domain.get(key, []), by_process.get(key, [])
        needs = "Get" if key.startswith("get ") else "Put"
        lines += [f"## {operation}", ""]
        if not in_domains and not in_processes:
            summary["not found"] += 1
            lines += ["Not listed by any domain or business process on this tenant. Check the spelling against the WSDL; an operation "
                      "your tenant's version does not have will not be listed either.", ""]
            continue
        active = [d for d in in_domains if d.get("policyIsActive")]
        if in_domains:
            summary["domain"] += 1
            if not active and not in_processes:
                summary["inactive only"] += 1
            lines.append(f"Domains that list it (a security group needs **{needs}** on one of them):")
            lines.append("")
            for d in sorted(in_domains, key=lambda r: (not r.get("policyIsActive"), r.get("domainName") or "")):
                source = d
                note = ""
                if d.get("usingParentPermissions") and d.get("superDomain"):
                    parent = names(d["superDomain"])[0]
                    source = parents.get(parent, d)
                    note = f" It takes its permissions from its parent, **{parent}**: change that policy."
                state = "active" if d.get("policyIsActive") else "**policy not active**: enable the policy before any grant can work"
                lines.append(f"- **{d.get('domainName')}** ({state}), listed as \"{d['_listed_as']}\".{note}")
                lines.append(f"  - Put held by: {', '.join(names(source.get('putSecurityGroups'))) or 'no group'}")
                lines.append(f"  - Get only held by: {', '.join(names(source.get('get_OnlySecurityGroups'))) or 'no group'}")
                lines.append(f"  - Kinds of group this domain accepts: {', '.join(names(d.get('allowedSecurityGroupTypes'))) or 'not stated'}")
            lines.append("")
        if in_processes:
            summary["process"] += 1
            lines.append("Business processes that list it as an initiating action (a security group needs that action on the process's "
                         "security policy):")
            lines.append("")
            for p in sorted(in_processes, key=lambda r: names(r.get("businessProcessType"))):
                lines.append(f"- **{', '.join(names(p.get('businessProcessType')))}**, initiating action \"{p['_listed_as']}\".")
                lines.append(f"  - Kinds of group allowed to initiate: {', '.join(names(p.get('securityGroupTypesAllowedForInitiatingActions'))) or 'not stated'}")
                lines.append(f"  - Groups that initiate this process today, across all of its initiating actions: "
                             f"{', '.join(names(p.get('initiatedBy'))) or 'no group'}")
            lines.append("")
    lines[4] = (f"Operations asked about: {len(operations)}. Listed by a domain: {summary['domain']}. A business process's web service "
                f"initiating action: {summary['process']}. Only behind a policy that is not active: {summary['inactive only']}. "
                f"Not found: {summary['not found']}.")
    lines.insert(5, "")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Find the domain or business process that secures a Workday SOAP operation on your tenant.")
    parser.add_argument("operations", nargs="*", help="operation names as the WSDL writes them, such as Get_Workers")
    parser.add_argument("--from-file", help="a text file with one operation name on each line")
    parser.add_argument("--cache", default=str(Path.home() / ".ws-security-finder"), help="where the two answers from the tenant are kept")
    parser.add_argument("--refresh", action="store_true", help="read the tenant again instead of using the kept answers")
    parser.add_argument("--out", help="write the report to this file instead of printing it")
    args = parser.parse_args()
    operations = list(args.operations)
    if args.from_file:
        operations += [line.strip() for line in Path(args.from_file).read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]
    if not operations:
        parser.error("name at least one operation, or give --from-file")
    domains, processes = load(Path(args.cache), args.refresh)
    text = report(operations, domains, processes)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"Wrote {args.out}", file=sys.stderr)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
