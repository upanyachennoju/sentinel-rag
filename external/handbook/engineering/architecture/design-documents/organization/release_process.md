---
title: "Organizations Release Process"
description: "Release process for Organization features and stages."
owning-stage: "~devops::tenant scale"
group: Organizations
toc_hide: true
---

This document outlines the steps needed to release Organization features, such as which feature flags to enable and how to enable them. For what each [release stage](../../../infrastructure-platforms/tenant-scale/organizations/release-stages.md) means, who it includes, and how features [move through the stages](../../../infrastructure-platforms/tenant-scale/organizations/release-stages.md#moving-through-the-stages), see the release stages page.

## Beta

### Artifact Registry (Central) release process

#### Prerequisites - Enable feature flags

**Owned by:** ~group::organizations

The [Organization flags](https://docs.gitlab.com/development/organizations/release_status/) need to be moved into this state.
This state is only specific to the Artifact Registry Beta. After this, these flags can move through other stages.

| Flag                              | Stage        | Description                                                            |
| --------------------------------- | ------------ | ---------------------------------------------------------------------- |
| `org_creation`                    | Experimental | Create an organization from global pages or public APIs.               |
| `org_switcher`                    | Experimental | The organization switcher dropdown component.                          |
| `create_org_from_group_settings`  | Experimental | Create an organization for a top-level group from the group settings.  |
| `org_admin_area`                  | Experimental | Organization admin area for organization owners.                       |
| `org_pages`                       | LA (100%)    | Organization pages that extend `Organizations::ApplicationController`. |
| `your_work_sidebar_org_menu_item` | LA (100%)    | Shows `Organizations` menu item in the `Your work` sidebar.            |

`org_pages` and `your_work_sidebar_org_menu_item` need to move into LA (100%) because they gate pages outside of the organization context and will not work with the `organization` actor, they instead use the `user` actor.

`org_pages` gates the organization pages which are not visible until a user has an active organization. This means that users will not see any changes in the UI until after steps 3 and 4.

`your_work_sidebar_org_menu_item` is also gated by a check that only shows the `Organizations` menu item in the `Your work` sidebar for users that have an Organization with the a [state of `active`](lifecycle.md#states). This means that users will not see any changes in the UI until after steps 3 and 4.

`ui_for_organizations` feature flag - We still have a few instances left behind this flag. Most notably the logic around if a sole owner of an Organization can be deleted. We will need to enable this feature flag globally for all users since it gates pages outside of the organization context and will not work with the `organization` actor.

```shell
/chatops gitlab run feature set ui_for_organizations true
```

#### Artifact Registry (design partners)

We will manually onboard a small number of design partners onto Organizations so that they can start using Artifact Registry. This is an interim release process until [Standalone Organizations Beta](#standalone-organizations-with-self-serve-onboarding) is available.

#### Step 1 - Identify design partner's top-level groups (TLGs)

**Owned by:** ~devops::package

Identify design partners to be onboarded to Organizations and provide a list of TLG full paths.

#### Step 2 - Backfill TLGs with new Organization

**Owned by:** ~group::organizations

Enable the `root_group_organization_backfill` feature flag for the TLGs using the `group` actor.

```shell
/chatops gitlab run feature set --group=a-customer-group root_group_organization_backfill true
```

This will do the following:

1. Create an Organization with the same name and path as the TLG
1. Transfer TLG into this Organization

#### Step 3 - Confirm Organization and sync TLG members

**Owned by:** ~group::organizations

Enable the `root_group_organization_confirm` feature flag for the TLGs using the `group` actor.

```shell
/chatops gitlab run feature set --organization=a-customer-group root_group_organization_confirm true
```

This will do the following:

1. Confirm the Organization
1. Add TLG members to the Organization. Owners become Organization Administrators and all other Members become Organization Regular Users.

#### Step 4 - Enable Artifact Registry UI feature flag

**Owned by:** ~group::organizations

Enable the `artifact_registry_ui` feature flag for the organization that was just created and confirmed.

```shell
/chatops gitlab run feature set --organization=a-customer-group artifact_registry_ui true
```

This will show the Artifact Registry UI in the Organization.

#### Step 5 - Notify design partners

**Owned by:** ~devops::package

Notify design partners with a link to documentation that explains how to enable and start using Artifact Registry.

#### Step 6 - Enable Artifact Registry

**Owned by:** ~devops::package

The customer will now see an `Organizations` menu item in the `Your work` sidebar. They can enable under the `Artifacts` menu item in their Organization. Once enabled they can start using Artifact Registry.

#### Rollback

```shell
/chatops gitlab run feature set ui_for_organizations false
/chatops gitlab run feature set --group=a-customer-group root_group_organization_backfill false
/chatops gitlab run feature set --organization=a-customer-group root_group_organization_confirm false
/chatops gitlab run feature set --organization=a-customer-group artifact_registry_ui false
```

### Standalone organizations with self-serve onboarding

#### Step 1 - Enable feature flags

**Owned by:** ~group::organizations

The [Organization flags](https://docs.gitlab.com/development/organizations/release_status/) need to be moved into this state, in addition to the [prerequisite flags](#prerequisites---enable-feature-flags).

| Flag                             | Stage     | Description                                                           |
| -------------------------------- | --------- | --------------------------------------------------------------------- |
| `create_org_from_group_settings` | Beta      | Create an organization for a top-level group from the group settings. |
| `org_admin_area`                 | LA (100%) | Organization admin area for organization owners.                      |

`create_org_from_group_settings` stays in Beta because it can be used with the `--group` actor. `org_admin_area` needs to move into LA (100%) because there is no available actor to use on it that will make it available after a customer creates an Organization. These flags gate features that are only available to users that have an Organization so they can safely be in LA (100%) since Organization creation is still gated by the group actor.

#### Step 2 - Identify Beta customers' top-level groups (TLGs)

**Owned by:** ~group::organizations

Identify Beta customers to be onboarded to Organizations and provide a list of TLG full paths.

#### Step 3 - Enable the ability to create an Organization from your TLG

**Owned by:** ~group::organizations

Enable the `org_stage_beta` feature flag for design partner's TLGs

```shell
/chatops gitlab run feature set --group=a-customer-group org_stage_beta true
```

#### Step 4 - The customer creates an Organization from their TLG

**Owned by:** ~group::organizations

The customer goes to their TLG -> then selects **Settings > General > Advanced** and uses the `Create an Organization`
UI. This creates an Organization, moves their TLG (and any other owned TLGs they select) into the Organization, and sets the Organization state to `active`.

They then see the `Organizations` menu item in the `Your work` sidebar and can use Organizations.

#### Rollback

Depending on the severity of the issue the following options can be used:

##### Option 1 - bug fix

If it is a low severity issue that can be quickly fixed we should push a fix.

##### Option 2 - disable feature flags

If it is a higher severity issue that is impacting all customers and will take some time to fix we can disable the `org_stage_la_100` feature flag. It is important to note that this will disable Organizations for all customers.

```shell
/chatops gitlab run feature set org_stage_la_100 false
```

##### Option 3 - move TLG(s) back to the Default Organization

If it is a higher severity issue that can not be solved by the above options the TLG(s) should be moved back to the Default Organization. Open a [production change request](/handbook/engineering/infrastructure-platforms/change-management/) and work with an SRE.

The transfer does not run in a database transaction. If it fails partway through, the rows it already moved stay in the Default Organization and the rest stay in the source Organization. Running the transfer again for the same TLG continues from where it stopped.

###### Before you start

Record the IDs and full paths of the Organization's TLGs in the change request. Run this in the Rails console:

```rb
organization = Organizations::Organization.find_by_path("<organization-path>")
organization.groups.top_level.pluck(:id, :full_path)
```

Keep this list. A TLG that is partway through a transfer is no longer returned by `organization.groups`, so you cannot rebuild the list later.

###### Transfer each TLG

For each TLG in your list, send a transfer request. `organization_id=1` is not a placeholder: `1` is always the ID of the Default Organization.

```shell
curl --request POST \
  --header "PRIVATE-TOKEN: $GITLAB_TOKEN" \
  --data "organization_id=1" \
  "https://gitlab.com/api/v4/groups/<group-path>/transfer_to_organization"
```

A `202` response means the transfer was queued in `Organizations::Groups::TransferWorker`. It does not mean the transfer succeeded. [Monitor the job](#monitor-the-transfer-in-kibana) to confirm the result.

A `4xx` response means the transfer was rejected before it was queued. The response body says why. For example, `Group organization transfer failed: Group is already in the target organization.` means the TLG was already transferred.

Only one transfer runs for a TLG at a time. If you send the request again while a transfer is running, the new job is skipped and logs `Organizations::Groups::TransferWorker skipped: a transfer for this group is already running`.

###### Monitor the transfer in Kibana

Use [Kibana](https://log.gprd.gitlab.net/app/discover).

1. Find the API request. In the Rails index (`pubsub-rails-inf-gprd-*`), filter on:

   ```plaintext
   json.path : "/api/v4/groups/<group-id>/transfer_to_organization"
   ```

   Check that `json.status` is `202`, and copy the `json.correlation_id`. If you used the group's full path in the request, use the full path in the filter.

1. Find the Sidekiq job. In the Sidekiq index (`pubsub-sidekiq-inf-gprd-*`), filter on:

   ```plaintext
   json.class : "Organizations::Groups::TransferWorker" and json.correlation_id : "<correlation-id>"
   ```

   The job logs `json.job_status : "start"` when it begins and `"done"` when it finishes. Copy the `json.jid`.

   A `done` status does not mean the transfer succeeded. The transfer service catches errors and returns them instead of raising, so a failed transfer still finishes with `done`.

1. Check the result. Search for the transfer service's log message with the same correlation ID:

   ```plaintext
   json.correlation_id : "<correlation-id>" and json.message : ("Group was transferred to a new organization" or "Group was not transferred to a new organization")
   ```

   - `Group was transferred to a new organization`: the transfer succeeded.
   - `Group was not transferred to a new organization`: the transfer failed. `json.error_message` has the reason.

   Both messages include `json.group_id`, `json.group_path`, and `json.new_organization_id`.

1. If the transfer failed, look for the exception. Search for `json.correlation_id : "<correlation-id>"` and `json.exception.class : *`, or look up the exception in [Sentry](https://new-sentry.gitlab.net/organizations/gitlab/issues/) by `group_path`.
