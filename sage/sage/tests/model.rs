use sage::{Config, Error, Model, Session, Token};
use std::{path::PathBuf, time::Instant};

fn model_path() -> PathBuf {
    std::env::var_os("SAGE_TEST_MODEL")
        .expect("set SAGE_TEST_MODEL")
        .into()
}

#[test]
#[ignore = "requires SAGE_TEST_MODEL"]
fn tokenization_and_decode() {
    let model = Model::load(&model_path(), 0).unwrap();
    let config = Config {
        threads: 2,
        batch_threads: 3,
        ..Config::default()
    };
    let mut session = Session::new(&model, config).unwrap();
    let text = "List active boxes.";
    let tokens = model.tokenize(text, false, false).unwrap();
    assert_eq!(
        model.detokenize(&tokens, false, false).unwrap(),
        text.as_bytes()
    );
    assert_eq!(session.logits(), Err(Error::NoLogits));
    assert_eq!(session.advance(&[-1]), Err(Error::Token(-1)));
    assert_eq!(session.advance(&[]), Err(Error::EmptyInput));
    session
        .advance_batches(&[&tokens[..1], &tokens[1..]])
        .unwrap();
    let token = session.greedy(false).unwrap();
    assert!((0..model.vocab_size() as i32).contains(&token));
    session.advance(&[token]).unwrap();
    assert_eq!(session.logits().unwrap().len(), model.vocab_size());
}

fn branch(session: &mut Session<'_>, count: usize) -> (Vec<Token>, Vec<Vec<u32>>) {
    let mut ids = Vec::new();
    let mut rows = Vec::new();
    for _ in 0..count {
        rows.push(
            session
                .logits()
                .unwrap()
                .iter()
                .map(|logit| logit.to_bits())
                .collect(),
        );
        let token = session.greedy(true).unwrap();
        ids.push(token);
        session.advance(&[token]).unwrap();
    }
    (ids, rows)
}

#[test]
#[ignore = "requires SAGE_TEST_MODEL"]
fn snapshots_replay_bits() {
    let model = Model::load(&model_path(), 0).unwrap();
    let config = Config {
        threads: 3,
        batch_threads: 3,
        ..Config::default()
    };
    let mut session = Session::new(&model, config).unwrap();
    let prefix = model
        .tokenize(
            "Count from one to twenty and list each number.",
            true,
            false,
        )
        .unwrap();
    session.advance(&prefix).unwrap();

    let timer = Instant::now();
    let a = session.snapshot().unwrap();
    let save = timer.elapsed();
    let expected = branch(&mut session, 8);
    let b = session.snapshot().unwrap();
    let from_b = branch(&mut session, 4);

    let timer = Instant::now();
    session.restore(&a).unwrap();
    let restore = timer.elapsed();
    assert_eq!(branch(&mut session, 8), expected);
    session.restore(&b).unwrap();
    assert_eq!(branch(&mut session, 4), from_b);
    session.restore(&a).unwrap();
    let alternative = (expected.0[0] + 1) % model.vocab_size() as i32;
    session.advance(&[alternative, alternative]).unwrap();
    session.restore(&a).unwrap();
    assert_eq!(branch(&mut session, 8), expected);

    drop(session);
    let mut fresh = Session::new(&model, config).unwrap();
    fresh.restore(&a).unwrap();
    assert_eq!(branch(&mut fresh, 8), expected);
    drop(fresh);

    let mut different_context = Session::new(
        &model,
        Config {
            context: 1024,
            ..config
        },
    )
    .unwrap();
    assert_eq!(
        different_context.restore(&a),
        Err(Error::IncompatibleSnapshot)
    );
    assert_eq!(different_context.logits(), Err(Error::NoLogits));
    drop(different_context);

    // A separate model load is a distinct identity even when the file matches.
    let foreign_model = Model::load(&model_path(), 0).unwrap();
    let mut foreign = Session::new(&foreign_model, config).unwrap();
    assert_eq!(foreign.restore(&a), Err(Error::IncompatibleSnapshot));
    assert_eq!(foreign.logits(), Err(Error::NoLogits));

    println!(
        "{{\"snapshot_a_bytes\":{},\"snapshot_b_bytes\":{},\"save_ms\":{},\"restore_ms\":{},\"prefix_tokens\":{}}}",
        a.size_bytes(), b.size_bytes(), save.as_secs_f64() * 1000.0,
        restore.as_secs_f64() * 1000.0, prefix.len()
    );
}

