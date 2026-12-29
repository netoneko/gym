# Later: a LoRA for ending every reply with a tool call

Status: an idea, nothing trained or measured in the gym yet (2026-12-28).

**The behaviour.** An agent's reply always ends with a tool call. Either it is the next step of the task, or it is `done`,
which means: I have finished and do not expect a result. A reply that only announces a step ("now I will check the file")
then cannot end a turn, and the program never has to guess whether the model has stopped or forgotten.

**What a program can do without training.** When a reply has no tool call, send one more request with
`tool_choice: required` and the question which tool comes next, and leave neither the question nor `done` in the
conversation. First observations with Ministral 3B, one run each, no comparison to rely on:

- The wording decides. Asked to "do whatever is still to be done, or use `done`", the model answered a greeting with 14 requests in
  122 s, inventing work. Told that its reply had been sent, that `done` comes now and that conversation is not a task, and with a
  description on the `done` tool: 1 request, 6 s.
- It often writes the word "done" into the text instead of calling the tool. The program has to accept that too.
- Every reply without a tool call costs one more request.

**What a LoRA should buy.** The call to `done` in the same reply, so no second request; fewer invented tasks after small talk;
fewer turns that end with an announced step.

**Data.** Turns from agent logs, each with the right ending: tasks that need another step, finished tasks, and plain conversation,
which has to be well represented, because a model trained only on tasks will find work in a greeting. Private
conversations are not used without the agreement of the people in them.

**Measure**, with and without the adapter, on held-out turns: replies that end with a tool call at the first request;
`done` while the task was not finished; steps after it was; requests and time per finished task; and the usual gym tasks, to see
that nothing else got worse.
