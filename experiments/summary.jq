def count_if(f): map(select(f)) | length;
if length != 48 then error("expected 48 scored trials") else
group_by(.arm)[] |
{
  arm: .[0].arm,
  nl: count_if(.pass and (.task|startswith("nl-"))),
  ic: count_if(.pass and (.task|startswith("ic-"))),
  abstain: count_if(.pass and (.task|startswith("skip-"))),
  tokens: map(.tokens)|add,
  mean_ms: (map(.seconds + (if .arm=="gated" then .routing_seconds else 0 end))|add * 1000 / length | round),
  passed: map(select(.pass)|.task)
}
end