#[test]
#[ignore = "requires SAGE_TEST_MODEL"]
fn captured_turns_keep_greedy_tokens() {
    use sage::stats::{Point, Reporter, TurnStats};
    let gpu_layers = std::env::var("SAGE_TEST_GPU_LAYERS")
        .ok()
        .map(|value| value.parse().unwrap())
        .unwrap_or(0);
    let model = Model::load(&model_path(), gpu_layers).unwrap();
    let config = Config {
        batch: 64,
        micro_batch: 32,
        ..Config::default()
    };
    let prompt = model
        .tokenize(&"List active boxes. ".repeat(18), false, false)
        .unwrap();
    let blocks = vec![0, 15];
    let mut reporter = Reporter::new(blocks.clone(), Default::default()).unwrap();
    let mut baseline = Session::new(&model, config).unwrap();
    let mut observed = Session::with_residuals(&model, config, &blocks).unwrap();
    let mut last = None;
    let mut max_logit_difference = 0.0_f32;
    let mut different_logit_rows = 0;
    for _ in 0..2 {
        let mut turn = TurnStats::default();
        baseline.advance(&prompt).unwrap();
        observed.advance_captured(&[&prompt]).unwrap();
        turn.capture(&observed, &reporter, Point::Prompt).unwrap();
        assert!(observed.residual(1).unwrap().iter().any(|&v| v != 0.0));
        for i in 0..16 {
            let token = baseline.greedy(true).unwrap();
            assert_eq!(observed.greedy(true).unwrap(), token);
            let logits = observed.logits().unwrap();
            let difference = baseline
                .logits()
                .unwrap()
                .iter()
                .zip(logits)
                .map(|(left, right)| (left - right).abs())
                .fold(0.0_f32, f32::max);
            different_logit_rows += usize::from(difference > 0.0);
            max_logit_difference = max_logit_difference.max(difference);
            turn.observe_token(logits, token).unwrap();
            baseline.advance(&[token]).unwrap();
            if i == 4 || i == 15 {
                observed.advance_captured(&[&[token]]).unwrap();
                let point = if i == 4 { Point::Thinking } else { Point::End };
                turn.capture(&observed, &reporter, point).unwrap();
            } else {
                observed.advance(&[token]).unwrap();
                assert_eq!(observed.residual(0), Err(Error::NoResidual));
            }
        }
        let row = reporter
            .finish(
                turn,
                prompt.len(),
                Default::default(),
                Default::default(),
                "test",
                None,
            )
            .unwrap();
        let prompt_state = &row["states"]["prompt"][0];
        if let Some(previous) = &last {
            assert_eq!(&prompt_state["l2"], previous);
            assert!(prompt_state["cosine_previous"].as_f64().unwrap() > 0.999999);
        }
        last = Some(prompt_state["l2"].clone());
        baseline.reset().unwrap();
        observed.reset().unwrap();
        assert_eq!(observed.residual(0), Err(Error::NoResidual));
    }
    println!(
        "{{\"parity_ids\":32,\"different_logit_rows\":{different_logit_rows},\"max_logit_difference\":{max_logit_difference}}}"
    );
}

