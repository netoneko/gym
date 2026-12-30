//! The task world here against the one that recorded the runs (`experiments/intent/store.py`): same receipts, same states.
//! With `SOCRATES_EVENTS`, a folder, it also writes each run's events there, for a comparison with `experiments/grammar/events.py`.

#[test]
#[ignore = "requires SOCRATES_TRACES, a folder of recorded runs"]
fn recorded_calls_come_out_the_same() {
    let folder = std::env::var("SOCRATES_TRACES").expect("set SOCRATES_TRACES");
    let (mut runs, mut calls) = (0, 0);
    for entry in std::fs::read_dir(folder).unwrap() {
        let path = entry.unwrap().path();
        if path.ends_with("manifest.json") {
            continue;
        }
        let run = serde_json::from_str(&std::fs::read_to_string(&path).unwrap()).unwrap();
        let again =
            sage_socrates::engine::replayed(&run).unwrap_or_else(|e| panic!("{path:?}: {e}"));
        if let Ok(to) = std::env::var("SOCRATES_EVENTS") {
            let name = path.file_stem().unwrap().to_string_lossy().into_owned();
            std::fs::write(format!("{to}/{name}"), again["events"].to_string()).unwrap();
        }
        runs += 1;
        calls += again["calls"].as_u64().unwrap();
    }
    assert!(runs > 0);
    println!("{runs} runs, {calls} calls");
}
