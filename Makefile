test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara818 demo

serve:
	./bin/ara818 serve

grafico:
	./bin/ara818 grafico

assets:
	python3 tools/make_assets.py

check: test demo grafico
	diff assets/grafico.svg assets/grafico.svg

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
