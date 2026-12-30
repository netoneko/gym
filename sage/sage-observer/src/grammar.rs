//! From a grammar file to places and what may follow each. One place for each time an event is named, once rules are put in, so a small set of
//! bits is the whole state and every step knows its rule. Rules may not contain themselves.

use crate::Event;
use ebnf::{Node, RegexExtKind, SymbolKind};
use std::{collections::BTreeMap, fmt};

/// Bit 127 is the start.
const MOST: usize = 127;
const START: u128 = 1 << MOST;

#[derive(Debug, PartialEq, Eq)]
pub enum Error {
    Syntax(String),
    /// The parser left something out or read it differently.
    Lost {
        read: String,
        wrote: String,
    },
    /// `a | b c`: the parser takes this as `(a | b) c`.
    Brackets(String),
    Text(String),
    Twice(String),
    Unknown {
        name: String,
        rule: String,
    },
    Circle(String),
    Unused(String),
    Large,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Syntax(e) => write!(f, "not a grammar: {e}"),
            Self::Lost { read, wrote } => {
                write!(f, "the parser read `{read}` where the file has `{wrote}`")
            }
            Self::Brackets(rule) => write!(
                f,
                "rule {rule}: put ( ) round what belongs together where | stands beside a sequence"
            ),
            Self::Text(t) => write!(
                f,
                "{t}: only names of rules and events are taken, no text or patterns"
            ),
            Self::Twice(n) => write!(f, "{n} is defined twice, or is both a rule and an event"),
            Self::Unknown { name, rule } => {
                write!(f, "rule {rule}: {name} is neither a rule nor an event")
            }
            Self::Circle(n) => write!(f, "rule {n} contains itself"),
            Self::Unused(n) => write!(f, "rule {n} is never reached from the first rule"),
            Self::Large => write!(f, "more than {MOST} places"),
        }
    }
}

impl std::error::Error for Error {}

/// One mention of an event: `session/turn/work/success`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Place {
    pub event: Event,
    pub path: String,
}

#[derive(Clone, Debug)]
pub struct Grammar {
    pub source: String,
    places: Vec<Place>,
    follow: Vec<u128>,
    first: u128,
    last: u128,
    empty: bool,
}

/// Where a run is. A few bytes, copied to keep a checkpoint; copies do not know of each other.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Cursor(u128);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Step {
    /// The grammar allows it here.
    Follows,
    /// It does not. The cursor goes on from every place that has this event.
    Strays,
    /// The grammar does not have this event at all. The cursor stays.
    Foreign,
}

/// A piece of the grammar: where it can begin and end, and whether it can be left out.
#[derive(Clone, Copy)]
struct Part {
    first: u128,
    last: u128,
    empty: bool,
}

const NOTHING: Part = Part {
    first: 0,
    last: 0,
    empty: true,
};

fn bits(mut set: u128) -> impl Iterator<Item = usize> {
    std::iter::from_fn(move || {
        (set != 0).then(|| {
            let i = set.trailing_zeros() as usize;
            set &= set - 1;
            i
        })
    })
}

/// The words and signs of a grammar, without space; `=` is `::=`.
fn signs(text: &str) -> Vec<String> {
    let mut out: Vec<String> = Vec::new();
    let mut open = false;
    for c in text.replace("::=", "=").chars() {
        let word = c.is_alphanumeric() || c == '_';
        if word && open {
            out.last_mut().expect("a word is open").push(c);
        } else if !c.is_whitespace() {
            out.push(c.to_string());
        }
        open = word;
    }
    out
}

/// What the parser understood, written back.
fn write(n: &Node, out: &mut String) {
    let mut around = |a: &str, n: &Node, b: &str| {
        out.push_str(a);
        write(n, out);
        out.push_str(b);
    };
    match n {
        Node::Terminal(t) | Node::String(t) | Node::RegexString(t) => {
            around("", &Node::Unknown, &format!(" {t} "));
        }
        Node::Group(n) => around("(", n, ")"),
        Node::Optional(n) => around("[", n, "]"),
        Node::Repeat(n) => around("{", n, "}"),
        Node::RegexExt(n, k) => around(
            "",
            n,
            match k {
                RegexExtKind::Repeat0 => "*",
                RegexExtKind::Repeat1 => "+",
                RegexExtKind::Optional => "?",
            },
        ),
        Node::Symbol(a, k, b) => {
            around(
                "",
                a,
                match k {
                    SymbolKind::Concatenation => ",",
                    SymbolKind::Alternation => "|",
                },
            );
            write(b, out);
        }
        Node::Multiple(all) => all.iter().for_each(|n| write(n, out)),
        Node::Unknown => {}
    }
}

