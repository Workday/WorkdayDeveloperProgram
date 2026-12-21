<!-- Produced by ws_security_finder.py as it is in this folder, run against a development tenant on 21 December 2026 with
     --from-file operations.example.txt. One change was made by hand: the name of the author's own custom security group
     is written as "My Integration Group". Every other name is Workday's. Your tenant will differ. -->

# What secures each web-service operation on this tenant

Read from 4168 domains and 824 business process types.

Operations asked about: 12. Listed by a domain: 10. A business process's web service initiating action: 6. Only behind a policy that is not active: 1. Not found: 0.

## Get_Workers

Domains that list it (a security group needs **Get** on one of them):

- **Worker Data: Public Worker Reports** (active), listed as "Get Workers (Web Service)".
  - Put held by: no group
  - Get only held by: My Integration Group, Implementers
  - Kinds of group this domain accepts: not stated
- **Workday Usage Metrics** (**policy not active**: enable the policy before any grant can work), listed as "Get Workers (Web Service)".
  - Put held by: no group
  - Get only held by: no group
  - Kinds of group this domain accepts: Segment - Integration System, Unconstrained Groups

## Get_Organizations

Domains that list it (a security group needs **Get** on one of them):

- **Manage: Organization Integration** (active), listed as "Get Organizations (Web Service)".
  - Put held by: My Integration Group, Implementers
  - Get only held by: no group
  - Kinds of group this domain accepts: not stated

## Get_Positions

Domains that list it (a security group needs **Get** on one of them):

- **Worker Data: All Positions** (active), listed as "Get Positions (Web Service)". It takes its permissions from its parent, **Worker Data: Staffing**: change that policy.
  - Put held by: no group
  - Get only held by: My Integration Group, Implementers
  - Kinds of group this domain accepts: not stated

## Get_Job_Profiles

Domains that list it (a security group needs **Get** on one of them):

- **Job Information** (active), listed as "Get Job Profiles (Web Service)".
  - Put held by: My Integration Group, Implementers
  - Get only held by: no group
  - Kinds of group this domain accepts: not stated
- **OX** (**policy not active**: enable the policy before any grant can work), listed as "Get Job Profiles (Web Service)".
  - Put held by: no group
  - Get only held by: no group
  - Kinds of group this domain accepts: Not Configurable
- **Special OX Web Services** (**policy not active**: enable the policy before any grant can work), listed as "Get Job Profiles (Web Service)".
  - Put held by: no group
  - Get only held by: no group
  - Kinds of group this domain accepts: User-Based Groups
- **iLoad Web Services** (**policy not active**: enable the policy before any grant can work), listed as "Get Job Profiles (Web Service)".
  - Put held by: no group
  - Get only held by: no group
  - Kinds of group this domain accepts: Not Configurable

## Change_Job

Domains that list it (a security group needs **Put** on one of them):

- **Special OX Web Services** (**policy not active**: enable the policy before any grant can work), listed as "Change Job (Web Service)".
  - Put held by: no group
  - Get only held by: no group
  - Kinds of group this domain accepts: User-Based Groups
- **iLoad Web Services** (**policy not active**: enable the policy before any grant can work), listed as "Change Job (Web Service)".
  - Put held by: no group
  - Get only held by: no group
  - Kinds of group this domain accepts: Not Configurable

