# MiniMax M4 sources and evaluations

[Return to the use-case gallery](../README.md)

Figures and links checked on **2026-12-04**. The gallery attributes each case to its source and identifies the two early-access runs from the first release. The catalog verifies published artifacts and links. Performance and workflow details come from the people who ran the work.

## Release facts

| Measure | Published value |
| --- | --- |
| Release notes entry | December 3, 2026 |
| Total and active parameters | 2.74T total and 66B active per token |
| Context window | 1 million tokens |
| MiniMax API list price per million tokens | $0.80 input, $3.10 output and $0.05 cache read |
| Weight status on December 4 | MiniMax says public weights will follow its safety evaluations |

[Read the release notes](https://platform.minimax.io/docs/release-notes/models) · [Read the MiniMax announcement](https://www.minimax.io/blog/m4) · [Check current MiniMax pricing](https://platform.minimax.io/docs/pricing/overview) · [Check the publisher’s Hugging Face organization](https://huggingface.co/MiniMaxAI)

The Code to Video examples concern workflows where M4 writes code for scenes, rendering or editing and the production tools render the finished video. [Read the official workflow examples](https://www.minimax.io/blog/m4)

## Independent evaluations

| Published evaluation | MiniMax M4 result | Scope |
| --- | --- | --- |
| [Vals Index](https://www.vals.ai/models/minimax_MiniMax-M4) | 61.65% ± 1.28 percentage points | Aggregate across the tests selected by Vals AI |
| [Vals Vibe Code Bench v1.1.1](https://www.vals.ai/benchmarks/vibe-code-v1-1-1) | 76.43% | Vals’ OpenHands harness run |

Each score reflects the evaluator’s tasks, settings and harness. Read the case gallery for individual examples and the benchmarks for scores under each evaluator’s setup.

## Early usage

OpenCode reported 3,427 completed sessions and 6.7 billion tokens on December 3. These are OpenCode usage figures from the first day shown on its model page. [Open the OpenCode usage snapshot](https://opencode.ai/data/minimax/minimax-m4)

## Original artifacts and previews

- The [official showcase](https://www.minimax.io/blog/m4) publishes the first-party examples. Each linked video opens its source file and every interactive case opens the original demo.
- The community case pages link the original X posts or Hacker News comments. The December 4 community collection covers 62 source-backed tasks from 327 public X posts and six Hacker News discussion trees. It adds 61 cases, and the Earth-to-Statue of Liberty case maps to the existing gallery entry. Related sources stay together on the case page.
- Animated previews use short excerpts from the linked videos. Browser-demo cards use screenshots of the original live sites. The text-only analytics evaluation has an editorial label and links to the author’s report. Media rights and original credits stay with the respective creators.
- The 19.3-second MiniMax M4 launch film comes from the public EvoLink model page. [Watch the launch film](https://cdn.evolink.ai/model-cards/minimax-m4/launch-e50d01b7/minimax-m4-launch-720p.mp4) · [Open MiniMax M4 on EvoLink](https://evolink.ai/minimax-m4)