#[test]
#[ignore = "requires SAGE_TEST_MODEL"]
fn named_taps_read_every_part_and_change_nothing() {
    let path = std::env::var_os("SAGE_TEST_MODEL").expect("set SAGE_TEST_MODEL");
    let model = Model::load(std::path::Path::new(&path), 0).unwrap();
    let config = Config::default();
    let ids = model.tokenize("Name three colours.", true, false).unwrap();
    let probe = Session::with_taps(&model, config, &["none".to_owned()]).unwrap();
    let nodes = probe.describe(&ids).unwrap();
    let taps: Vec<String> = nodes
        .lines()
        .filter_map(|l| l.split('\t').next())
        .filter(|n| n.starts_with("l_out-") || n.starts_with("ffn_out-"))
        .map(str::to_owned)
        .collect();
    assert!(taps.len() > 16);
    let mut plain = Session::new(&model, config).unwrap();
    let mut tapped = Session::with_taps(&model, config, &taps).unwrap();
    plain.advance(&ids).unwrap();
    tapped.advance_captured(&[&ids]).unwrap();
    assert_eq!(plain.logits().unwrap(), tapped.logits().unwrap());
    for i in 0..taps.len() {
        let row = tapped.tap(i).unwrap();
        assert!(!row.is_empty() && row.iter().all(|v| v.is_finite()));
    }
    let mut missing = Session::with_taps(&model, config, &["no_such_part-0".to_owned()]).unwrap();
    missing.advance_captured(&[&ids]).unwrap();
    assert!(missing.tap(0).is_err());
}

#[test]
#[ignore = "requires SAGE_TEST_MODEL"]
fn edits_reach_the_model_once_and_an_empty_one_changes_nothing() {
    use sage::{Change, Edit};
    let path = std::env::var_os("SAGE_TEST_MODEL").expect("set SAGE_TEST_MODEL");
    let model = Model::load(std::path::Path::new(&path), 0).unwrap();
    let ids = model
        .tokenize("The capital of France is", true, false)
        .unwrap();
    let (last, start) = ids.split_last().unwrap();
    let taps = ["l_out-5".to_owned(), "l_out-6".to_owned()];
    let mut s = Session::with_taps(&model, Config::default(), &taps).unwrap();
    s.advance(start).unwrap();
    let save = s.snapshot().unwrap();
    s.advance(&[*last]).unwrap();
    let stock = s.logits().unwrap().to_vec();

    fn run<'m>(
        s: &mut Session<'m>,
        save: &sage::Snapshot<'m>,
        last: i32,
        change: Change,
    ) -> (Vec<f32>, f32, Vec<f32>, Vec<f32>) {
        s.restore(save).unwrap();
        let edit = Edit {
            tap: 0,
            start: 7,
            change,
        };
        let before = s.advance_edited(last, &[edit]).unwrap().remove(0);
        let (after, next) = (s.tap(0).unwrap()[7], s.tap(1).unwrap().to_vec());
        (before, after, next, s.logits().unwrap().to_vec())
    }
    let (before, after, next, logits) = run(&mut s, &save, *last, Change::Scale(1, 1.));
    assert_eq!(before, [after]);
    assert_eq!(logits, stock);
    let (same, zero, moved, logits) = run(&mut s, &save, *last, Change::Set(vec![50.]));
    assert_eq!((same, zero), (before, 50.));
    assert_ne!(moved, next);
    assert_ne!(logits, stock);
    // Nothing stays behind.
    s.restore(&save).unwrap();
    s.advance(&[*last]).unwrap();
    assert_eq!(s.logits().unwrap(), stock);
    // Refused: outside the row, and not a number.
    s.restore(&save).unwrap();
    assert!(s
        .advance_edited(
            *last,
            &[Edit {
                tap: 0,
                start: 1 << 19,
                change: Change::Scale(1, 2.)
            }]
        )
        .is_err());
    assert!(s
        .advance_edited(
            *last,
            &[Edit {
                tap: 0,
                start: 0,
                change: Change::Set(vec![f32::NAN])
            }]
        )
        .is_err());
}

