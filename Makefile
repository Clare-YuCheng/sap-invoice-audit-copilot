.PHONY: install run test eval demo clean

install:
	python3 -m pip install -r requirements.txt

run:
	streamlit run app/streamlit_app.py

test:
	python3 -m unittest discover -s tests -v

eval:
	python3 eval/evaluate.py

demo:
	python3 -c "from src.pipeline import load_invoices, audit_invoice; invs=load_invoices('data/sample_invoices.json'); r=audit_invoice(invs[7], invs); print(r.risk_level, [a.code for a in r.anomalies]); print(r.summary)"

clean:
	find . -type f -name '*.pyc' -delete
	find . -type d -name __pycache__ -empty -delete
