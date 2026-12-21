# Relational checkpoint: queries and plans

Enock Katenda  
Student number: 800775240

I am working on WANAR Practice, a study app for caregiver training. The schema is in the companion file schema.sql. It was dumped from PostgreSQL 16 with pg_dump --schema-only. I ran ANALYZE first, then EXPLAIN (ANALYZE, BUFFERS) on the data I have right now: 2 learners, 11 modules, 22 progress rows, 3 documents, 506 chunks, 5 chat sessions, and 34 messages.

The three queries below are ones the app really runs. I picked them because they show a small table, the biggest table, and a join across chat.

## Query 1. A learner's study path

When someone opens their study path, the app loads that person's module progress and joins it to the module title and order.

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT m."order", m.title, p.status, p.started_at
FROM accounts_learnermoduleprogress p
JOIN accounts_learningmodule m ON m.id = p.module_id
WHERE p.learner_id = 1
ORDER BY m."order";
```

```text
Sort  (cost=4.75..4.78 rows=11 width=52) (actual time=0.026..0.028 rows=11 loops=1)
  Sort Key: m."order"
  Sort Method: quicksort  Memory: 25kB
  Buffers: shared hit=4
  ->  Hash Join  (cost=1.41..4.56 rows=11 width=52) (actual time=0.015..0.021 rows=11 loops=1)
        Hash Cond: (m.id = p.module_id)
        Buffers: shared hit=4
        ->  Seq Scan on accounts_learningmodule m  (cost=0.00..3.11 rows=11 width=41) (actual time=0.004..0.007 rows=11 loops=1)
              Buffers: shared hit=3
        ->  Hash  (cost=1.27..1.27 rows=11 width=27) (actual time=0.008..0.008 rows=11 loops=1)
              Buckets: 1024  Batches: 1  Memory Usage: 9kB
              Buffers: shared hit=1
              ->  Seq Scan on accounts_learnermoduleprogress p  (cost=0.00..1.27 rows=11 width=27) (actual time=0.002..0.005 rows=11 loops=1)
                    Filter: (learner_id = 1)
                    Rows Removed by Filter: 11
                    Buffers: shared hit=1
Planning Time: 0.393 ms
Execution Time: 0.052 ms
```

Postgres sequential-scanned the progress table and dropped 11 of the 22 rows because they belong to the other learner. The whole table is one buffer (shared hit=1), so an index lookup would not save any reads. Django already built an index on learner_id (accounts_learnermoduleprogress_learner_id_d090ad8f) and a unique index on (learner_id, module_id). I would keep those for when there are more users, but they are not helping at this size. The sort on order is just a quicksort of 11 rows in memory. There is already a unique index on order, and I would not add another one for this query. The planner guessed 11 rows and that is exactly what came back. Total time was 0.052 ms.

## Query 2. Chunks of one textbook, in order

This is the query I care about most. rag_chunk is the big table (506 rows). The app needs the chunks for one book, in reading order, for example after the user picks Fundamentals.

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT c.id, c.page_start, c.page_end, c.section_title, c.chunk_index
FROM rag_chunk c
JOIN rag_document d ON d.id = c.document_id
WHERE d.source_type = 'fundamentals'
ORDER BY c.chunk_index;
```

```text
Sort  (cost=29.01..29.43 rows=169 width=23) (actual time=0.181..0.195 rows=289 loops=1)
  Sort Key: c.chunk_index
  Sort Method: quicksort  Memory: 39kB
  Buffers: shared hit=26
  ->  Nested Loop  (cost=0.15..22.75 rows=169 width=23) (actual time=0.014..0.120 rows=289 loops=1)
        Buffers: shared hit=26
        ->  Seq Scan on rag_document d  (cost=0.00..1.04 rows=1 width=8) (actual time=0.003..0.004 rows=1 loops=1)
              Filter: ((source_type)::text = 'fundamentals'::text)
              Rows Removed by Filter: 2
              Buffers: shared hit=1
        ->  Index Scan using rag_chunk_document_id_3528cce3 on rag_chunk c  (cost=0.15..20.02 rows=169 width=31) (actual time=0.008..0.072 rows=289 loops=1)
              Index Cond: (document_id = d.id)
              Buffers: shared hit=25
Planning Time: 0.197 ms
Execution Time: 0.218 ms
```

