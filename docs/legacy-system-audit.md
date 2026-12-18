# Legacy application dependency and retirement audit

## 1. Purpose and boundary

The original Nuwa corporate site is a Django CMS application. Django is a Python web framework; Django CMS manages editable pages and plugins. The static replacement serves the public company pages and Blog. The old application also owns transactional and operational data that must be preserved independently of the public website.

```mermaid
flowchart LR
    A["Current original web hostname"] --> B["Django CMS + Blog"]
    A --> C["Member / shop / payments"]
    A --> D["Landing email / comments / counters"]
    B --> E["Static corporate site"]
    C --> F["Independent shop and historical records"]
    D --> G["Approved replacements or retained private records"]
    H["Original server / DNS"] --> I["Other company services"]
    H --> J["Separate retirement assessment"]
```

The [migration coverage audit](content-audit.md) owns page and publishing status. This guide owns the original application inventory and the conditions for shutting down its old origin.

## 2. Original implementation

The supplied private `Nuwa.zip` contains the project-level source, templates, assets, a database snapshot, and article/media export archives. Its `WebsiteProject/urls.py` mounts Django admin/CMS, media, sitemap, forms, account routes, CAPTCHA and comment submission. It also invokes `Iuno.attachURLs` and `Zephyrus.attachURLs`. Iuno is Nuwa's shared member/shop/deployment library; Zephyrus provides Blog extensions and other CMS features; Iuppiter supplies additional shared utilities. These installed dependency implementations are outside the supplied project archive.

| Function | Source evidence and treatment |
| --- | --- |
| CMS pages, Blog and admin | `WebsiteProject/settings.py`, URL configuration, templates, aldryn_newsblog and CMS tables. Public content migrates; editing and publishing use the Git/Markdown workflow. |
| Accounts and social login | Iuno member, Facebook/Google OAuth, Django authentication. Retire public account UI with the old shop; preserve account records and review external OAuth registrations. |
| Store, checkout and orders | Iuno shop, Django Oscar commerce framework, project checkout views. The site includes ECPay (Taiwan payment provider) and shipping. Retain order/payment records and confirm any outstanding refunds, payment callbacks, fulfillment and customer obligations before retiring these endpoints. The replacement store is independent. |
| Contact/landing email and newsletter | Zephyrus landing email form and thank-you destination; djangocms_forms also installed. Preserve submitted email data; decide whether RSS is sufficient or retain a separately managed subscription service. |
| Comments, CAPTCHA and counters | Zephyrus comments/stats and project Turnstile verification. Retire public engagement; retain historical records privately. |
| Social / LINE | Facebook share/like and LINE friend plugin records. Audit external follow links and retained sharing controls. |
| Email / campaign infrastructure | Dynamic email configuration, Django Drip installed. No drip records in the supplied snapshot; verify current scheduled jobs, email delivery and any separate newsletter service. |
| Cloud logging and maintenance | Iuno Cloud enabled for logging, maintenance plugin records; project deploy command delegates to Iuno. Verify actual server/collector usage and deployment/job dependencies separately. |
| Additional services | No separate FFL, MailTrigger, ERP or other application implementation was identified in this archive. External libraries, web server virtual-host configuration, scheduled tasks and live access logs were not supplied; their absence from this archive does not establish absence in production. |

## 3. Historical data to preserve

The supplied `homepage.db` is an SQLite snapshot, opened read-only. Counts are evidence of prior use, not current production totals or current customer activity. Personal data, passwords, keys and actual payment identifiers are excluded from this document.

| Data | Records |
| --- | ---: |
| Published articles | 99 |
| Django users | 14 |
| Member account records | 3 |
| Orders | 4 |
| ECPay trade records | 3 |
| Landing email submissions | 34 |
| Comments | 11 |
| URL statistics | 238 |
| LINE friend plugin records | 4 |
| CMS forms / submitted forms | 6 / 0 |
| Drip campaigns / sent drips | 0 / 0 |

The recorded orders date from 2020–2022; four have the status "等待處理中" in this historical database. The recorded landing emails date from 2020. The current production database, transaction/payment-provider state and callbacks are the authoritative operational evidence for retirement.

Keep a current encrypted backup of the database, media, deployment config and required application packages; verify restoration before changing routing. The source archive contains credentials and personal data. Keep it in restricted storage, never commit or publish it, and rotate any still-active exposed credentials through the responsible administrator.

## 4. DNS and old-origin separation

Read-only Cloudflare inspection on 2026-12-17 found the apex `nuwainfo.com` and `www.nuwainfo.com` share the same current A-record target. Five other DNS hostnames also share that target. The apex MX record points to a separate mail hostname. The DNS zone contains independent mail, infrastructure and application records. No CNAME records directly targeting the two public web hostnames or zone Worker routes were observed in the returned inventory.

DNS target equality is not evidence that applications share a process or physical machine; it does establish that shutting down the target without host/service inventory is unsafe. Keep all non-web records, MX, SPF/DKIM/DMARC and other verification records unchanged. The [cutover procedure](cutover-checklist.md) governs the public site switch.

## 5. Retirement procedure

1. Identify the current production Django deployment, its complete URL resolver output (including Iuno/Zephyrus), web-server virtual hosts, reverse-proxy rules, service/process list, scheduled jobs and live access/error logs. Confirm all callers of the web hostnames and the five other DNS hostnames sharing the target.
2. Reconcile active shop/payment/shipping callbacks and orders with the commerce owner. Back up the live database/media and document retained data access. Confirm newsletter, OAuth, maintenance and logging disposition.
3. Complete public site acceptance in the [coverage audit](content-audit.md); prepare separate apex/www route configuration and tested rollback. Switch only the two approved website hostnames after owner approval.
4. Verify the live website and independent services, including email and any retained backend callbacks. Keep the old application available via an approved restricted origin during the observation/rollback period.
5. Retire only the verified old website application after the owner confirms there are no remaining required callers and the recovery plan is accepted. Server shutdown requires a separate inventory and authorization.
