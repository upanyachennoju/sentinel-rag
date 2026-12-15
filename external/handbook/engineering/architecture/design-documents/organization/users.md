---
title: "Organization Users"
owning-stage: "~devops::tenant scale"
group: Organizations
toc_hide: true
---

Since its inception, GitLab has followed a single-server, global-user architecture. With GitLab.com scaling concerns and diverging product feature sets between platforms, this model is no longer sufficient. These limitations have prompted an evolution to a new era of multi-cell, multi-tenant architecture. We are now faced with bridging the gap between our current and intended architecture while maintaining a predictable customer experience.

Previously the architecture assumed a single GitLab instance, with a single Users table in a single database and all traffic was routed to this one instance. While Users could be segmented through private groups and projects, Users were always considered part of a global User pool.

Our destination will have multiple GitLab instances, each with a User table, having traffic routed between them as needed. A User could be managed entirely by an Organization with the ability to prevent the User from accessing other Organizations or even deleting the User account completely. Legacy Users will remain undisturbed and will have the option of moving to the new architecture.

## The User's Home Organization

A User's Home Organization is the Organization recorded on `User.organization_id`. The field is required, and also shards the `users` table for Cells: every User's identity is always associated with one Organization — ownership is always exclusive. Whether membership is exclusive to that Organization too depends on whether it is isolated. A non-isolated Organization does not make membership exclusive: the User can be a member of any number of other non-isolated Organizations too, with the same account, and User context aggregates across all of them. An isolated Organization does make membership exclusive: `organization_id` is reassigned to it, and the User's identity does not exist outside it. See [Request Context](contexts.md) for the full model, and [ADR 016](decisions/016_user_context.md) for how this field is encoded, including what it means for .com specifically.

Existing users will belong to the Default Organization which is administered by GitLab. We are working on a migration path to allow Users to move out of the Default Organization and into their own Organizations.

Because `organization_id` is required and never null, it always shards the `users` table to one Organization. That Organization does not act as an exclusive boundary until it isolates — at which point the User and their associated data, such as `user_statistics`, are confined to it for real.

## Usernames

The end goal is Organization-scoped user records, where usernames only need to be unique within an Organization rather than globally. This will enable Organizations to have full control over their user namespace, allowing username reuse across different Organizations. Achieving this state will happen in iterations over time.

## Personal Namespaces

Users will have a single personal namespace within their Home Organization. Personal namespaces are not accessible outside of their associated Home Organization, even by the User that owns them.

## Global Bot Users

Now that Users belong to an Organization, Global Bot Users such as `@support-bot` and `@GitLabDuo` will be created per Organization. Duplicating bots across Organizations will create an issue with conflicting usernames.

To solve this problem we will introduce the concept of a per organization Bot identity and add an `organization_user_details` table. Specifically we will add a `username` column which will be unique per Organization. This `organization_user_details.username` will effectively become a kind of username alias to `users.username`.

## Organization Membership

Organization Owners control:

- Which Users are added as a member to the Organization.
  In non-isolated Organizations this is delegated to Group and Project Owners by default.
  Organization Owners can remove this delegation.
- Whether an added User consumes a seat.
- Removal of a User from the Organization, which is a single action.