#[test]
#[ignore = "requires SAGE_TEST_MODEL"]
fn branches_go_on_alike_and_only_changes_part_them() {
    use sage::{
        debug::{Port, Refused, Stop, Test},
        Change, Error,
    };
    let path = std::env::var_os("SAGE_TEST_MODEL").expect("set SAGE_TEST_MODEL");
    let model = Model::load(std::path::Path::new(&path), 0).unwrap();
    let text = model
        .tokenize("Count: one, two, three,", true, false)
        .unwrap();
    let mut probe = Port::new(&model, Config::default()).unwrap();
    let at = probe.checkpoint(&text).unwrap();
    let greedy = |s: &Session<'_>, _: &[i32]| Ok::<_, Refused>((s.greedy(false)?, false));
    let mut stock = probe.branch(&at);
    probe.go(&mut stock, 12, greedy).unwrap();
    // In two halves, and with a change that changes nothing.
    let mut same = probe.branch(&at);
    let place = probe.place("l_out-5", 0, 9).unwrap();
    same.plan(place.clone(), Change::Scale(9, 1.), 12).unwrap();
    probe.go(&mut same, 5, greedy).unwrap();
    probe.row(&at, "l_out-3").unwrap();
    probe.go(&mut same, 7, greedy).unwrap();
    assert_eq!((&same.words, &same.first), (&stock.words, &stock.first));
    assert_eq!(same.made.len(), 12);
    // One real change, for two words.
    let mut other = probe.branch(&at);
    other
        .plan(place.clone(), Change::Set(vec![40.; 9]), 2)
        .unwrap();
    probe.go(&mut other, 12, greedy).unwrap();
    assert_ne!(other.first, stock.first);
    assert_eq!(
        other.made.iter().map(|m| m.word).collect::<Vec<_>>(),
        [0, 1]
    );
    assert_eq!(
        other.made[0].before,
        probe.row(&at, "l_out-5").unwrap()[..9]
    );
    let mut again = probe.branch(&at);
    probe.go(&mut again, 12, greedy).unwrap();
    assert_eq!(again.words, stock.words);
    // Words from outside: the same as if they had been in the text, and a change goes on after them.
    let given = model.tokenize(" and then", false, false).unwrap();
    let whole = [&text[..], &stock.words[..3], &given[..]].concat();
    let there = probe.checkpoint(&whole).unwrap();
    let mut told = probe.branch(&there);
    probe.go(&mut told, 5, greedy).unwrap();
    let mut b = probe.branch(&at);
    b.plan(place.clone(), Change::Scale(9, 1.), 5).unwrap();
    probe.go(&mut b, 3, greedy).unwrap();
    probe.append(&mut b, &given).unwrap();
    assert_eq!(b.at().next(), given[given.len() - 1]);
    probe.go(&mut b, 5, greedy).unwrap();
    assert_eq!(
        b.words,
        [&stock.words[..3], &given[..], &told.words[..]].concat()
    );
    let n = given.len();
    assert_eq!(
        b.made.iter().map(|m| m.word).collect::<Vec<_>>(),
        [0, 1, 2, 3 + n, 4 + n]
    );
    // A stop: before the word that makes the value, once, and nothing is lost by it.
    let one = probe.place("l_out-5", 7, 1).unwrap();
    let mut slow = probe.branch(&at);
    let mut values = Vec::new();
    for _ in 0..12 {
        values.push(probe.row(slow.at(), "l_out-5").unwrap()[7]);
        probe.go(&mut slow, 1, greedy).unwrap();
    }
    assert_eq!(slow.words, stock.words);
    let top = (0..12)
        .max_by(|&a, &b| values[a].total_cmp(&values[b]))
        .unwrap();
    let limit = values
        .iter()
        .enumerate()
        .filter(|v| v.0 != top)
        .map(|v| *v.1)
        .fold(f32::MIN, f32::max);
    let mut b = probe.branch(&at);
    b.plan(place.clone(), Change::Scale(9, 1.), 12).unwrap();
    b.stop_at(vec![Stop {
        place: one,
        test: Test::Above(limit),
    }]);
    let hit = probe.go(&mut b, 12, greedy).unwrap().unwrap();
    assert_eq!((hit.stop, hit.index, hit.value), (0, Some(7), values[top]));
    assert_eq!((b.read, b.words.len(), b.made.len()), (top, top, top));
    assert_eq!(probe.row(b.at(), "l_out-5").unwrap()[7], values[top]);
    assert_eq!(probe.go(&mut b, 12 - top, greedy).unwrap(), None);
    assert_eq!(
        (&b.words, &b.first, b.made.len()),
        (&stock.words, &stock.first, 12)
    );
    // The same without any change, and by the length of the whole row.
    let mut b = probe.branch(&at);
    b.stop_at(vec![
        Stop {
            place: probe.place("l_out-5", 0, 1024).unwrap(),
            test: Test::SizeAbove(1e9),
        },
        Stop {
            place: probe.place("l_out-5", 7, 1).unwrap(),
            test: Test::Above(limit),
        },
    ]);
    let hit = probe.go(&mut b, 12, greedy).unwrap().unwrap();
    assert_eq!((hit.stop, hit.value, b.read), (1, values[top], top));
    assert_eq!(probe.go(&mut b, 12 - top, greedy).unwrap(), None);
    assert_eq!((&b.words, &b.first), (&stock.words, &stock.first));
    // Refused.
    assert!(matches!(
        probe.place("l_out-5", 1 << 20, 1),
        Err(Refused::Outside(..))
    ));
    assert!(matches!(
        probe.place("l_out-99", 0, 1),
        Err(Refused::NoPart(_))
    ));
    assert!(matches!(
        probe.place("new_state-0", 0, 1),
        Err(Refused::Unsupported(..))
    ));
    assert_eq!(
        again.plan(place, Change::Set(vec![1.]), 1),
        Err(Refused::Sage(Error::Edit))
    );
}

