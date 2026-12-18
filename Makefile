.PHONY: check demo
RUN = uv run --locked

demo:
	$(RUN) python -m account_types list
	$(RUN) python -m account_types path erc-8499/lean-v1-hybrid 0
	$(RUN) python -m account_types verify
	$(RUN) python -m account_types predict erc-8499/lean-v1-hybrid --vector 0 --trace
	$(RUN) python -m account_types example winterlock --vector 0 --trace

check:
	$(RUN) ruff check .
	$(RUN) ruff format --check .
	$(RUN) python -m account_types verify
	$(RUN) pytest -q
