# Interpreter bring-up against the pinned evaluation checkout; see docs/NOTES.md.
GAME ?= astal
SR ?= third_party/eval/satrecomp
include $(SR)/build.mk
