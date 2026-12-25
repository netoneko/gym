mod inference_workload;

use anyhow::{Result, ensure};
use cera::{
    BackendPreference, CeraEngine, EngineConfig,
    backend::threadpool::RowPool,
    kv_cache::{InferenceState, KvCacheConfig, KvCompression},
};
use inference_workload::{CONTEXT, Engine};
use std::{env, time::Instant};

struct Cera {
    engine: CeraEngine,
    state: InferenceState,
    logits: Vec<f32>,
    pos: usize,
}

impl Engine for Cera {
    fn reset(&mut self) {
        self.state.clear_for_reuse();
        self.pos = 0;
    }

    fn tokenize(&self, text: &str) -> Result<Vec<u32>> {
        Ok(self.engine.tokenizer().encode_special(text, true))
    }

    fn text(&self, tokens: &[u32]) -> Result<String> {
        Ok(self.engine.tokenizer().decode(tokens))
    }

    fn forward(&mut self, tokens: &[u32]) -> Result<&[f32]> {
        let model = self.engine.model();
        ensure!(
            self.pos + tokens.len() <= CONTEXT
                && tokens
                    .iter()
                    .all(|&token| (token as usize) < model.config().vocab_size),
            "token or position out of range"
        );
        self.logits = if tokens.len() == 1 {
            model.forward(tokens, self.pos, &mut self.state)
        } else {
            model.forward_prefill(tokens, self.pos, &mut self.state)
        };
        if let Some(error) = model.take_decode_error() {
            return Err(error.into());
        }
        self.pos += tokens.len();
        Ok(&self.logits)
    }
}

fn main() -> Result<()> {
    let args = env::args().skip(1).collect::<Vec<_>>();
    ensure!(
        (2..=3).contains(&args.len()),
        "usage: gym-cera MODEL THREADS [PROMPTS]"
    );
    let threads = inference_workload::thread_count(&args[1])?;

    let start = Instant::now();
    let engine = CeraEngine::from_path(
        &args[0],
        EngineConfig {
            context_size: CONTEXT,
            backend: BackendPreference::Cpu,
            ..EngineConfig::default()
        },
    )?;
    let load_s = start.elapsed().as_secs_f64();
    let start = Instant::now();
    engine.configure_cache(KvCacheConfig {
        max_warm_entries: 0,
        max_warm_bytes: 0,
        max_warm_anchors: 0,
        ..KvCacheConfig::default()
    });
    let mut config = engine.model().config().clone();
    config.max_seq_len = CONTEXT;
    let state = InferenceState::from_config_with_compression(&config, &KvCompression::F16)?;
    let mut engine = Cera {
        engine,
        state,
        logits: Vec::new(),
        pos: 0,
    };
    let context_s = start.elapsed().as_secs_f64();
    let prefill = RowPool::prefill().num_threads();
    let decode = RowPool::decode().num_threads();
    ensure!(
        prefill == threads && decode == threads,
        "Cera requested {threads} threads but got prefill {prefill}, decode {decode}"
    );
    eprintln!(
        "Cera {}/{} threads, CPU tier {:?}",
        prefill,
        decode,
        cera::cpu_tier()
    );
    inference_workload::workload(
        &mut engine,
        "cera",
        threads,
        load_s,
        context_s,
        args.get(2).map(String::as_str),
    )
}
