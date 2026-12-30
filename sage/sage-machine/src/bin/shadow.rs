#![forbid(unsafe_code)]
//! Shadow mode: recorded runs go past the machine, which only says what it would have held. It changes nothing.
//! Input lines, tab separated: `run NAME PARTS RIGHT`, `call KEY OK CHANGED NEW`, `add`, `update TASK STATUS`, `stop`. Numbers and 0/1.
//! A held call counts as a hit when the recorded run got nothing new from it, a held stop when the work was not right.

use sage_machine::{Limits, Machine, Outcome, Reason, Rules, Status, Step, Verdict};
use std::{collections::BTreeMap, io};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // In shadow the model cannot react, so every step is judged with fresh limits.
    let limits = Limits {
        in_a_row: 1,
        in_all: u16::MAX,
    };
    let mut table: BTreeMap<String, [u32; 2]> = BTreeMap::new();
    let (mut machine, mut right, mut runs) = (Machine::new(Rules::ALL, limits, false), false, 0);
    for line in io::stdin().lines() {
        let line = line?;
        let f: Vec<&str> = line.split('\t').collect();
        let n = |i: usize| {
            f.get(i)
                .ok_or("short line")?
                .parse::<u64>()
                .map_err(|e| e.to_string())
        };
        let (step, hit) = match f[0] {
            "run" => {
                machine = Machine::new(Rules::ALL, limits, n(2)? > 1);
                right = n(3)? == 1;
                runs += 1;
                continue;
            }
            "call" => (Step::Call { key: n(1)? }, n(4)? == 0),
            "add" => (Step::AddTask, false),
            "update" => {
                let status = [Status::Open, Status::Done, Status::Blocked][usize::try_from(n(2)?)?];
                (
                    Step::Update {
                        task: usize::try_from(n(1)?)?,
                        status,
                    },
                    !right,
                )
            }
            "stop" => (Step::Stop, !right),
            other => return Err(format!("unknown line {other}").into()),
        };
        let mut verdict = machine.judge(step);
        if let Verdict::Rewind(reason) = verdict {
            let name = match reason {
                Reason::OpenTasks(_) => "OpenTasks".into(),
                r => format!("{r:?}"),
            };
            table.entry(name).or_default()[usize::from(!hit)] += 1;
            verdict = machine.judge(step);
        } else {
            let kind = f[0];
            table.entry(format!("({kind} let through)")).or_default()[usize::from(!hit)] += 1;
        }
        assert_eq!(verdict, Verdict::Commit);
        if f[0] == "call" {
            machine.observe(Outcome {
                ok: n(2)? == 1,
                changed: n(3)? == 1,
            });
        }
    }
    println!("{runs} runs\n{:24}{:>8}{:>8}", "", "bad", "fine");
    for (name, [bad, fine]) in table {
        println!("{name:24}{bad:8}{fine:8}");
    }
    Ok(())
}
