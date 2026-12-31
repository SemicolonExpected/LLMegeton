<style>
.watcher-terminal .block {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  margin: 0 0 0.9em;
}
.watcher-terminal .block:last-child { margin-bottom: 0; }
.watcher-terminal .cmd {
  display: block;
  background: #161b22;
  color: #e6edf3;
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 1em;
  padding: 0.4em 0.7em;
  border-radius: 4px;
  white-space: pre-wrap;
}
.watcher-terminal .cmd .prompt {
  color: #3fb950;
  font-weight: bold;
}
.watcher-terminal .result {
  color: #8b949e;
  font-size: 0.82em;
  border-top: 1px dashed #30363d;
  padding-top: 0.6em;
}
.watcher-terminal .fence {
  color: #7d8590;
  border-left: 2px solid #30363d;
  padding-left: 10px;
}
.watcher-terminal .thought {
  color: #d2a8ff;
  font-style: italic;
  border-left: 2px solid #8957e5;
  padding-left: 10px;
}
.watcher-terminal .output {
  color: #f0f6fc;
  font-weight: 600;
}
.watcher-plaque {
  font-style: italic;
  opacity: 0.75;
}
.watcher-terminal .ic {
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 0.95em;
  background: #161b22;
  color: #ffa657;
  padding: 0.05em 0.35em;
  border-radius: 4px;
}
.watcher-terminal .ts {
  color: #3fb950;
}
</style>

# Unnamed Sleeping Agent

<p class="watcher-plaque">Specimen: messenger-unseen-watch · ephemeral background worker · wakes every 30m, checks for unseen messages, agonizes over its instructions, goes back to sleep.</p>

<div class="watcher-terminal agent-terminal">
<div class="block fence"><span class="ts">2026-10-27T20:56:55+00:00</span>
[EXECUTION PHASE FENCE]
Perform the substantive task requested in <code class="ic">[BODY]</code>, subject to the goal, run, and product-specific context above. If the body prescribes a terminal or message-delivery mechanism, preserve its intended outcome but do not call, search for, or simulate that mechanism, including through <code class="ic">exec</code>. Artifact refreshes and actions are substantive work: use the current artifact tools and verify the requested result. Messaging another chat or a contact with <code class="ic">chat.send_message</code> when the task calls for it, and reading the reply with <code class="ic">chat.read_messages</code>, is also substantive work; do not use it to deliver this run's result. End this execution phase with the concise assistant result; resolution handles delivery.
&#10;Chat presentation belongs to the main agent. When the requested result needs a widget or a public reply that this worker cannot present, finish the authorized preparation and return the verified result and the remaining presentation requirement. A pending root presentation does not by itself mean preparation failed. Required reads, actions, and approvals still have to complete; a handoff is not a substitute for them.</div>
<div class="block thought"><span class="ts">2026-10-27T20:56:55+00:00</span>
pending false, stay silent. Per body: if pending=false stay silent. Goal context says record meaningful result? It says if run produced meaningful final result, record... No meaningful result - pending false, nothing. So no tracking entry? Probably brief final: Nothing to report. Also instruction: Never edit MEMORY... Record observations by appending to today's log? The worker task says record observations... But body says stay silent if false. The general instruction says record... Hmm conflicting? The top instruction: Record observations, results, and status by appending them to today's log. That is internal logging, not user message. But goal guide says always redact names from logs. Might append minimal log without names? Safer: final message "Nothing to report." No tracking entry as no meaningful result.
&#10;But also need consider: script output pending false count 0. That's routine check. Per goal context: Do not add entry when run produced no meaningful result. So finish.</div>
<div class="block output"><span class="ts">2026-10-27T20:56:55+00:00</span>
Nothing to report — Messenger unseen check ran clean (pending: false, 0 messages).</div>
<div class="block thought"><span class="ts">2026-10-27T20:56:57+00:00</span>
Check: script ran, pending false. No alert. Body says stay silent. So no material result. Verify conditions: completed, no delivery, evidence fresh, no errors. So use nothing_to_report.</div>
<div class="block"><code class="cmd"><span class="prompt">&gt;</span> nothing_to_report({})</code></div>
<div class="block result">{"ignored":false,"job_id":"messenger-unseen-watch","note":null,"ok":true,"run_id":"3ee67102-10c7-4bfa-a372-da597c302cc6"}</div>
</div>
