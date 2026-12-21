# Web service security finder

## What it is

A small Python script that answers the question every SOAP integration starts with: "which security policy do I have to change so this operation stops answering 'The task submitted is not authorized'?".

The name of an operation does not tell you. Some operations are secured by a domain security policy, where a security group needs Get or Put (the integration permissions, which are separate from View and Modify). Others are secured by a business process security policy, where the operation is one of the process's initiating actions, listed as "<Operation> (Web Service)". Some are listed by both, and some sit behind a policy that is not active on your tenant at all.

The script asks your own tenant, through WQL, and reports for each operation you name:

- the domains that list it, and whether each policy is active;
- the security groups that hold Put or Get on each of those domains today;
- the kinds of security group each domain accepts, which is why a group sometimes cannot be added to a policy;
- whether a domain takes its permissions from a parent, in which case the parent is the policy to change;
- the business processes that list the operation as a web service initiating action.

It is for anyone who builds or supports an integration on the Workday SOAP API, and for the security administrator they have to ask.

It only reads. It changes nothing on the tenant.

## What's inside

- `ws_security_finder.py` is the script. Standard library only, Python 3.10 or later.
- `sample-output.md` is a real report for twelve operations, produced by the script as it is here.
- `operations.example.txt` shows the optional file that lists the operations to look up, one on each line.

## How to use it

Set three environment variables. Never write a token into a file in this folder.

```
WORKDAY_API_HOST   the host your tenant's REST API answers on, as shown on your API client
WORKDAY_TENANT     the tenant name
WORKDAY_TOKEN      a bearer access token
```

Look up a few operations, named as the WSDL writes them:

```
python ws_security_finder.py Get_Workers Put_Time_Clock_Events Hire_Employee
```

Look up every operation your integration calls and write the report to a file:

```
python ws_security_finder.py --from-file operations.example.txt --out report.md
```

The first run reads two WQL data sources, `allDomains` and `allBusinessProcessTypes`, and keeps the answers in `~/.ws-security-finder` (change it with `--cache`). Later runs use the kept answers and finish at once. After a security change, read the tenant again:

```
python ws_security_finder.py --refresh Change_Job
```

How to read the report:

- **Domains that list it** means a security group needs Get (for a `Get_` operation) or Put (for anything else) on one of those domain security policies.
- **policy not active** means the domain security policy is not enabled on the tenant. No grant on it can work until it is enabled.
- **It takes its permissions from its parent** means the policy shown is inherited. The groups listed are the parent's, and the parent is the policy to edit.
- **Kinds of group this domain accepts** is Workday's own list for that domain. If your group's kind is not in it, Workday will not let the group onto the policy.
- **Business processes that list it as an initiating action** means the security group needs that action on the business process security policy instead of, or as well as, a domain.
- **Groups that initiate this process today** is across all of the process's initiating actions together, not the web service action alone. Open the business process security policy to see the web service action by itself.
- After any change, run the task Activate Pending Security Policy Changes. Until then the change is saved and has no effect.

## Before you deploy

- **Environment variables**: the host, tenant and token come from the three variables above. Nothing about a tenant is written in the script.
- **Who the token belongs to**: its user must be allowed to query the WQL data sources `allDomains` and `allBusinessProcessTypes`. A 403 from the script means it is not.
- **Operation names**: write them as the WSDL does, with underscores, such as `Request_One-Time_Payment`. The script compares words, so the hyphen and the capitals do not matter, but a misspelt name is reported as not found.
- **Time**: the first run is slow and the time varies. For the author it took 12 minutes 36 seconds against a development tenant (4,168 domains, 824 business process types), most of it waiting for `allDomains`; on another day `allBusinessProcessTypes` was the slow one and timed out until it was read 200 rows at a time, which is why the script pages it. Each request waits up to 10 minutes and is tried four times. Later runs use the kept answers and finish at once.
- **What it cannot tell you**: whether a particular user's request will be allowed. That depends on which groups the user is in and, for constrained groups, on the target of the request. The script reports the policy, not the outcome.
- **Tested how**: run end to end against a Workday development tenant on 21 December 2026, with `--refresh --from-file operations.example.txt --out`, using a bearer token for a user allowed to query both data sources. `sample-output.md` is that run's report. The kept-answers path (no `--refresh`) and a misspelt operation name were run against the same kept answers. It has not been run against a production tenant, and nothing in it writes to Workday.
