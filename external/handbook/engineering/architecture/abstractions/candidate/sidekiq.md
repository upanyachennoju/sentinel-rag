---
title: "Sidekiq - Background Processing"
---

## Status

**Candidate** - Under consideration for approval

## Owner

Sandeep Gonugunta

## Description

Sidekiq is a background job processing framework for Ruby applications that uses Redis for job storage and queuing.

## Why This Should Be a Key Abstraction

Sidekiq is being considered as the standard background processing system for the GitLab Rails monolith because:

1. **Proven at Scale**: Successfully handles millions of jobs across GitLab.com
2. **Ruby Native**: Seamlessly integrates with GitLab's Rails application
3. **Self-Managed Compatible**: Works reliably in all GitLab deployment environments

## Use Cases

Use Sidekiq for background processing in the GitLab Rails monolith. All new features are built as modular services, so monolith work is limited to bug fixes, enhancements to existing features, reliability, scalability, cost optimization, modernization and customer-critical work. Within that scope, use Sidekiq for:

- Standard background job processing
- Asynchronous task execution
- Scheduled jobs and cron-like tasks
- Existing monolith features that need to work in self-managed instances (SMF/SMA)
- Core GitLab functionality in the monolith requiring background processing

## Do Not Use For

Consider alternatives for:

- **New features**: New features are built as modular services, not in the Rails monolith. See [For New Features](#for-new-features)
- **Very high throughput scenarios**: Use NATS (candidate key abstraction) for extreme throughput requirements
- **Real-time event streaming**: NATS may be more appropriate for under 1ms latency requirements

## Integration Guidance

### For New Features

New features are built as modular services, so do not default to Sidekiq, which runs inside the Rails monolith. Ask first whether the work can be done through your service's own API:

- **Work Your Service's API Can Do**: Write it as an [AutoFlow](/handbook/engineering/architecture/design-documents/autoflow/) workflow that calls that API. The steps, retries and waiting then live in the workflow instead of your service, and once AutoFlow is open to customers, they can copy the workflow and change it.
- **Work the API Does Not Expose**: Keep a job inside your service only when it has to touch something the API doesn't expose, such as deleting rows from your database. Run it in memory if it can be lost on a restart, or on a job queue library in your service's own database if it can't.
- **Work That Starts on an Event or a Schedule**: Scheduling follows the same test. Use Trigger to start a workflow. If the job stays inside your service, schedule it from your service.
- **Events Other Services Need**: Publish them through [Eventing](/handbook/engineering/architecture/design-documents/gitlab_events_platform/).

AutoFlow, Trigger and Eventing are GitLab Platform primitives. They are newer than Sidekiq and are being rolled out in stages. Before you depend on one:

1. **Check Deployment Availability**: Confirm the primitive is available in every environment your feature must support (GitLab.com, Dedicated and self-managed). If it is not yet available where you need it, raise this with the primitive's owning team before you commit to a design.
2. **Talk to the Owning Team Early**: The primitive teams can confirm fit before you build on one.

### For Monolith Work

When implementing background processing for bug fixes, enhancements to existing features, reliability, scalability, cost optimization, modernization or customer-critical work in the Rails monolith:

1. **Default to Sidekiq**: Unless you have specific performance requirements, use Sidekiq
2. **Measure First**: If you think you need NATS, gather performance data first
3. **Consider Self-Managed**: If the feature must work for self-managed customers, use Sidekiq
4. **Follow Patterns**: Use established Sidekiq patterns and worker conventions in the GitLab codebase

## Related Key Abstractions

- [**NATS**](nats/) - Alternative for very high throughput scenarios
- **Redis** - Required dependency for Sidekiq
- **PostgreSQL** - Often used alongside Sidekiq for persistent data storage

## Support and Resources

- GitLab [Sidekiq development documentation](https://docs.gitlab.com/development/sidekiq/)
- Sidekiq [development configuration](https://docs.gitlab.com/development/sidekiq/worker_attributes/) and [operator configuration](https://docs.gitlab.com/administration/sidekiq/)
- Internal [monitoring dashboards](https://dashboards.gitlab.net/dashboards/f/sidekiq/sidekiq-service) and [runbooks](https://gitlab.com/gitlab-com/runbooks/-/tree/master/docs/sidekiq)
- Infrastructure team office hours and Slack channels
