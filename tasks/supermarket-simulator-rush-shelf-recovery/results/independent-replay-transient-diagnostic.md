# Independent replay event diagnostics

The first additional LEAP seed0 replay (run 53313284288) physically produced the expected four native outcomes and scores, including winning day completion at 700.248 s. Full Python dictionary equality was too stringent for intermediate contact-dependent events: the winning terminal event was identical but a diagnostic entry differed. A second separately launched replay (run 53314292477, job 165108247008) again produced all four expected seed0 outcomes and the same terminal time. Its comparison reported the specific transient grip/contact-lost count variation:

- additional contact and contact-lost pairs for SKU2 (2), SKU0 (1), SKU3 (1), SKU5 (1);
- fewer contact and contact-lost pairs for SKU1 (2), SKU4 (1).

Those are native friction-contact transitions observed by the original rule monitor, not scored stock/scan/payment/day events. No score, completion or starting-state threshold changed. They are retained as genuine diagnostic variation, not labelled as exact full-event-dictionary reproduction. The final independent repeated-seed comparison uses exact start, score, completion and non-transient game-event signature, and compares game-event timings within no more than one 48ms recording sample. Actual per-condition transient count differences are recorded wherever observed. All primary 48 official winner raw trajectories independently attest true held optical scan, actual matching pack support, native contact and day closure. 