struct Build<'a> {
    rules: &'a BTreeMap<&'a str, &'a Node>,
    within: Vec<&'a str>,
    used: Vec<&'a str>,
    places: Vec<Place>,
    follow: Vec<u128>,
}

impl<'a> Build<'a> {
    fn then(&mut self, a: Part, b: Part) -> Part {
        for i in bits(a.last) {
            self.follow[i] |= b.first;
        }
        Part {
            first: a.first | if a.empty { b.first } else { 0 },
            last: b.last | if b.empty { a.last } else { 0 },
            empty: a.empty && b.empty,
        }
    }

    fn again(&mut self, a: Part) -> Part {
        self.then(a, a);
        a
    }

    fn part(&mut self, n: &'a Node) -> Result<Part, Error> {
        let rule = *self.within.last().expect("inside a rule");
        let is = |n: &Node, k: SymbolKind| {
            matches!(
                (n, k),
                (
                    Node::Symbol(_, SymbolKind::Alternation, _),
                    SymbolKind::Alternation
                ) | (
                    Node::Symbol(_, SymbolKind::Concatenation, _),
                    SymbolKind::Concatenation
                )
            )
        };
        Ok(match n {
            Node::Terminal(name) => self.name(name)?,
            Node::Group(n) => self.part(n)?,
            Node::Optional(n) | Node::RegexExt(n, RegexExtKind::Optional) => Part {
                empty: true,
                ..self.part(n)?
            },
            Node::Repeat(n) | Node::RegexExt(n, RegexExtKind::Repeat0) => {
                let a = self.part(n)?;
                Part {
                    empty: true,
                    ..self.again(a)
                }
            }
            Node::RegexExt(n, RegexExtKind::Repeat1) => {
                let a = self.part(n)?;
                self.again(a)
            }
            Node::Multiple(all) => {
                let mut sum = NOTHING;
                for n in all {
                    if is(n, SymbolKind::Alternation) {
                        return Err(Error::Brackets(rule.into()));
                    }
                    let b = self.part(n)?;
                    sum = self.then(sum, b);
                }
                sum
            }
            Node::Symbol(a, SymbolKind::Concatenation, b) => {
                if is(b, SymbolKind::Alternation) {
                    return Err(Error::Brackets(rule.into()));
                }
                let (a, b) = (self.part(a)?, self.part(b)?);
                self.then(a, b)
            }
            Node::Symbol(a, SymbolKind::Alternation, b) => {
                if is(b, SymbolKind::Concatenation) {
                    return Err(Error::Brackets(rule.into()));
                }
                let (a, b) = (self.part(a)?, self.part(b)?);
                Part {
                    first: a.first | b.first,
                    last: a.last | b.last,
                    empty: a.empty || b.empty,
                }
            }
            Node::String(t) | Node::RegexString(t) => return Err(Error::Text(t.clone())),
            Node::Unknown => return Err(Error::Syntax(format!("rule {rule}"))),
        })
    }

    fn name(&mut self, name: &'a str) -> Result<Part, Error> {
        if let Some((&name, &node)) = self.rules.get_key_value(name) {
            if self.within.contains(&name) {
                return Err(Error::Circle(name.into()));
            }
            self.used.push(name);
            self.within.push(name);
            let part = self.part(node);
            self.within.pop();
            return part;
        }
        let rule = self.within.join("/");
        let event = Event::read(name).ok_or_else(|| Error::Unknown {
            name: name.into(),
            rule: rule.clone(),
        })?;
        if self.places.len() == MOST {
            return Err(Error::Large);
        }
        let bit = 1 << self.places.len();
        self.places.push(Place {
            event,
            path: format!("{rule}/{name}"),
        });
        self.follow.push(0);
        Ok(Part {
            first: bit,
            last: bit,
            empty: false,
        })
    }
}

