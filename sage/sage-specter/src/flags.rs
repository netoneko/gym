//! Switches in the manner of an old JVM: `-XX:+ReviewStops -XX:ThoughtTokens=256 -Xss12288 model.gguf`.

#[derive(Clone, Debug, PartialEq)]
pub struct Flags {
    /// Hold the first stop after work, and go over the request once.
    pub review_stops: bool,
    /// One line for each guess on standard error.
    pub print_speculation: bool,
    /// Context in tokens: `-Xss`, since a conversation is a stack.
    pub context: u32,
    pub thought_tokens: usize,
    pub threads: i32,
    pub gpu_layers: i32,
    pub port: u16,
    pub model: String,
}

impl Default for Flags {
    fn default() -> Self {
        Self {
            review_stops: false,
            print_speculation: false,
            context: 12_288,
            thought_tokens: 256,
            threads: 4,
            gpu_layers: 99,
            port: 8091,
            model: String::new(),
        }
    }
}

/// # Errors
/// For an unknown switch, a value that is no number, or a missing model.
pub fn read(args: impl IntoIterator<Item = String>) -> Result<Flags, String> {
    let mut f = Flags::default();
    for arg in args {
        let bad = || format!("Unrecognized VM option '{arg}'");
        if let Some(option) = arg.strip_prefix("-XX:") {
            if let Some((name, value)) = option.split_once('=') {
                match name {
                    "ThoughtTokens" => f.thought_tokens = value.parse().map_err(|_| bad())?,
                    "Threads" => f.threads = value.parse().map_err(|_| bad())?,
                    "GpuLayers" => f.gpu_layers = value.parse().map_err(|_| bad())?,
                    "Port" => f.port = value.parse().map_err(|_| bad())?,
                    _ => return Err(bad()),
                }
            } else {
                let (on, name) = option
                    .strip_prefix('+')
                    .map(|n| (true, n))
                    .or_else(|| option.strip_prefix('-').map(|n| (false, n)))
                    .ok_or_else(bad)?;
                match name {
                    "ReviewStops" => f.review_stops = on,
                    "PrintSpeculation" => f.print_speculation = on,
                    _ => return Err(bad()),
                }
            }
        } else if let Some(size) = arg.strip_prefix("-Xss") {
            f.context = size.parse().map_err(|_| bad())?;
        } else if arg.starts_with('-') || !f.model.is_empty() {
            return Err(bad());
        } else {
            f.model = arg;
        }
    }
    if f.model.is_empty() {
        Err(
            "Usage: specter [-XX:+ReviewStops] [-XX:+PrintSpeculation] [-Xss12288] model.gguf"
                .into(),
        )
    } else {
        Ok(f)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reads_switches_and_refuses_unknown_ones() {
        let read = |s: &str| read(s.split(' ').map(String::from));
        let f = read("-XX:+ReviewStops -XX:ThoughtTokens=64 -Xss4096 m.gguf").unwrap();
        assert_eq!(
            (
                f.review_stops,
                f.print_speculation,
                f.thought_tokens,
                f.context,
                f.model.as_str()
            ),
            (true, false, 64, 4096, "m.gguf")
        );
        assert!(
            !read("-XX:+ReviewStops -XX:-ReviewStops m")
                .unwrap()
                .review_stops
        );
        for bad in [
            "-XX:+UseSpooks m",
            "-XX:Port=x m",
            "-Xmx1g m",
            "-Xss4096",
            "a b",
        ] {
            assert!(read(bad).is_err(), "{bad}");
        }
    }
}
