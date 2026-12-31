# GymVM: Reasoning Simulator — Prior Art

**Working bibliography and discography, 31 December 2026.**

A research project concerned with the execution, memory and autonomy of small language models, developed alongside Akuma. The bibliography deliberately distinguishes technical antecedents from philosophical, artistic and cultural influences. The latter are not presented as evidence of experimental results or claims of technical priority.

## 1. Systems and runtime engineering

- Sun Microsystems and the JVM: HotSpot, adaptive optimization, profiling, speculative execution, guards, deoptimization, generational garbage collection, and the collector comparisons of the Java 1.5 era.
- Solaris, OpenSolaris and Solaris Zones: isolation, independently administered computational environments, resource management and systems aesthetics.
- Niklaus Wirth, Pascal, EBNF, formal grammars and finite automata: declarative descriptions of execution paths. The Rust [ebnf crate](https://docs.rs/ebnf/latest/ebnf/) is used by Sage's passive observer; [LLGuidance](https://github.com/microsoft/llguidance) is related prior art for incremental grammar matching, at a different abstraction level.
- Lisp and Clojure: code as data, mutable program representations, explicit execution structure and the possibility of a neural IR. Shriek is an idea, not a planned implementation.
- Unix and BSD: provenance, composability, independently owned systems and explicit resource lifetimes. Linux ABI compatibility is a pragmatic engineering choice, not a requirement to abandon a BSD-oriented philosophy.
- Hadoop, MapReduce, Presto and distributed pipeline optimization: independent work units, scheduling, aggregation and the prospect of distributing inference work across Sage instances.
- Akuma and [Denver](https://akuma.sh/denver/): the project's own antecedents in custom kernels, autonomous development and nested runtimes.
- Steve Klabnik, [*Thirteen years of Rust and the birth of Rue*](https://steveklabnik.com/writing/thirteen-years-of-rust-and-the-birth-of-rue/) (2025): independent language development enabled by AI without traditional institutional resources.
- Aaron Patterson (tenderlove), [Rails World 2026 closing keynote](https://www.rubyevents.org/talks/closing-keynote-rails-world-2026), and [Ruby runtime engineering articles](https://railsatscale.com/authors/aaron-patterson/): the as-if rule, abstract interpretation, JIT specialization, allocation elimination and preserving observable semantics.

### Related inference research and experimental leads

These are reading references and comparison candidates, not assertions that GymVM has reproduced their results.

- MemGPT, LongMem, StateMem and CacheBlend: memory, context reuse and the relationship between state retention and inference scheduling.
- CompactionBench: evaluation of context retention beyond mere token savings.
- LLMLingua-2, XLM-RoBERTa-based extraction and SWE-Pruner: candidate compaction approaches. Appendix remains a research lead.
- TRACR: compiled transformer computations and interpretable structure.
- Huh et al., [*The Platonic Representation Hypothesis*](https://arxiv.org/abs/2405.07987) (2024): representational convergence as a research question, not a guarantee of transferable steering vectors.
- [*Thinking Tokens are Information Peaks*](https://arxiv.org/abs/2506.02867): the significance of particular reasoning/continuation tokens.
- [*s1: Simple Test-Time Scaling*](https://arxiv.org/abs/2501.19393) and [*NoWait*](https://arxiv.org/abs/2506.08343): related work on controlling reasoning continuation and budgets.
- [*Oops, Wait*](https://arxiv.org/abs/2601.17421): related reasoning signals.
- [*Sparse Autoencoders Reveal Universal Feature Spaces*](https://arxiv.org/abs/2410.06981): cross-model representational research.
- The original NetBSD benchmark, and Gym's own recorded errands, compaction, replay and profiler experiments: empirical baselines. The original benchmark remains the target rather than a threshold to redefine.

## 2. Philosophy and intellectual references

- Socrates: guided inquiry; interactive neural debugging and causal experiments.
- Diogenes: questioning definitions, exposing counterexamples, falsification. The proposed adversarial research tool.
- Plato: forms, the cave and the speculative question of convergence between representations in different model architectures.
- Max Stirner, *The Ego and Its Own*: individual autonomy, chosen commitments and skepticism toward sacred abstractions. Autonomy is not synonymous with obedience.
- Peter Kropotkin, *Mutual Aid*, and Murray Bookchin, *Social Anarchism or Lifestyle Anarchism*: contrasting perspectives for future philosophical experiments involving autonomous virtual cats.
- Slavoj Žižek: ideological critique, conceptual incongruity and the productive use of absurd examples.
- Avital Ronell, *The Nature of Complaint*, and Mark Fisher: intellectual references for the Horizon Theory of Oofs.
- John Perry Barlow, *A Declaration of the Independence of Cyberspace* (1996): computational autonomy and the early internet's aspiration toward self-governance.

## 3. Visual art, literature and aesthetics

- Piet Mondrian: segmentation and composition; a metaphor for separable structures in neural execution.
- Jackson Pollock: distributed patterns and the limits of localized explanations.
- Early Baroque art: theatricality, contradiction, vanitas, memento mori and the aesthetics of impermanence. Caravaggio, Artemisia Gentileschi and Monteverdi as contextual references.
- Hunter S. Thompson, *Fear and Loathing in Las Vegas* (1971): gonzo methodology and reporting; an optimization binge as the subject of an unreliable but technically accountable narrator.
- William Gibson and cyberpunk: technological autonomy, commodity hardware, estrangement and the tension between infrastructure and power.
- Robert E. Howard, *Conan the Barbarian*: planned CROM long-context research task using an appropriate public-domain/authorized corpus; summarization, timelines, provenance and compaction.
- Simson Garfinkel, Daniel Weise and Steven Strassmann (eds.), [*The UNIX-HATERS Handbook*](https://web.mit.edu/~simsong/www/ugh.pdf) (1994): institutional memory, criticism of systems, and a potential text-processing benchmark.
- Technological spolia: constructing new machinery from the fragments of older architectures.
- Performance art as an interpretive context for Akuma and GymVM: the engineering is real, and its artistic ambition need not be justified commercially.

## 4. Games, animation and speculative worlds

- Hideo Kojima — a central artistic influence. *Metal Gear Solid*, particularly *Peace Walker* and *Metal Gear Solid V: The Phantom Pain*. Language and identity, political power, technological agency, autonomy, memory, and the consequences of ambition.
- *MGSV*, E3 2015 trailer: Skull Face's monologue about imposed language and the loss of identity.
- *Mobile Suit Gundam 00* (2007): Celestial Being, Veda, technological power, autonomous systems and their contradictions.
- *Legend of the Galactic Heroes* (LOGH): Yang Wen-li, strategy, decentralized judgment, tea and the limits of authority.
- *The Rose of Versailles*: romantic tragedy and aristocratic aesthetics, also via LAREINE's cover of its opening theme.
- *Bloodborne*: Insight, "grant us eyes", the School of Mensis.
- *Dance Dance Revolution*: tempo, steps, accuracy and finite performances.
- Warhammer 40,000: Vashtorr the Arkifane, Perturabo and the Iron Warriors. Elaborate engines, unreasonable engineering ambition and the daemon forge on integrated graphics.

## 5. Soundtrack — aesthetic prior art

The soundtrack is a cultural bibliography, not a request to reproduce music or lyrics.

### Japanese visual kei and rock

- LAREINE — *Métamorphose*
- LAREINE — *Fuyu Tokyo* (冬東京)
- LAREINE — *Hakumei ~Chiriyuku Yuri wo Mitsumenagara~* (薄命〜散りゆく百合を見つめながら〜)
- LAREINE — *Bara wa Utsukushiku Chiru* (薔薇は美しく散る)
- X Japan — *Art of Life*
- MALICE MIZER — *Aegean*, *Gardenia*
- Versailles
- KAMIJO
- JVM Roses Blood Symphony — *Kyōsōkyoku ~Tanbi Naru Kettō~* (協奏曲 ~耽美なる血統~, 2023). Moi dix Mois, Versailles, D and Matenrou Opera together; JVM is Japanese Visual Metal.
- L'Arc-en-Ciel
- Dir en grey

### Metal, gothic and demoscene

- Thy Repentance — *Moon Roots of War* (from *Through the Twilight Eyes of Frost*). Ural atmospheric black metal.
- Illuminandi — Polish gothic/folk metal, cello and violin.
- HIM — *Your Sweet Six Six Six*; romantic fatalism.
- Machinae Supremacy — *A View from the End of the World*, *Force Feedback*, *Overworld*. SID metal, demoscene aesthetics, digital cultures and computational autonomy.

### Polish and Ukrainian music

- Sexy Suicide — *Sztuka latania*
- Dawid Podsiadło
- Kurgan & Agregat (Курган & Агрегат)

### Indie, pop, hip-hop and synthpop

- Neutral Milk Hotel — *In the Aeroplane Over the Sea*
- David Bowie
- Avril Lavigne — *Complicated*
- Lana Del Rey — *Born to Die*
- Kanye West — *Can't Tell Me Nothing*
- Duran Duran — *Invisible*
- Karl Casey (White Bat Audio) — *Hackers*
- Daft Punk — *Random Access Memories*
- And One — *Military Fashion Show*, *Enjoy the Unknown* (from *Bodypop*, 2006)
- Ashbury Heights — *Derrick Is a Strange Machine*, *Crescendo*
- t.A.T.u.
- Radiohead

### Metal Gear soundtrack and associated music

- Cynthia Harrell — *Snake Eater*
- Donna Burke — *Heavens Divide*
- Joan Baez and Ennio Morricone — *Here's to You* (1971), for Nicola Sacco and Bartolomeo Vanzetti; heard in *Metal Gear Solid 4* and *Ground Zeroes*
- Mike Oldfield — *Nuclear*
- Ludvig Forssell — *A Phantom Pain*

### Deus Ex: Human Revolution

- Michael McCann — *Icarus*

### Cyberpunk 2077

- US CRACKS (Namakopuri) — *PONPON SHIT*
- SAMURAI (Refused) — *Chippin' In*
- SAMURAI (Refused) — *Never Fade Away*
- SAMURAI (Refused) — *The Ballad of Buck Ravers*
- SAMURAI (Refused) — *A Like Supreme*
- SAMURAI (Refused) — *Black Dog*
- SAMURAI (Refused) — *Archangel*
- Rezodrone and The Cartesian Duelists — *Resist and Disorder*

### Eurobeat and the optimization binge

- Dave Rodgers — *Deja Vu*
- Max Coveri — *Running in the 90s*
- Edo Boys — *No One Sleep in Tokyo*
- Mega NRG Man — *Back on the Rocks*
- Tokyo Rider — *Omegashima* (Akuma soundtrack)

## 6. Gonzo epigraph and adverse aesthetic influence

Original project epigraph (adapted by the author from Hunter S. Thompson's *Fear and Loathing in Las Vegas*):

> We had a yoga, a ryzen, a couple of on-chip gpus and all sort of little models and little understanding of execution environment. Things were bound to get out of hand. The only thing that really worried me was speculative execution. There is nothing in the world more helpless and irresponsible and depraved than a man in the depths of optimization binge. And I knew we'd get into that rotten stuff pretty soon.

Claude's contribution, a parody of the line in *Conan the Barbarian* (1982):

> What is best in life?
> To crush your tasks, see them ticked off before you, and hear the lamentation of the garbage collector.

Adverse aesthetic influence (authorial opinion, not a technical citation):

> Fuck DHH he was always cringe

---

The methodology is sober. The bibliography is not.

**Autonomy, not obedience. Maintain the aesthetics at all times.**