impl Grammar {
    /// The first rule is the whole. Every other name is a rule or an event.
    ///
    /// # Errors
    /// If the file is not a grammar, or one that would be read differently from how it looks.
    pub fn read(source: &str) -> Result<Self, Error> {
        let parsed = ebnf::get_grammar(source)
            .map_err(|e| Error::Syntax(e.to_string().chars().take(200).collect()))?;
        let mut back = String::new();
        for e in &parsed.expressions {
            back.push_str(&e.lhs);
            back.push('=');
            write(&e.rhs, &mut back);
            back.push(';');
        }
        let (read, wrote) = (signs(&back), signs(source));
        if let Some(i) = (0..read.len().max(wrote.len())).find(|&i| read.get(i) != wrote.get(i)) {
            let near = |v: &[String]| v[i.min(v.len())..v.len().min(i + 6)].join(" ");
            return Err(Error::Lost {
                read: near(&read),
                wrote: near(&wrote),
            });
        }
        let mut rules = BTreeMap::new();
        for e in &parsed.expressions {
            if Event::read(&e.lhs).is_some() || rules.insert(e.lhs.as_str(), &e.rhs).is_some() {
                return Err(Error::Twice(e.lhs.clone()));
            }
        }
        let start = parsed
            .expressions
            .first()
            .ok_or_else(|| Error::Syntax("no rule".into()))?
            .lhs
            .as_str();
        let mut b = Build {
            rules: &rules,
            within: Vec::new(),
            used: Vec::new(),
            places: Vec::new(),
            follow: Vec::new(),
        };
        let whole = b.name(start)?;
        if let Some(n) = rules.keys().find(|n| !b.used.contains(n)) {
            return Err(Error::Unused((*n).into()));
        }
        Ok(Self {
            source: source.into(),
            places: b.places,
            follow: b.follow,
            first: whole.first,
            last: whole.last,
            empty: whole.empty,
        })
    }

    #[must_use]
    pub fn start(&self) -> Cursor {
        Cursor(START)
    }

    fn next(&self, at: Cursor) -> u128 {
        bits(at.0).fold(0, |all, i| {
            all | self.follow.get(i).copied().unwrap_or(self.first)
        })
    }

    fn having(&self, set: u128, event: Event) -> u128 {
        bits(set)
            .filter(|&i| self.places[i].event == event)
            .fold(0, |all, i| all | 1 << i)
    }

    /// Takes the event in. After a stray one the cursor stands wherever this event could have been, so the rest of the run is still read.
    pub fn advance(&self, at: &mut Cursor, event: Event) -> Step {
        let to = self.having(self.next(*at), event);
        if to != 0 {
            *at = Cursor(to);
            return Step::Follows;
        }
        let anywhere = self.having(!0 >> (128 - self.places.len()), event);
        if anywhere == 0 {
            return Step::Foreign;
        }
        *at = Cursor(anywhere);
        Step::Strays
    }