Business processes that list it as an initiating action (a security group needs that action on the process's security policy):

- **Change Job**, initiating action "Change Job (Web Service)".
  - Kinds of group allowed to initiate: not stated
  - Groups that initiate this process today, across all of its initiating actions: HR Administrator, HR Partner, Implementers, Manager

## Hire_Employee

Business processes that list it as an initiating action (a security group needs that action on the process's security policy):

- **Hire**, initiating action "Hire Employee (Web Service)".
  - Kinds of group allowed to initiate: not stated
  - Groups that initiate this process today, across all of its initiating actions: HR Administrator, HR Partner, Implementers, Manager, Recruiter, Recruiting Administrator

## Terminate_Employee

Domains that list it (a security group needs **Put** on one of them):

- **Special OX Web Services** (**policy not active**: enable the policy before any grant can work), listed as "Terminate Employee (Web Service)".
  - Put held by: no group
  - Get only held by: no group
  - Kinds of group this domain accepts: User-Based Groups
- **iLoad Web Services** (**policy not active**: enable the policy before any grant can work), listed as "Terminate Employee (Web Service)".
  - Put held by: no group
  - Get only held by: no group
  - Kinds of group this domain accepts: Not Configurable

Business processes that list it as an initiating action (a security group needs that action on the process's security policy):

- **Termination**, initiating action "Terminate Employee (Web Service)".
  - Kinds of group allowed to initiate: not stated
  - Groups that initiate this process today, across all of its initiating actions: HR Administrator, HR Partner, Implementers, Manager, Top Level Manager's Approver

## Request_Compensation_Change

Domains that list it (a security group needs **Put** on one of them):

- **Special OX Web Services** (**policy not active**: enable the policy before any grant can work), listed as "Request Compensation Change (Web Service)".
  - Put held by: no group
  - Get only held by: no group
  - Kinds of group this domain accepts: User-Based Groups
- **iLoad Web Services** (**policy not active**: enable the policy before any grant can work), listed as "Request Compensation Change (Web Service)".
  - Put held by: no group
  - Get only held by: no group
  - Kinds of group this domain accepts: Not Configurable

Business processes that list it as an initiating action (a security group needs that action on the process's security policy):

- **Request Compensation Change**, initiating action "Request Compensation Change (Web Service)".
  - Kinds of group allowed to initiate: not stated
  - Groups that initiate this process today, across all of its initiating actions: Compensation Administrator, Compensation Partner, Global Mobility Administrator, Global Mobility Partner, HR Administrator, HR Partner, Implementers, Management Chain, Manager, Top Level Manager's Approver

## Request_One-Time_Payment

Domains that list it (a security group needs **Put** on one of them):

- **iLoad Web Services** (**policy not active**: enable the policy before any grant can work), listed as "Request One-Time Payment (Web Service)".
  - Put held by: no group
  - Get only held by: no group
  - Kinds of group this domain accepts: Not Configurable

Business processes that list it as an initiating action (a security group needs that action on the process's security policy):

- **Request One-Time Payment**, initiating action "Request One-Time Payment (Web Service)".
  - Kinds of group allowed to initiate: not stated
  - Groups that initiate this process today, across all of its initiating actions: Compensation Administrator, Compensation Partner, HR Administrator, HR Partner, Implementers, Management Chain, Manager, Top Level Manager's Approver

## Put_Time_Clock_Events

Domains that list it (a security group needs **Put** on one of them):

- **Process: Time Clock Integration** (active), listed as "Put Time Clock Events (Web Service)".
  - Put held by: My Integration Group, Implementers, Time Tracking Administrator
  - Get only held by: no group
  - Kinds of group this domain accepts: Unconstrained Groups

## Put_Reported_Time_Blocks_for_Worker

Domains that list it (a security group needs **Put** on one of them):

- **Process: Put Reported Time Blocks for Worker** (**policy not active**: enable the policy before any grant can work), listed as "Put Reported Time Blocks for Worker (Web Service)".
  - Put held by: no group
  - Get only held by: no group
  - Kinds of group this domain accepts: Roles - Academic Unit, Roles - Academic Unit Hierarchy, Roles - Application Pool, Roles - Business Unit, Roles - Business Unit Hierarchy, Roles - Committee, Roles - Company, Roles - Company Hierarchy, Roles - Cost Center, Roles - Cost Center Hierarchy, Roles - Custom, Roles - Custom/Financial, Roles - Custom/Staffing, Roles - Customer, Roles - Fund, Roles - Fund Hierarchy, Roles - Gift, Roles - Gift Hierarchy, Roles - Grant, Roles - Grant Hierarchy, Roles - Job Requisition, Roles - Location Hierarchy, Roles - Matrix, Roles - Pay Group, Roles - Program, Roles - Program Hierarchy, Roles - Project, Roles - Project Hierarchy, Roles - Prospect, Roles - Purchase Order, Roles - Recruiting Self-Schedule, Roles - Region, Roles - Region Hierarchy, Roles - Requisition, Roles - Service Center, Roles - Spend Category, Roles - Spend Category Hierarchy, Roles - Supervisory, Roles - Supplier, Roles - Supplier Contract, Roles - Talent Pool, Roles - Team, User-Based Groups

## Assign_Roles

Business processes that list it as an initiating action (a security group needs that action on the process's security policy):

- **Assign Roles**, initiating action "Assign Roles (Web Service)".
  - Kinds of group allowed to initiate: not stated
  - Groups that initiate this process today, across all of its initiating actions: Finance Organization Administrator, HR Administrator, HR Organization Administrator, HR Partner, Implementers, Initiator, Recruiting Administrator, Security Administrator, Service Center Administrator

