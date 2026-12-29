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
