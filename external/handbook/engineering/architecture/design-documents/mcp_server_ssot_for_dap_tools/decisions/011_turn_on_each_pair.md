---
title: "MCP server SSoT for DAP tools ADR 011: Each pair turns on after its parity check"
description: "Each MCP tool says true or false for every native tool it can replace, and a spec fails when a native name has no answer."
status: accepted
creation-date: "2026-11-16"
authors: [ "@terrichu" ]
toc_hide: true
---

## Context

A pair exists as soon as a listed MCP tool's name or alias is a built-in tool name
([decision 002](002_pairs_in_meta.md)). Before this decision, the swap flag turned on every pair that existed, so
nothing made a pair wait for its parity check ([rule 2](../_index.md#rules-that-apply-everywhere)):

- When the flag turns on, every pair in "The native name is already an alias" on the [pairs page](../pairs.md) swaps
  at once. That includes `save_vulnerability`, which requires `action`, and its aliases don't set it.
- Rule 2 asks a pair that widens access to wait for the pre-approval rule in
  [decision 009](009_accept_widening_under_governance.md), but nothing enforces it.
- An alias added for another reason, such as a rename, turns a pair on with no parity check.

## Decision

- Each MCP tool declares `native_tool_swaps`: a hash from each built-in tool name the tool answers to, its own name
  or an alias, to `true` or `false`. `true` means the pair passed the parity check. The default is an empty hash.
- `tool_aliases` doesn't change. It still lists every old name, whether a native tool's or an MCP tool's, and still
  makes governance apply to the MCP tool ([decision 002](002_pairs_in_meta.md)).
- The MCP server puts only the names set to `true` in `com.gitlab/replaces`. An MR sets a pair to `true` after its
  parity check. [Decision 007](007_rollout_flags.md) says when the pair goes live.
- Every consumer uses only the pairs set to `true`: DWS through `com.gitlab/replaces`, and the AI Catalog picker and
  the Rails mapping for saved agents when they look up pairs ([decision 005](005_remove_built_ins.md)).
- The picker and the Rails mapping use a `true` pair only while the swap flag and `duo_mcp_tool_governance` are on
  for the user's governing namespace, the same check as `com.gitlab/replaces`. Otherwise the picker still lists the
  built-in tool, and Rails doesn't send the MCP tool for it.
- A spec checks every listed MCP tool. The keys of `native_tool_swaps` must be exactly the tool's name and aliases
  that are built-in tool names, and every value must be `true` or `false`.
- The spec fails as soon as it merges unless every pair that exists already has an entry. So the first MR adds the
  spec and `native_tool_swaps` together. It adds an entry for every pair that exists today, the "Same name" and "The
  native name is already an alias" groups on the [pairs page](../pairs.md), and sets every entry to `false`
  ([phase 2](../_index.md#phases)). No pair turns on in that MR. Each later MR sets one pair to
  `true` after its parity check.
- `native_tool_swaps` doesn't live in AI Catalog code. The spec reads the built-in tool names through
  `Ai::ToolRules::Registry.all_tool_names`, which governance already uses to find pairs.

### Proposed code

An MCP tool with two native names, where one pair passed the parity check and the other waits on `start_discussion`:

```ruby
# app/services/mcp/tools/notes/save_note_service.rb
override :tool_aliases
def self.tool_aliases
  %w[create_merge_request_note create_workitem_note create_work_item_note]
end

override :native_tool_swaps
def self.native_tool_swaps
  { 'create_merge_request_note' => true, 'create_work_item_note' => false }
end
```

`create_workitem_note` is an old MCP tool name, not a built-in tool name, so it has no entry.

A pair where the MCP tool has the native tool's name lists its own name:

```ruby
# app/services/mcp/tools/merge_requests/get_merge_request_service.rb
override :native_tool_swaps
def self.native_tool_swaps
  { 'get_merge_request' => false }
end
```

`BaseService` returns an empty hash, next to its `tool_aliases` default. A REST-backed tool declares the hash in its
`route_setting :mcp`, next to `tool_aliases`, and `ApiTool` reads it from there:

```ruby
# app/services/mcp/tools/base/base_service.rb
def self.native_tool_swaps
  {}
end

def native_tool_swaps
  self.class.native_tool_swaps
end

# app/services/mcp/tools/base/api_tool.rb
def native_tool_swaps
  (settings[:native_tool_swaps] || {}).transform_keys(&:to_s)
end
```

The EE `ListTools` handler adds the names set to `true` to the tool's `_meta`. It does this only while the swap flag
and `duo_mcp_tool_governance` are on for the user's governing namespace ([decision 002](002_pairs_in_meta.md)).
`governed_tool_data` calls it first, before its governance checks can return early, so no other flag decides it.
Orbit command tools aren't in `manager.tools`, so they get no entry:

```ruby
# ee/lib/ee/api/mcp/handlers/list_tools.rb
override :governed_tool_data
def governed_tool_data(tool_data, tool_name, current_user)
  tool_data = tool_data.deep_merge(_meta: native_tool_swap_meta(tool_name, current_user))
  return super unless ::Ai::ToolRules::McpGovernance.enabled_anywhere? && governed_namespace(current_user)

  # ...the existing governance checks, unchanged
end

def native_tool_swap_meta(tool_name, current_user)
  tool = manager.tools[tool_name]
  return {} unless tool && native_tool_swap_enabled?(current_user)

  swapped = tool.native_tool_swaps.filter_map { |name, on| name if on }
  swapped.any? ? { 'com.gitlab/replaces' => swapped } : {}
end
```

The spec loops over every listed MCP tool. `Manager#list_tools` also returns unlisted tools, so the spec skips them,
as decision 002 does:

```ruby
# ee/spec/services/mcp/tools/native_tool_swaps_spec.rb
RSpec.describe 'MCP tool native_tool_swaps', feature_category: :mcp_server do
  it 'has an entry for every built-in tool name a listed tool answers to' do
    built_in_names = Ai::ToolRules::Registry.all_tool_names

    mismatched = Mcp::Tools::Manager.new.list_tools.filter_map do |name, tool|
      next if tool.unlisted?

      expected = ([name, *tool.tool_aliases] & built_in_names).sort
      declared = tool.native_tool_swaps.keys.sort

      "#{name}: answers to #{expected}, native_tool_swaps has #{declared}" unless expected == declared
    end

    expect(mismatched).to be_empty, <<~MSG
      Add each built-in tool name to native_tool_swaps: true once the pair passes the
      parity check, false until then. Remove names the tool no longer answers to.
        #{mismatched.join("\n  ")}
    MSG
  end

  it 'sets every native_tool_swaps value to true or false' do
    values = Mcp::Tools::Manager.new.list_tools.values.flat_map { |tool| tool.native_tool_swaps.values }

    expect(values).to all(be_in([true, false]))
  end
end
```

The equality check in the first example covers three cases:

1. A key that isn't the tool's name or an alias, or isn't a built-in tool name, fails. A pair set to `true` is always
   a real pair.
2. An alias removed while its key stays fails, so `native_tool_swaps` and `tool_aliases` can't drift apart.
3. A new alias that's a built-in tool name fails until the MR adds it as `true` or `false`.

The second example fails on any other value, such as `nil` or the string `'false'`. `ListTools` reads any value
except `nil` and `false` as on, so the string `'false'` would turn the pair on.

`ee/spec/lib/ee/api/mcp/handlers/list_tools_spec.rb` also checks that `com.gitlab/replaces` lists only the names set to
`true`, and is missing while either flag is off.

## Consequences

- Each pair turns on by itself. `create_merge_request_note` can turn on while `create_work_item_note` waits.
- When the swap flag turns on, only the pairs set to `true` swap. As of 2026-11-16, no tool declares
  `native_tool_swaps`, so every pair starts at `false`.
- Turning a pair back off in Rails reaches self-managed and Dedicated only in a release. The DWS off switch in
  [decision 007](007_rollout_flags.md) stays the fast way.
- `native_tool_swaps` repeats names from `tool_aliases`. The spec fails when they differ.

## Alternatives considered

| Alternative | Why not |
|---|---|
| One list of ready pairs in a Rails constant | It sits apart from the tools it covers, so a tool's file doesn't show which of its pairs are on. |
| One true or false per MCP tool | All of a tool's pairs turn on together, so a gap in one holds back the others. `start_discussion` on `create_work_item_note` would hold back `create_merge_request_note`, and the 8 `search` scopes would turn on together. |
| Move a name out of `tool_aliases` into a list of turned-on names | It changes what `tool_aliases` means, and the manager and governance would read two methods to find a tool's names. |
| A true or false mark on each tool in `built_in_tool_definitions.rb` | That file is AI Catalog code, which the MCP server team doesn't own. It also doesn't list every Python DAP tool. |
