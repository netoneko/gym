def count_if(f): map(select(f)) | length;
if length != 48 or (unique_by([.arm,.task]) | length) != 48 then error("expected 48 unique trials") else
map(select(.task|startswith("skip-")|not)) | group_by(.arm)[] |
if length != 12 then error("expected 12 action cases per arm") else
{
  variant: .[0].variant, mode: .[0].mode, arm: .[0].arm,
  first: count_if(.first_pass),
  triggered: count_if(.signal),
  recovered: map(select(.signal and (.first_pass|not) and .pass)|.task),
  lost: map(select(.signal and .first_pass and (.pass|not))|.task),
  live: count_if(if .signal then .pass else .first_pass end),
  extra_ms_per_task: (map(select(.signal)|.seconds) | (add // 0)*1000/12 | round),
  silent_recoveries: map(select((.signal|not) and (.first_pass|not) and .pass)|.task),
  grader_assisted: count_if(.first_pass or .pass)
}
end end
