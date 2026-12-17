# Deployment comparison: local vs two clouds

Prices checked on 17 December 2026, in USD per month, before tax, within the included data transfer.
Cloud prices change often; check the sources below before deciding.

| | **Local (our current setup)** | **AWS Lightsail** | **DigitalOcean App Platform** |
|---|---|---|---|
| **What runs where** | Docker Compose (API + PostgreSQL) on a team laptop, deployed by the self-hosted runner | Lightsail container service (API) + Lightsail managed PostgreSQL | App Platform container (API) + DigitalOcean managed PostgreSQL |
| **Monthly cost** | $0 extra (own laptop and electricity) | ~$22–25: container $7–10 + database $15 | ~$20: container $5 + database $15 (~$44 with autoscaling) |
| **Scaling** | None: one machine | Manual: choose the container size and number of nodes | Manual on small plans; autoscaling on dedicated plans |
| **Availability** | Only while the laptop is on and online | Managed, always on, HTTPS endpoint included | Managed, always on |
| **Backups** | Manual (`pg_dump`, see README rollback) | Automatic daily database snapshots | Free daily backups |
| **Main risks** | Laptop off = PayLink down; disk failure loses the ledger; not reachable from the internet | Cost grows with nodes; vendor lock-in; customer financial data stored outside Egypt | Same as AWS; smaller provider, fewer regions |
| **Best for** | Coursework, demos, the discussion | A first real pilot with a few hundred users | A pilot that needs autoscaling soon |

## Decision
We deploy **locally**, because the brief asks for a self-hosted runner deploying on main and it costs nothing.

For a real launch we would choose **AWS Lightsail**: a fixed monthly price, an HTTPS endpoint and
daily database backups included, and an upgrade path to larger AWS services (ECS, RDS) when traffic grows.
Before handling real money we would check Egyptian rules on where customer financial data may be stored.

## Sources
- AWS Lightsail pricing: https://aws.amazon.com/lightsail/pricing
- Lightsail container services FAQ: https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-faq-containers.html
- Lightsail billing FAQ (managed databases): https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-frequently-asked-questions-faq-billing-and-account-management.html
- DigitalOcean App Platform pricing: https://docs.digitalocean.com/products/app-platform/details/pricing/
- DigitalOcean pricing overview: https://www.digitalocean.com/pricing