rag_document only has 3 rows, so the sequential scan that throws away 2 of them is fine. I would not index source_type. There are only three values and the table fits on one page.

The useful part is the index scan on rag_chunk_document_id_3528cce3. That is the foreign-key index on document_id, and it pulled the 289 Fundamentals chunks. I also have unique_chunk_per_document on (document_id, chunk_index). Postgres did not use that index. It used the single-column document_id index and then sorted chunk_index in memory (quicksort, 39kB). The unique index could have returned those rows already ordered by chunk_index, which would skip the Sort. At 289 rows the sort is only a small part of 0.218 ms, so I am not adding another index for it. The document_id index is a bit redundant because document_id is already the first column of the unique index. I would still keep the unique index, because it stops two chunks in the same book from getting the same chunk_index. I might drop the extra document_id index later if inserts got slower, but not now.

One thing I noticed is the estimate. The planner expected about 169 rows and got 289. That is because Fundamentals is bigger than the other two books (289 of 506 chunks), and the stats kind of assume an even split. The plan did not change because of that.

## Query 3. One learner's chat history

This loads the messages for the logged-in learner, across their sessions, oldest first.

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT s.id AS session_id, s.title, m.id AS message_id, m.role, m.created_at
FROM rag_chatsession s
JOIN rag_chatmessage m ON m.session_id = s.id
WHERE s.learner_id = 1
ORDER BY m.created_at;
```

```text
Sort  (cost=4.68..4.70 rows=7 width=61) (actual time=0.029..0.030 rows=2 loops=1)
  Sort Key: m.created_at
  Sort Method: quicksort  Memory: 25kB
  Buffers: shared hit=4
  ->  Hash Join  (cost=1.07..4.58 rows=7 width=61) (actual time=0.015..0.026 rows=2 loops=1)
        Hash Cond: (m.session_id = s.id)
        Buffers: shared hit=4
        ->  Seq Scan on rag_chatmessage m  (cost=0.00..3.34 rows=34 width=31) (actual time=0.004..0.008 rows=34 loops=1)
              Buffers: shared hit=3
        ->  Hash  (cost=1.06..1.06 rows=1 width=38) (actual time=0.004..0.005 rows=1 loops=1)
              Buckets: 1024  Batches: 1  Memory Usage: 9kB
              Buffers: shared hit=1
              ->  Seq Scan on rag_chatsession s  (cost=0.00..1.06 rows=1 width=38) (actual time=0.002..0.003 rows=1 loops=1)
                    Filter: (learner_id = 1)
                    Rows Removed by Filter: 4
                    Buffers: shared hit=1
Planning Time: 0.478 ms
Execution Time: 0.045 ms
```

There is already an index on rag_chatsession.learner_id and one on rag_chatmessage.session_id. Postgres ignored both. It scanned all 5 sessions (and filtered out 4) and all 34 messages, then hash-joined them. Learner 1 only has 2 messages. Sessions fit on 1 page and messages fit on 3, so the indexes would not have reduced I/O. The final sort is 2 rows.

I would not index created_at by itself. The query is not "recent messages for everyone." It is "this learner's sessions, then those messages in time order." If this table got large, the index I would want is (session_id, created_at). That matches the join and the ORDER BY, and it could replace the sequential scan of rag_chatmessage and the Sort. The planner guessed 7 rows and got 2. With only 5 sessions, that average is pretty rough, and it does not matter yet. This query finished in 0.045 ms.

## Use of generative AI

I used Cursor, a generative AI coding assistant, to help write this checkpoint and to help run the EXPLAIN ANALYZE queries. I checked the plans and the row counts against PostgreSQL. I am responsible for the explanations in this report.

Cursor. (2026). Cursor: AI coding assistant. https://cursor.com
