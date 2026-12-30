.PHONY: install install-no-effects effects test release uninstall

install:
	./scripts/install.sh

install-no-effects:
	./scripts/install.sh --no-effects

effects:
	./scripts/build-effects.sh --stage build/effects-stage

test:
	python3 -m unittest discover -s tests -v

release:
	./scripts/make-release.sh

uninstall:
	./scripts/uninstall.sh