`organization_users` is the complete list of Users in the Organization and the
single source of truth for Organization membership.
Group and Project `members` are a separate list.
`organization_users` is an additional access check: a User with a Group or
Project membership but no `organization_users` row gets no access from that
membership, as a blocked User is today. They fall back to the access of a User
who is [not a member](#organization-non-users), such as public Groups and Projects.

Seat Management is a new feature, separate from Billable Members. It should
build on `organization_users`, as a column or a table referencing it.

Users are visible across all Organizations. This allows Users to move between
Organizations. Users can join an Organization by:

1. Organization Owners creating an account on behalf of a User, and then sharing
   it with the User.

1. Organization Owners adding an existing User to the Organization.

1. Becoming a Member of a Namespace (Group, Subgroup, or Project) contained
   within an Organization, unless the Organization Owner has removed this
   delegation or the Organization is isolated. A User can become a Member of a
   Namespace by:

   - Being invited by username
   - Being invited by email address
   - Requesting access. This requires visibility of the Organization and
     Namespace and must be accepted by the owner of the Namespace. Access cannot
     be requested to private Groups or Projects.

1. Becoming an Enterprise User of an Organization. Bringing Enterprise Users to
   the Organization level is planned post MVC. For the Organization MVC
   Enterprise Users will remain at the top-level Group.

In non-isolated Organizations, by default, becoming a Member of a Namespace also
adds the User to the Organization. Group and Project Owners therefore decide who
is added by inviting them. If the Organization Owner removes this delegation,
becoming a Member of a Namespace does not add the User to the Organization.
Isolated Organizations are expected to have stricter controls, with no automatic
addition.

The creator of an Organization automatically becomes the Organization Owner. It
is not necessary to become a User of a specific Organization to comment on or
create public issues, for example. All existing Users can create and comment on
all public issues.

Organization members can get access to Groups and Projects in an Organization
as follows. Group and Project Member access applies only to Users who are also
in `organization_users`:

- A Group Member: this grants access to the Group and all its Projects,
  regardless of their visibility.
- A Project Member: this grants access to the Project, and limited access to
  parent Groups, regardless of their visibility.
- An Organization Member without Group/Project membership: this grants access to
  public and internal Groups and Projects of that Organization.
  To access a private Group or Project in an Organization, a
  user must become a member. Internal visibility will not be available for
  Organization initially.

## How do Users sign in to an Organization?

TBD

## When can Users see an Organization?

For details on Organization visibility, see [Visibility](_index.md#visibility).

## What can Users see in an Organization?

Users can see the things that they have access to in an Organization. For
instance, an Organization member would be able to access only the private Groups
and Projects that they are a member of, but could see all public Groups and
Projects. Actionable items such as issues, merge requests and the to-do list are
seen in the context of the Organization. This means that a User might see
10 merge requests they created in `Organization A`, and 7 in `Organization B`, when
in total they have created 17 merge requests across both Organizations.

## What is a Billable Member?

{{% alert title="Note" color="info" %}}
This section, and the [SaaS](#saas-billable-members-chart) and [SM](#sm-billable-members-chart)
Billable Members charts, are provided for reference only. They are based on
information from 2023 (see <https://gitlab.com/gitlab-org/gitlab/-/merge_requests/124344>)
and may be out of date.
{{% /alert %}}

How Billable Members are defined differs between GitLabs two main offerings:

- Self-managed (SM): [Billable Members are Users who consume seats against the SM License](https://docs.gitlab.com/ee/subscriptions/self_managed/index.html#subscription-seats).
  Custom roles elevated above the Guest role are consuming seats.
- GitLab.com (SaaS): [Billable Members are Users who are Members of a Namespace (Group or Project) that consume a seat against the SaaS subscription for the top-level Group](https://docs.gitlab.com/ee/subscriptions/gitlab_com/index.html#how-seat-usage-is-determined).
  Currently, [Users with Minimal Access](https://docs.gitlab.com/ee/user/permissions.html#users-with-minimal-access)
  and Users without a Group count towards a licensed seat, but [that's changing](https://gitlab.com/gitlab-org/gitlab/-/issues/330663#note_1133361094).

The two calculations differ because each is anchored on a different model: the
SM License counts Users of the instance, while the SaaS subscription counts
Members of a top-level Group hierarchy. The direction is to unify both
offerings around the Organization:

- SM: Instance users become Organization users.
- SaaS: Top-level Group holding the subscription becomes an Organization,
  and Billable Members derive from Organization users.

With [`organization_users`](#organization-membership) as the single source of
truth for Organization membership, both offerings can then evaluate seat
consumption against the same population: the Users of the Organization that
holds the subscription or license.

These differences and how they are calculated and displayed often cause
confusion. For both SM and SaaS, we evaluate whether a User consumes a seat
against the same core rule set:

1. They are active users
1. They are not bot users
1. For the Ultimate tier, they are not a Guest

For (1) this is determined differently per offering, in terms of both what
classifies as active and also due to the underlying model that we refer to
(User vs Member). To help demonstrate the various associations used in GitLab relating
to Billable Members, here is a relationship diagram:

```mermaid
graph TD
    User
    GroupMember
    ProjectMember
    Member
    Group
    Project
    ProjectGroupLink
    GroupGroupLink
    Namespace

    User -.->|has many| GroupMember
    User -.->|has many| ProjectMember

    GroupMember ---|type of| Member
    GroupMember -.->|belongs to| Group

    ProjectMember ---|type of| Member
    ProjectMember -.->|belongs to| Project

    ProjectGroupLink -.->|belongs to| Project
    ProjectGroupLink -.->|belongs to| Group

    GroupGroupLink -.->|belongs to| Group

    Project -.->|belongs to| Group

    Group ---|type of| Namespace
```

GroupGroupLink is the join table between two Group records, indicating that one
Group has invited the other. ProjectGroupLink is the join table between a Group
and a Project, indicating the Group has been invited to the Project.

SaaS has some additional complexity when it comes to the relationships that
determine whether or not a User is considered a Billable Member, particularly
relating to Group/Project membership that can often lead to confusion. An
example of that are Members of a Group that have been invited into another Group
or Project and therewith become billable.

There are two charts as the flow is different for each:

- [SaaS Billable Members chart](#saas-billable-members-chart)
- [SM Billable Members chart](#sm-billable-members-chart)

(These charts are placed at the bottom of the page, due to length.)

## How can Users switch between different Organizations?

Users can already be part of multiple non-isolated Organizations with the same account — see [The User's Home Organization](#the-users-home-organization). Once a User's Home Organization isolates, that Organization owns their identity, and switching away from it depends on future isolated-Organization switching UX rather than anything decided here.

Later, in the context of Cells 1.5, Users can utilize a
[context switcher](https://gitlab.com/gitlab-org/gitlab/-/issues/411637). This feature
allows easy navigation and access to different Organizations' content and
settings. By clicking on the context switcher and selecting a specific
Organization from the provided list, Users can seamlessly transition their view
and permissions, enabling them to interact with the resources and
functionalities of the chosen Organization.

## What happens when a User is deleted?

We've identified three different scenarios where a User can be removed from an Organization:

1. Removal: The User is removed from the organization_users table. This is
   similar to the User leaving a company, but the User can join the Organization
   again after access approval.
1. Banning: The User is banned. This can happen in case of misconduct but the
   User cannot be added again to the Organization until they are unbanned. In
   this case, we keep the organization_users entry and change the permission to
   none.
1. Deleting: The User is deleted. We assign everything the User has authored to
   the Ghost User and delete the entry from the organization_users table.

As part of the Organization MVC, Organization Owners can remove Organization
members. The User's `organization_users` entry is first marked as removed, and
access is revoked immediately. The User's membership entries are then deleted
from all Groups and Projects in the Organization, synchronously or
asynchronously. Access does not depend on this cleanup. Once cleanup is done,
the `organization_users` entry is removed.

Actions such as banning and deleting a User will be added to the Organization at a later point.

## Organization Non-Users

Non-Users are external to the Organization and can only access the public
resources of an Organization, such as public Projects.

## SaaS Billable Members chart

This chart is for reference only and is based on information from 2023. See
[What is a Billable Member?](#what-is-a-billable-member).

In this chart, "Member" refers to a Group or Project `Member` as used to determine
Billable Members. It is unrelated to [Organization Membership](#organization-membership),
and does not indicate whether a User is a member of an Organization.

```mermaid
flowchart TD
        root[SaaS User Billable Flow]-->UserActive{`User.state` is active?}
        UserActive -.Yes.-> IsMember[Check if User is a Member <br/>of the Root Group hierarchy]
        UserActive -.No.-> NotBillable[Not Billable]

        IsMember --> DM
        Member -.Yes.->IsBot{Is User a Bot? <br/>See note 2}
        NotMember -.No.->NotBillable

        IsBot -.Yes.->NotBillable
        IsBot -.No.->Active[Active `Member` state?]

        Active --> MemberStateIsActive
        ActiveMember-.Yes.-> MinAccess{Member has <br/>Minimal Access level?}
        NotActive-.No.-> NotBillable

        MinAccess -.Yes.-> NotBillable

        MinAccess -.No.-> HighestRoleGuest?{Member Highest Role<br/> is Guest?}
        HighestRoleGuest? -.Yes.-> LicenseType{Ultimate License?}
        LicenseType -.No.-> Billable
        HighestRoleGuest? -.No.-> Billable

        LicenseType -.Yes.-> NotBillable

        subgraph in_hierarchy[User Is a Member of the Root Group hierarchy]
            DM{Direct Member of the Root Group?} -.No.->DMSub{Direct Member of a sub-group?}
            DM -.Yes.->Member[Is a Member]
            DMSub -.Yes.->Member
            DMSub -.No.->DMProject{Member of a Project in the hierarchy?}
            DMProject -.Yes.->Member
            DMProject -.No.-> InvitedMember{Member of an invited Group?}

            InvitedMember -.Yes.-> Member
            InvitedMember -.No.-> NotMember[Not a Member<br/>See note 1]
        end

        subgraph activesub[Is Member Active?]
            MemberStateIsActive{`Member.state` is active?} -.Yes.-> RequestedInvite{User Requested Access?<br/>See note 3}
            MemberStateIsActive -.No.-> NotActive

            RequestedInvite -.Yes.-> AcceptedRequest{Request was accepted?}
            AcceptedRequest -.No.-> NotActive[Not an active member]
            AcceptedRequest -.Yes.-> ActiveMember[Active Member]

            RequestedInvite -.No.-> Invited{User was Invited?<br/>See note 4}

            Invited -.No.-> NotActive
            Invited -.Yes.-> AcceptedInvite{User accepted invite?}
            AcceptedInvite -.No.->NotActive
            AcceptedInvite -.Yes.->ActiveMember
        end
```

Notes (reconstructed from the billable members code; the original notes were
lost when the chart was first added):

1. "Member of an invited Group" includes inherited membership:
   [`invited_or_shared_group_members`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/ee/app/models/concerns/gitlab_subscriptions/billing/group.rb)
   collects members of the invited Group **and its ancestor Groups**, since
   those Users inherit membership of the invited Group. Only a User with no
   `Member` record in any source counted by
   [`Namespaces::BilledUsersFinder`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/ee/app/finders/namespaces/billed_users_finder.rb)
   is "Not a Member", and so not billable, regardless of what they can see or
   do in public Groups and Projects.
2. Each member source filters users through
   [`billed_users_from_members`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/ee/app/models/concerns/gitlab_subscriptions/billing/group.rb),
   which uses `User.without_bots` to exclude all
   [`BOT_USER_TYPES`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/app/models/concerns/has_user_type.rb):
   Project bots (resource access tokens), Service Accounts, and internal bots
   such as the support and security bots.
3. The member sources use the
   [`active_without_invites_and_requests`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/app/models/member.rb)
   scope, which excludes pending access requests (`Member.requested_at` is
   set). Once the request is accepted, `requested_at` is cleared and the Member
   counts.
4. The same
   [`active_without_invites_and_requests`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/app/models/member.rb)
   scope excludes pending invites: a `Member` record with an `invite_token` and
   no User linked yet. Once the invite is accepted, the Member is linked to the
   User and counts.

## SM Billable Members chart

This chart is for reference only and is based on information from 2023. See
[What is a Billable Member?](#what-is-a-billable-member).

In this chart, "Member" refers to a Group or Project `Member` as used to determine
Billable Members. It is unrelated to [Organization Membership](#organization-membership),
and does not indicate whether a User is a member of an Organization.

```mermaid
flowchart TD
        user[Is the User Billable?]
        user -->UserState{Active `User` State?}
        UserState -.Yes.-> H{Human?}
        UserState -.No.-> NotBillable

        H -.No.-> PB{Project Bot?}
        PB -.No.-> SU{Service User?}
        SU -.No.-> NotBillable[Not Billable]


        SU -.Yes.-> InGroupOrProject
        PB -.Yes.-> InGroupOrProject
        H -.Yes.-> InGroupOrProject{Member of a Group or Project?}

        InGroupOrProject -.No.-> LicenseType
        InGroupOrProject -.Yes.-> HighestRoleGuest?{Highest Role is Guest?}


        HighestRoleGuest? -.Yes.-> LicenseType{Ultimate License?}
        LicenseType -.No.-> Billable
        HighestRoleGuest? -.No.-> Billable

        LicenseType -.Yes.-> NotBillable
```
