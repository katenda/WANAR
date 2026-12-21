# Measured output

Enock Katenda  
Student number: 800775240

These are the measured results for the Commented Code and Output submission. Commands are in the README.

## Corpus after ingest

| Book | Pages | Chunks |
|------|------:|-------:|
| Fundamentals of Caregiving, 3rd edition | 440 | 289 |
| Mental Health Level 1 | 116 | 114 |
| Dementia Level 1 | 104 | 103 |
| Total | 660 | 506 |

Mean characters per token across the 506 chunks: 4.4365. The length/4 heuristic overestimates token count on this text.

## Retrieval evaluation

Command: `python manage.py run_eval`

| Source | Passed | Questions |
|--------|-------:|----------:|
| Fundamentals | 14 | 14 |
| Mental Health Level 1 | 7 | 7 |
| Dementia Level 1 | 3 | 3 |
| Outside the corpus | 3 | 3 |
| All | 27 | 27 |

The target was 80 percent. The measured pass rate was 100 percent. A curriculum question passes when a retrieved chunk overlaps the labeled page range. An outside question passes when retrieval returns no grounded hit. Some page labels are wide.

## Known-answer ceiling

Five questions, default k = 8.

| Measure | Result |
|---------|--------|
| Answer phrase present in the prompt | 4 / 5 (80%) |
| Model answer repeated the gold phrase | 3 / 5 (60%) |
| Missed phrase | depression signs: "Loss of interest and pleasure in activities" |

## Prompt cost by k

Person-centered-care prompt. Model window: 128,000 tokens. Ceiling uses the same five questions.

| k | Prompt tokens | Share of window | Ceiling |
|--:|--------------:|----------------:|--------:|
| 1 | 1,209 | 0.94% | 60% |
| 3 | 2,467 | 1.93% | 80% |
| 5 | 3,758 | 2.94% | 80% |
| 10 | 7,873 | 6.15% | 80% |
| 20 | 16,823 | 13.14% | 80% |

The ceiling stops improving at k = 3 for these five questions.

Context format for the same five chunks: numbered text 3,616 tokens, compact JSON 3,863, pretty JSON 3,981. The application uses numbered text.

Citation check: 5 of 5 answers cited a chunk row whose text contained the support terms.

## Concept graph

Command: `python manage.py build_concept_graph`

| Measure | Result |
|---------|-------:|
| Concepts | 17 |
| Mention edges | 955 |
| Related-to edges with co-occurrence at least 3 | 66 |
| Concepts mentioned in more than one book | 14 |
| Chunks mentioning both dementia and communication | 64 |
| Strongest co-occurrence | depression with anxiety, 69 chunks |

Keyword edges are noisy. Common words such as communication and bathing inflate some matches.

## Relational plans

On the PostgreSQL copy of the application schema:

- Study path for one learner: sequential scan, 0.052 ms. The progress table had 22 rows.
- Fundamentals chunks in order: index scan on document_id, 289 rows, 0.218 ms.
- Chat history for one learner: sequential scans of 5 sessions and 34 messages, 0.045 ms.

## Use of generative AI

I used Cursor, a generative AI coding assistant, to help prepare this write-up and to help run the measurement commands. I checked the numbers against the command output and the saved citation results. I am responsible for the results reported here.

Cursor. (2026). Cursor: AI coding assistant. https://cursor.com
