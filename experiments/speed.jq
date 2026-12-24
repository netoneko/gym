def median: sort | .[1];
def rounded: (. * 100 | round) / 100;
group_by(.threads)[] |
if (map(.run)|sort) != [0,1,2,3] then error("need one warmup and three measurements per thread count") else
  .[0] as $first | map(select(.warmup==false)) |
  {
    threads:$first.threads, load_s:($first.load_s|rounded), context_s:($first.context_s|rounded),
    prompt_tps:(map(.prefill_tps)|median|rounded),
    decode_tps:(map(.decode_tps)|median|rounded),
    prefill_ms:(map(.prefill_128_s)|median * 1000 |round),
    decode_ms:(map(.decode_32_s)|median * 1000 |round)
  }
end