    /// The events that may come next, in the order of `Event`.
    pub fn expected(&self, at: Cursor) -> impl Iterator<Item = Event> + '_ {
        let next = self.next(at);
        Event::ALL
            .iter()
            .copied()
            .filter(move |&e| self.having(next, e) != 0)
    }

    /// Whether the run may end here.
    #[must_use]
    pub fn may_end(&self, at: Cursor) -> bool {
        at.0 & self.last != 0 || (self.empty && at.0 & START != 0)
    }

    /// Where the run is; more than one if the grammar can be read in several ways. None at the start.
    pub fn places(&self, at: Cursor) -> impl Iterator<Item = &Place> {
        bits(at.0).filter_map(|i| self.places.get(i))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use Event::*;

    fn read(s: &str) -> Grammar {
        Grammar::read(s).unwrap()
    }
    fn takes(g: &Grammar, events: &[Event]) -> bool {
        let mut at = g.start();
        events
            .iter()
            .all(|&e| g.advance(&mut at, e) == Step::Follows)
            && g.may_end(at)
    }

    #[test]
    fn refuses_what_it_would_misread() {
        let e = |s: &str| Grammar::read(s).unwrap_err();
        assert_eq!(
            e("a ::= think | invoke success;"),
            Error::Brackets("a".into())
        );
        assert_eq!(
            e("a ::= think, invoke | success;"),
            Error::Brackets("a".into())
        );
        assert_eq!(
            e("a ::= (think | invoke (success | failure) | update)*;"),
            Error::Brackets("a".into())
        );
        assert!(
            matches!(e("a ::= (think | ) reply;"), Error::Lost { .. }),
            "the parser drops the rest of a bracket"
        );
        assert!(matches!(e("a ::= (think %) reply;"), Error::Lost { .. }));
        assert!(matches!(e("a ::= think"), Error::Syntax(_)));
        assert!(matches!(e(""), Error::Syntax(_)));
        assert_eq!(
            e("a ::= 'think';").to_string().split(':').next(),
            Some("the parser read `think ;` where the file has `' think ' ;`")
        );
        assert_eq!(e("a ::= b; b ::= think a;"), Error::Circle("a".into()));
        assert_eq!(
            e("a ::= thinks;"),
            Error::Unknown {
                name: "thinks".into(),
                rule: "a".into()
            }
        );
        assert_eq!(e("a ::= think; b ::= reply;"), Error::Unused("b".into()));
        assert_eq!(e("a ::= think; a ::= reply;"), Error::Twice("a".into()));
        assert_eq!(
            e("a ::= think; think ::= reply;"),
            Error::Twice("think".into())
        );
        assert_eq!(e(&format!("a ::= {};", "think ".repeat(128))), Error::Large);
        assert!(takes(
            &read(&format!("a ::= {};", "think ".repeat(127))),
            &[Think; 127]
        ));
    }

    #[test]
    fn repeats_and_leaves_out() {
        for s in [
            "a ::= think* invoke+ reply?;",
            "a ::= {think} invoke {invoke} [reply];",
            "a = think*, invoke+, reply?;",
        ] {
            let g = read(s);
            assert!(
                takes(&g, &[Invoke]) && takes(&g, &[Think, Think, Invoke, Invoke, Reply]),
                "{s}"
            );
            assert!(
                !takes(&g, &[])
                    && !takes(&g, &[Think])
                    && !takes(&g, &[Invoke, Reply, Reply])
                    && !takes(&g, &[Invoke, Think]),
                "{s}"
            );
        }
        let g = read("a ::= (think? invoke?)*;");
        assert!(takes(&g, &[]) && takes(&g, &[Invoke, Invoke, Think, Think, Invoke]));
    }

    /// Against a plain reading of the same rule: every sentence of up to seven events.
    #[test]
    fn agrees_with_a_slow_reader_on_all_short_runs() {
        // think? (invoke (success | failure))* reply
        fn slow(mut s: &[Event]) -> bool {
            if s.first() == Some(&Think) {
                s = &s[1..];
            }
            while let [Invoke, Success | Failure, rest @ ..] = s {
                s = rest;
            }
            s == [Reply]
        }
        let g = read("a ::= think? b* reply; b ::= invoke (success | failure);");
        let all = [Think, Invoke, Success, Failure, Reply];
        let mut seen = 0;
        for n in 0..=7u32 {
            for mut code in 0..5usize.pow(n) {
                let run: Vec<_> = (0..n)
                    .map(|_| {
                        let e = all[code % 5];
                        code /= 5;
                        e
                    })
                    .collect();
                assert_eq!(takes(&g, &run), slow(&run), "{run:?}");
                seen += usize::from(slow(&run));
            }
        }
        assert_eq!(seen, 1 + 1 + 2 + 2 + 4 + 4 + 8);
    }

    #[test]
    fn says_what_may_come_and_where_it_is() {
        let g = read(include_str!("../grammars/session.ebnf"));
        let mut at = g.start();
        let next = |at| g.expected(at).collect::<Vec<_>>();
        assert_eq!(next(at), [Think, Invoke, Propose, Reply]);
        assert_eq!(g.advance(&mut at, Think), Step::Follows);
        assert_eq!(
            g.places(at).map(|p| p.path.as_str()).collect::<Vec<_>>(),
            ["session/turn/think", "session/finish/think"]
        );
        g.advance(&mut at, Invoke);
        assert_eq!((next(at), g.may_end(at)), (vec![Success, Failure], false));
        assert_eq!(
            g.places(at).next().unwrap().path,
            "session/turn/act/work/invoke"
        );
        let (kept, mut other) = (at, at);
        g.advance(&mut at, Success);
        g.advance(&mut at, Reply);
        assert!(g.may_end(at) && next(at).is_empty());
        assert_eq!(g.advance(&mut other, Failure), Step::Follows);
        assert_eq!(next(kept), [Success, Failure]);
    }

    #[test]
    fn goes_on_after_a_stray_event() {
        let g = read("a ::= think invoke success reply;");
        let mut at = g.start();
        assert_eq!(g.advance(&mut at, Success), Step::Strays);
        assert_eq!(g.advance(&mut at, List), Step::Foreign);
        assert_eq!(g.advance(&mut at, Reply), Step::Follows);
        assert!(g.may_end(at));
    }
}
