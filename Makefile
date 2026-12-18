.PHONY: check demo
RUN = uv run --locked

demo:
	$(RUN) python -m account_types verify
	$(RUN) python -m account_types predict erc-8499/mldsa65-v1 --vector 0 --trace
	$(RUN) python -m account_types example winterlock --vector 0 --trace

check:
	$(RUN) ruff check .
	$(RUN) ruff format --check .
	$(RUN) python -m account_types verify
	$(RUN) pytest -q

.PHONY: benchmark
benchmark:
	@$(RUN) python -m experiments.benchmark
