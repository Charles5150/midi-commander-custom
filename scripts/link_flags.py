# Linked without the C runtime start files: the firmware has no static
# constructors, so crtbegin/crti brought in only code that does nothing
# (see firmware/Core/Src/no_constructors.c). Flags in build_flags do not
# reach the link, hence this script.
Import("env")  # noqa: F821 (SCons)

env.Append(LINKFLAGS=["-nostartfiles"])  # noqa: F821
