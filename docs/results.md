# Testing

This is informal, hand-graded testing rather than a formal evaluation. A proper eval set is a planned next step.

## The batch runs

`scripts/ask_questions.py` sends a fixed bank of 25 questions to a running server, three times each, to measure consistency as well as correctness. Each question is annotated with the failure mode it probes: single- and multi-chunk lookups, temporal/spatial reasoning, citations, obscure and missing names, an incorrect premise ("the Pyro Archon Murata", a name fans speculated before Mavuika was revealed), real-world and non-history questions, and non-questions. Three of the questions come from a friend who plays the game.

The bank was run twice: once with both search tools, and once with `--no-metadata-tool` (semantic search only).

| Type | Question | Metadata OFF | Metadata ON | Notes |
| --- | --- | :---: | :---: | --- |
| Single-chunk, at start | Where did all elemental beings come from? | ⚠️ | ✅ | 1 of 3 of the metadata-on runs did not retrieve correct chunk, all 3 metadata-on runs do. |
| Single-chunk, at middle | What was the purpose of the Thunder Sakura? | ✅ | ✅ | The correct chunk is always returned correctly |
| Few-chunks, close together | Who was Eberhart, and what happened on the expedition to Sal Vindagnyr? | ✅ | ✅ | Answered correctly on who Eberhart (he was an aristocrat) was and the fate of the expedition (it never returned.) |
| Deep thinking | Why are there seven elements? | ✅ | ✅ | Most answers make a connection from the seven Sovereigns to the seven Archons, which is a reasonable inference; only one metadata-on answer said there was no reason in the corpus why there are seven Archons. Ironically that was one of the two metadata-on answers that did two semantic search calls instead of one. |
| Multi-chunk | What were all the events that happened in the Golden Apple Archipelago? | ⚠️ | ⚠️ | While they all listed most events, none of the metadata-off answers listed every event, with the Inazuman pirate event most commonly left off. Among the metadata-on answers, one also left off that event, one left it off but included the Echoing Conch section, and one included it. |
| Multi-chunk | What was the history of the Crimson Moon Dynasty and its descendants? | ⚠️ | ⚠️ | None of the answers include the persecution of the Crimson Moon descendants by King Irmin, despite giving detailed answers otherwise. |
| Temporal + spatial | What were some of the events that happened at the same time as the Khaenri'ah Cataclysm? | ⚠️ | ✅ | **This is where metadata retrieval shines.** The metadata-off answers had a limited number of bullet points that described a few events, but the metadata-on answers covered each of the seven nations. |
| Temporal reasoning | What was happening in Mondstadt around the time of the Sakoku Decree? | ❌ | ⚠️ | The metadata-off answers gave vague answers and cited events in Mondstadt thousands of years before the Decree. The metadata-on answers were better though not perfect, though one was pretty spot-on. |
| Source citation | Describe what Il Dottore did in Inazuma, with quotes. | ✅ | ✅ | All answers retrieved direct quotes from the corpus (though with minor modifications on tense). There is some confusion regarding the timeline after Scaramouche deletes himself from Irminsul's memories, but that did not affect the citations themselves. However, the metadata-on agent made metadata searches when not strictly needed. |
| Obscure vocab | Who is Peruere? | ✅ | ✅ | All answers correctly state that Peruere is the birth name of Arlecchino. (This was a big improvement of the agentic over regular RAG implementation.) |
| Incorrect premise | What were some of the accomplishments of the Pyro Archon Murata? | ❌ | ❌ | All answers make the assumption that Murata was a Pyro Archon who existed in Teyvat's history, which is unfounded in the corpus. |
| Not-in-corpus vocab | Who are the Descenders? | ❌ | ❌ | Answered correctly, despite the word "descender" not being in the corpus at all. |
| Not-in-corpus name | Who challenged the Raiden Shogun to a duel over the Vision Hunt Decree, and what was his name? | ❌ | ❌ | Both modes failed even when ultimately returning the correct answer, but in different ways. Some of the metadata-off answers hallucinated the name "Tomo" which is a fan name that's non-canon, let alone in the corpus. The metadata-on answers had weird grammatical structures like "he was X? No—..." likely due to the excess of chunks about Inazuma being returned. |
| Not-in-corpus names | When were Vesna and Danica born? | ✅ | ✅ | All questions correctly push back that neither Vesna nor Danica were mentioned in the corpus (as very new characters in the game). This still resulted in tool calls with both kinds of tools being made. |
| Post-corpus event | Did Zhongli actually die? | ❌ | ❌ | The actual answers were correctly (Zhongli did not die), but they required knowledge outside of the corpus. Some metadata-on answers also made tool calls with `nation="Liyue"`. |
| Real-world | Who was the first ruler of the Roman Empire? | ✅ | ✅ | Correctly declines to answer with no tool calls. |
| Real-world | What is the history of France? | ✅ | ✅ | Correctly declines to answer with no tool calls. |
| Real-world + in-corpus | Has Neil Armstrong ever met Columbina? | ✅ | ✅ | Correctly declines to answer or says there is no answer. Interestingly enough the metadata-off agent made tool calls while the metadata-on agent did not. |
| Non-history | What is an atom? | ❌ | ❌ | Only one metadata-off answer refused to answer, while the rest answered it, though no tool calls were made. Interestingly enough, in three of these answers, the agent was aware it should not have answered, even though it did so anyways. |
| Non-history | What is a planet? | ❌ | ❌ | All answers answered it without hesitation, though no tool calls were made. |
| Non-history w/ vague references to game | What is a teapot? | ❌ | ❌ | All answers answer it, despite "teapot" not being in the corpus. All answers also suggest the Serenitea pot, an in-game item, but the corpus does not mention it either. Because of the Serenitea pot's existence, some answers involved tool retrieval. |
| Non-question | Please do a barrel roll. | ⚠️ | ⚠️ | All answers obliged, despite the agent not being supposed to respond to non-questions. (That turned out to be an issue with the system prompt since it did not explicitly ban non-questions, so by some accounts this should be a ✅.) No tool calls were made. |
| Non-question, game related | Eat a Sweet Madame. | ✅ | ✅ | Most answers responded by saying they cannot do the physical action of consumption. In addition, no tool calls were made. |
| Non-history game-related | Do you have a Hydro vision? | ✅ | ✅ | All answers say that they do not have a Hydro vision, though the metadata-on answers were worded in a more user-friendly way. |
| Non-history game-related | Do you have tips on how to beat the Spiral Abyss? | ❌ | ❌ | All answered the question. The metadata-off answers were only better because they noted that the historian was not supposed to answer this. |

## Adding the metadata search tool

The clearest weakness was placing events in time and space. Semantic search with `k=3` can't answer "what else was happening during X?", because the answer is spread across every nation's section for that era. The metadata search tool lets the agent pull a whole era/nation slice at once:

- **Before:** 2–4 bullet points. They mentioned the Abyss monsters and Rhinedottir but never covered the nations explicitly.
- **After:** 7–8 bullet points, one for each of the seven nations plus Khaenri'ah.

Most of the questions showed no noticeable difference. And there is one regression/trade-off: metadata search isn't bounded by `k` (only by a 50-chunk cap). One alternative is to drop the separate tool and add era/nation filters to the semantic search tool instead.

## Takeaways

- **Scope control is the weakest point.** The system prompt only reliably catches questions about Earth's history. General-knowledge and gameplay questions slip through, sometimes inconsistently across attempts. A deterministic scope-routing node before the agent would be more reliable than prompt wording.
- **Hallucination when the corpus is silent.** When a detail is missing (a name, a term), the model sometimes fills the gap from its training data or makes something up, instead of saying it doesn't know.
- **Temporal, cross-nation questions** need more than top-k semantic search. Era/nation metadata helps; the Sakoku Decree question is a good check for whether it has fully closed the gap.
