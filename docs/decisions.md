# Decisions

Facts confirmed from the Hack2skill submission page and the organiser guide ("Innodata AI Hackathon - Participant Submission Process and Guidelines"), read on 3 Dec 2026.

## Answers to the open questions in the technical doc

| Question | Answer | Source |
| --- | --- | --- |
| Does the India edition provide model credits? | The guide says model API access is kept "within event usage limits" with keys in environment variables, and the idea-deck template mentions organiser-provided Claude Code subscriptions and event model API credits. Whether credits come through OpenRouter is still open. | Guide, deck template |
| Are `anthropic/claude-haiku-5.5` and `openai/gpt-6-luna` required? | Not stated for Track 2. The guide only requires that every model and tool used is declared in the technical documentation. Keep both as our choice and declare them. | Guide |
| Is a Track 2 format checker mandatory and how many reported tasks does it expect? | Not mentioned on the form or in the guide. Still open. Keep the README headings from the technical doc and 10 reported tasks. | Form, guide |
| Team size | 1 to 4 people, solo allowed. | Guide |
| Are a deck and a video required? | Yes. The form marks "Demo Video Link" and "Upload your solution deck" (PDF, up to 5 MB) as required. | Form |

## Other facts that change the plan

- The form deadline is 06/12/2026 11:55 PM IST, not 11:59 PM. Submit by 8 PM IST on 6 Dec.
- The challenge dropdown offers "Coding Task Factory" and "Visual Task Factory". Pick "Visual Task Factory".
- The form text about Harbor 0.25.x and the pallets, zod and jsoncpp repositories describes Track 1. The guide describes Track 2 as "select your own image family and define a visual problem with practical impact". The public event page (Challenge 02, Visual Task Factory) asks for a pipeline that generates synthetic images and visual questions, verified answers, and a framework that shows where multimodal AI succeeds or struggles. It names no repository or Harbor requirement, so those rules do not apply to Pointbreak. The form text is shown above the Challenges dropdown for every track, so a written confirmation from the organisers is still worth getting.
- The guide asks both tracks for five deliverables: runnable source with setup instructions, sample outputs, validation evidence (test logs, execution metrics, failure cases, documented manual fixes), a technical explanation (design decisions, assumptions, reused components, model choices, variation strategy) and a walkthrough video. Mutation testing is "strongly recommended".
- Judges run submissions in a standard Docker environment, and automated reliability beats manual corrections.
- The public event page lists the official weighted criteria: Working Implementation 25%, Accuracy and Validation 25%, Meaningful Variation 20%, Originality and Engineering 15%, Practical Impact and Clarity 15%. These match the rubric in the technical doc. The guide's three unweighted criteria (Implementation and Repeatability, Validity and Validation Evidence, Task Quality and Novelty) are the same themes and are the Track 1 emphasis. Target both.
- Finalists present live on 20 Dec 2026.
- The idea-deck template is an 11-slide Google Slides file, linked from the form as "Click here to download template".
