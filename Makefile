# Native block translation against the pinned checkout; see docs/NOTES.md.
GAME ?= astal
SR ?= third_party/eval/satrecomp
DISC ?= versions/Astal (USA) (3S)/Astal (USA) (3S).cue
# Joining blocks changes the state sampled at frame boundaries on Astal.
# Keep every translated block separate until that optimization is proven equivalent.
RECOMP_ARGS := --max-function-blocks 1
include $(SR)/build.mk

# Test commands must never open a window or play sound on the owner's desktop.
RUN_ARGS += --headless --mute --video software --frames $(FRAMES)

.PHONY: coverage
coverage: port
	python3 tools/check_coverage.py --disc "$(DISC)" --frames $(FRAMES) \
	    --movie "$(if $(MOVIE),$(MOVIE),games/astal/movies/boot.txt)"
