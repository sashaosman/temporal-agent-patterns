# Temporal Agent Patterns

Durable execution patterns for AI agent platforms, built on Temporal.

Agent work is long running, flaky, and full of human gates. A research task
runs for twenty minutes, waits two days for an approval, then publishes. If
that lives in a regular process, every deploy and every crash is a chance to
lose it. These patterns are the ones I reach for when agent work has to
survive the real world.

## The patterns

**ResearchWithApproval**
Agent work with a human gate in the middle. The workflow gathers sources,
drafts a result, then waits on a signal. The wait is durable: workers can
restart, deploy, or crash and the workflow is still there when the human
answers. No polling, no held threads, no state table to babysit.

**Approval state query**
Waiting callers can ask the workflow directly. `ResearchWithApproval`
exposes an `approval_state` query that returns `pending`, `approved`,
or `rejected`, so nobody has to read workflow history just to learn
whether the human has decided yet.

**Approval deadlines**
Not every gate should wait forever. `examples/approval_timeout.py` gives
the approval wait two days, then hands the draft back unpublished and
marked as timed out. A missed deadline never counts as a yes. The
continue-as-new variant waits in short rounds instead;
`examples/approval_wait_client.py` is its client side, starting the
wait, sending the approval, and printing the outcome plainly when the
wait ran out instead. If you did not start the wait,
`examples/poll_approval_state.py` reconnects by workflow id and polls
the `approval_state` query until it decides. The deadline wait answers
the same query, and `examples/poll_approval_deadline.py` is its watcher.
`examples/approval_deadline_client.py` is the deadline workflow's own
client side, starting it, sending the approval, and keeping a timed out
draft apart from a rejected one in what it prints.
`examples/poll_continue_as_new.py` is the watcher for the
continue-as-new wait: it reconnects by workflow id and polls the
same query, keeping in mind the state resets to pending for a
round right after each continue-as-new.
`examples/start_and_watch_continue_as_new.py` puts the two halves
in one run: it starts the wait, sends the approval, and polls
approval_state until it decides, only blocking on the result once
the gate has actually answered.

**FanOutResearch**
Split a broad question into subtopics and run each as a child workflow.
Branches fail and retry independently, and each one keeps its own clean
history, which matters when you need to explain what the system did.
When losing one branch should not lose the rest, `FanOutResearchPartial`
returns a result row per branch with the error on the failed ones;
`examples/partial_fanout.py` is the client side, printing what came
back and treating a partial run as a failure for scripting purposes.
When the fan-out itself needs a human yes first,
`examples/fanout_approval_gate.py` waits up to two days for approval
before anything fans out, and a no or a missed deadline starts
nothing at all. The plain fan-out has the same gate in
`examples/fanout_plain_approval_gate.py`, for runs where losing one
branch should lose the rest. `examples/fanout_plain_gate_client.py`
is that gate's client: it starts the workflow, sends the approval,
and prints what came back, saying plainly when the gate stayed shut.
If you did not start the gated run, `examples/poll_fanout_gate.py`
reconnects by workflow id and polls the gate's `approval_state`
query until it decides, with the same exit codes as the other
polling example. The plain gate has the matching watcher in
`examples/poll_plain_fanout_gate.py`. `examples/fanout_gate_client.py` is the partial
gate's own client: it starts the gated workflow, sends the
approval, and prints one line per branch, saying plainly when the
gate stayed shut. The two polling examples share their watch loop
through `examples/polling.py`; only the workflow they query differs.

**Retry and timeout presets**
Not every activity deserves the same retries. Fetches are flaky and cheap,
model calls are slow and cost money, publishing is the step you least want
to run twice. `patterns.policies` holds one preset per kind so workflows
stop carrying copied magic numbers, and `examples/retry_and_timeout.py`
walks through a workflow that uses them.

**Saga compensation for publish**
Publishing is not one step, it is draft, publish, announce, and a
failure in the middle leaves a mess a retry cannot fix. `PublishSaga`
records each step as it lands; if a later step gives up, the
compensations for the steps that did land run in reverse order
(retract the announcement, retract the publish, delete the draft)
before the failure surfaces. `patterns.saga` holds the plan logic.
`examples/publish_saga.py` runs it against a local server, and
`examples/saga_approval_client.py` is the client that starts it and sends the approval. `examples/saga_approval_deadline.py` adds a human gate in front of the
publish step: draft first, wait up to two days for approval, and
compensate the draft away if the answer is no or never comes. That
workflow now answers the same `approval_state` query as the others,
and `examples/poll_saga_approval.py` is its watcher.
`examples/start_and_watch_saga_approval.py` combines the two: it starts
the workflow, sends the approval, and polls the gate until it decides.

**ScheduledDigest**
A recurring workflow that continues as new on each cycle. History stays
bounded no matter how long the schedule runs, which is the detail everyone
forgets until a workflow has two million events.
`examples/scheduled_digest.py` is the client side: it starts a digest
under a stable per topic workflow id, so rerunning the example does not
mint a second digest for the same topic.

## Integrations

**OpenTelemetry** (https://github.com/open-telemetry/opentelemetry-python,
Apache License 2.0), through the Temporal Python SDK's own contrib
package (https://github.com/temporalio/sdk-python, MIT License).
`patterns.tracing.tracing_interceptor()` builds the SDK's
TracingInterceptor, with the import done lazily so the patterns
never require the OpenTelemetry packages; install the `tracing`
extra (`pip install temporal-agent-patterns[tracing]`) and pass the
interceptor to `Client.connect` to have spans follow workflow and
activity calls. `patterns.tracing.branch_attributes()` turns a
finished fan-out into the flat span attributes a trace wants:
branch counts and the failed topics. No upstream code is copied or
vendored here.

## Why Temporal for agents

- Agent steps fail in creative ways. Retries with real backoff beat a
  hand rolled retry loop in a queue consumer.
- Approvals and waits are first class signals and timers, not rows in a
  database that a cron job sweeps.
- The history is the audit trail. Every activity, input, and result is
  recorded in order, which makes postmortems and compliance reviews
  dramatically easier.

## Run it

```bash
temporal server start-dev
pip install -e .
python -m patterns.worker
```

The worker registers the core workflows plus the runnable example
workflows (approval deadline, approval continue-as-new, model heartbeat,
retry presets, and the saga approval gate), so a client can start any of
them against the same worker. The one thing it needs that was easy to
miss: `draft_summary_in_chunks`, which the heartbeat example uses.

## Tests

Activity logic is plain async Python and unit tested without a server:

```bash
pytest
```

## License

MIT