#[test]
#[ignore = "requires SAGE_TEST_MODEL"]
fn a_kept_state_is_the_state_that_would_have_been_read() {
    use sage::{
        debug::{Port, Refused, Reuse},
        Change,
    };
    let model = Model::load(&model_path(), 0).unwrap();
    // Small batches, so that a short text has several.
    let config = Config {
        batch: 8,
        micro_batch: 8,
        ..Config::default()
    };
    let text = model
        .tokenize(
            "One, two, three, four, five, six, seven, eight, nine, ten, eleven, twelve,",
            true,
            false,
        )
        .unwrap();
    assert!(text.len() > 20);
    let other = [&text[..18], &text[..3]].concat();
    let mut stock = Port::new(&model, config).unwrap();
    let texts = [&text[..], &text[..19], &other, &text[..2], &text, &other];
    let want: Vec<u64> = texts
        .iter()
        .map(|t| stock.checkpoint(t).unwrap().digest())
        .collect();
    let greedy = |s: &Session<'_>, _: &[i32]| Ok::<_, Refused>((s.greedy(false)?, false));
    let at = stock.checkpoint(&text).unwrap();
    let mut b = stock.branch(&at);
    stock.go(&mut b, 6, greedy).unwrap();
    let size = stock.spent().last;
    // Room for all, for about two, and for none.
    for (reuse, limit) in [
        (Reuse::Exact, usize::MAX),
        (Reuse::Aligned, usize::MAX),
        (Reuse::Aligned, size * 5 / 2),
        (Reuse::Exact, 0),
    ] {
        let mut port = Port::new(&model, config).unwrap();
        port.reuse(reuse, limit);
        for (t, want) in texts.iter().zip(&want) {
            let at = port.checkpoint(t).unwrap();
            assert_eq!((at.digest(), at.next()), (*want, t[t.len() - 1]));
            // What a changed branch does stays in that branch.
            let mut changed = port.branch(&at);
            let place = port.place("l_out-5", 0, 9).unwrap();
            changed.plan(place, Change::Set(vec![40.; 9]), 2).unwrap();
            port.go(&mut changed, 3, greedy).unwrap();
        }
        let at = port.checkpoint(&text).unwrap();
        let mut again = port.branch(&at);
        port.go(&mut again, 6, greedy).unwrap();
        assert_eq!((&again.words, &again.first), (&b.words, &b.first));
        assert_eq!(again.at().digest(), b.at().digest());
        let s = port.spent();
        match (reuse, limit) {
            (_, 0) => assert_eq!((s.exact, s.partly, s.kept), (0, 0, 0)),
            (Reuse::Exact, _) => assert_eq!((s.exact, s.partly), (3, 0)),
            (_, usize::MAX) => assert!(s.exact == 3 && s.partly >= 2 && s.evicted == 0),
            _ => assert!(s.evicted > 0 && s.bytes <= limit),
        }
        assert!(port.checkpoint(&[]).is_err());
    }
}
