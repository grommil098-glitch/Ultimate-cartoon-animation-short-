# V13 Content Categories and Storytelling Modes

This file is the authoritative catalogue for the ULTIMATE CARTOON SHORTS ENGINE V13. The agent workflow (Stage 0) selects a category then a suitable mode from this file. The code source of truth is `engine/categories.py` — keep this file in sync with it.

## The 21 categories

| # | id | Name | Story structure | Suitable modes | Factual? |
|---|---|---|---|---|---|
| 1 | ancient-civilizations | Ancient Civilizations | Event → Background → Conflict → Turning Point → Consequence | Mini Documentary, Historical Adventure, Timeline Story, Versus Comparison, Myth vs Fact, Top 5 Countdown | yes |
| 2 | hidden-philippine-history | Hidden Philippine History | Event → Background → Conflict → Turning Point → Consequence | Mini Documentary, Historical Adventure, Timeline Story, Myth vs Fact, Mystery Reveal | yes |
| 3 | space-discoveries | Space Discoveries | Question → Explanation → Demonstration → Discovery | Mini Documentary, How It Works, Mystery Reveal, Versus Comparison, Myth vs Fact, Top 5 Countdown | yes |
| 4 | dinosaurs-prehistory | Dinosaurs and Prehistory | Question → Explanation → Demonstration → Discovery | Mini Documentary, Top 5 Countdown, Mystery Reveal, Versus Comparison, Myth vs Fact | yes |
| 5 | technology-ai | Technology and Artificial Intelligence | Question → Explanation → Demonstration → Discovery | How It Works, Funny Explainer, Versus Comparison, Mini Documentary | yes |
| 6 | sports-history | Sports Stories and History | Origin → Development → Important Moments → Influence | Timeline Story, Mini Documentary, Versus Comparison, Top 5 Countdown, Historical Adventure | yes |
| 7 | inventions-that-changed-the-world | Inventions That Changed the World | Problem → Inventor → Idea → How It Works → Impact | How It Works, Mini Documentary, Funny Explainer, Timeline Story, Versus Comparison | yes |
| 8 | food-origins | Food Origins | Question → Origin → Adaptation → Impact | Mini Documentary, How It Works, Funny Explainer, Timeline Story, Myth vs Fact | yes |
| 9 | company-origin-stories | Company Origin Stories | Beginning → Problem → Early Idea → Growth → Impact | Mini Documentary, Funny Explainer, Historical Adventure, Timeline Story | yes |
| 10 | weird-history | Weird History | Event → Background → Twist → Consequence | Mystery Reveal, Myth vs Fact, Mini Documentary, Top 5 Countdown | yes |
| 11 | human-body-biology | Human Body and Biology | Question → Explanation → Demonstration → Discovery | How It Works, Funny Explainer, Mini Documentary, Survival Scenario | yes |
| 12 | animals-wildlife | Animals and Wildlife | Question → Explanation → Demonstration → Discovery | Funny Explainer, Mystery Reveal, Top 5 Countdown, Survival Scenario, Mini Documentary | yes |
| 13 | oceans-underwater | Oceans and Underwater Discoveries | Question → Evidence → Investigation → What Is Known → Remaining Uncertainty | Mystery Reveal, Mini Documentary, Survival Scenario, Versus Comparison | yes |
| 14 | natural-disasters-earth-science | Natural Disasters and Earth Science | Question → Cause → Demonstration → What Is Known | How It Works, Mystery Reveal, Survival Scenario, Mini Documentary, Top 5 Countdown | yes |
| 15 | famous-explorers-adventures | Famous Explorers and Adventures | Origin → Adventure → Discovery → Consequence | Historical Adventure, Timeline Story, Mini Documentary | yes |
| 16 | transportation-history | Transportation History | Origin → Development → Important Moments → Influence | Timeline Story, How It Works, Mini Documentary, Versus Comparison | yes |
| 17 | architecture-engineering | Architecture and Engineering | Problem → Designer → Idea → How It Works → Impact | How It Works, Mini Documentary, Timeline Story | yes |
| 18 | video-game-history | Video Game History | Origin → Development → Important Moments → Influence | Timeline Story, Mini Documentary, Funny Explainer, Versus Comparison, Myth vs Fact | yes |
| 19 | mysteries-archaeological | Mysteries and Archaeological Discoveries | Question → Evidence → Investigation → What Is Known → Remaining Uncertainty | Mystery Reveal, Mini Documentary, Myth vs Fact, Top 5 Countdown | yes |
| 20 | everyday-science | Everyday Science | Question → Explanation → Demonstration → Discovery | How It Works, Funny Explainer, Mini Documentary, Survival Scenario | yes |
| 21 | what-if | What-If and Moral Stories | Unusual Rule → Consequences → Escalation → Twist → Payoff (What-If); Flaw or Dilemma → Choices → Consequences → Earned Lesson (Moral) | What-If Scenario, Emotional Moral Story | no (creative) |

## The 12 storytelling modes

| id | Name | What it does |
|---|---|---|
| funny-explainer | Funny Explainer | Lively, joke-driven explainer. Humour never misleads. |
| mystery-reveal | Mystery Reveal | Curiosity → evidence → investigation → reveal (or an honest remaining uncertainty). |
| mini-documentary | Mini Documentary | Straight, well-evidenced explainer with a visual arc. |
| historical-adventure | Historical Adventure | Dramatic, character-driven history with real stakes. |
| timeline-story | Timeline Story | Chronological rise of a subject across eras. |
| versus-comparison | Versus Comparison | Side-by-side comparison of two ideas, people, machines or events. |
| top-5-countdown | Top 5 Countdown | Countdown of five examples with one surprise each. |
| how-it-works | How It Works | Mechanism-first explanation of a machine, process or system. |
| myth-vs-fact | Myth vs Fact | Myth or claim first, then the verified correction — clearly shown. |
| survival-scenario | Survival Scenario | Informative and safe survival framing; never graphic or dangerous. |
| what-if-scenario | What-If Scenario | A creative unusual rule whose consequences escalate to a twist and payoff. |
| emotional-moral-story | Emotional Moral Story | Character flaw/dilemma → choice → consequence → earned lesson, shown not told. |

## Non-negotiable rules baked into the catalogue

- **What-If is preserved** as category #21 with its original modes (What-If Scenario, Emotional Moral Story). It is not one of many creative categories — it is the preserved V12.3 workflow.
- **Factual categories never end with a moral.** They earn an insight or a discovery; the audience is never asked to "learn" a lesson. Never use the Emotional Moral Story mode for a factual category — the validation rejects it.
- **Suitability is enforced**, not cosmetic: `engine.categories.validate_pair(category_id, mode_id)` returns an error message for any pair that is not suitable; the agent must offer only suitable modes.
- **No narration captions**, no narration subtitles — the video shows the story, not the voiceover.
- The user selects **category first, then mode**. They never choose a mode that is unsuitable for their category.

## Idea fields (every idea must carry all ten)

Title · Curiosity hook · Main subject · Story concept · Visual opportunities · Interesting reveal · Best duration · Category · Storytelling mode · Fact/fiction status (`Fiction`, `Based on real history/science` or `Legend/disputed`).

The fact/fiction label is required for every of the 10 ideas. Factual categories must carry a source-backed status or the label `Legend/disputed` — never claim a real-world claim is verified without a source.
