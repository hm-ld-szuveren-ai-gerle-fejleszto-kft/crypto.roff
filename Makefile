SHELL := /bin/bash
FONT_ROOT := $(CURDIR)/.groff-font
FONT_STAMP := $(FONT_ROOT)/.stamp
CHAPTERS := $(wildcard chapters/*.roff)
export GROFF_FONT_PATH := $(FONT_ROOT)

.PHONY: all fonts check
all: report.pdf build/font-probe.pdf

fonts: $(FONT_STAMP)

$(FONT_STAMP): scripts/install-iosevka-groff.sh
	bash scripts/install-iosevka-groff.sh
	touch $@

build/book-combined.roff: report.roff $(CHAPTERS) scripts/combine_roff.py
	mkdir -p build
	python3 scripts/combine_roff.py

report.pdf: build/book-combined.roff $(FONT_STAMP)
	groff -F "$(FONT_ROOT)" -Tpdf -Kutf8 -ms -t -P -pa4 $< > $@

build/font-probe.pdf: tests/font-probe.roff $(FONT_STAMP)
	mkdir -p build
	groff -F "$(FONT_ROOT)" -Tpdf -Kutf8 tests/font-probe.roff > $@

check: all
	python3 -m unittest discover -s tests -p 'test_*.py' -v
	bash tests/local_crypto_lab.sh
	python3 tests/validate.py
	git diff --check
