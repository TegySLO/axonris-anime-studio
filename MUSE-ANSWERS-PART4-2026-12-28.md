# D5 closed -- commit bb5dba3

Muse's D5 ("Will `pipeline.py` reconciliation into the shared repo land, and
which tree is source of truth until then?") is done.

`validate_director_prompt` was already present and tested in this repo's
`shot_spec.py`, but `pipeline.py`'s `preflight_check_shot_list` never called
it for director-format prompts -- exactly the same wiring gap as the
7-slot-prompt fix from the previous round. Fixed with a ported regression
test (`test_director_prompt_one_shot_sheet_contradiction_is_reported`),
watched RED, then GREEN.

While porting it, found this repo's `validate_director_prompt` was also
missing the ONE-SHOT/REFERENCE-SHEET self-contradiction check present in
the local tree (the actual defect the new test exercises) -- ported that
too. Full suite: 353/353 passed.

D1 (a real dialogue-bearing LLM run proving emotion+channel survive
end-to-end) remains open -- unchanged from PART3.
