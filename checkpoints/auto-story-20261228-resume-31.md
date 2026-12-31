# Run 31 — story

Base: 8e63ccee716e32b2bfd8aa6c687fb781023af442f6724050cdef77991791d70e

Implemented: Versioned scene contract with stable character IDs, dialogue timestamps when known, camera/transition and continuity metadata; test snapshot includes av_alignment.py from quality branch as a test-only dependency, not committed here.

Local validation: python -m unittest discover -s tests -v in the relevant branch test snapshot; 5 passed. Full repository/integrated regression not run. No paid API. No main or mobile branch changes. Next: integrate and validate in the full pipeline.
