# Linked without the C runtime start files: the firmware has no static
# constructors, so crtbegin/crti brought in only code that does nothing
# (see firmware/Core/Src/no_constructors.c). Flags in build_flags do not
# reach the link, hence this script.
import os

Import("env")  # noqa: F821 (SCons)

# The map from the repository's folder, where the link runs: a full path is
# cut at its first space
build = os.path.relpath(env.subst("$BUILD_DIR"), env.subst("$PROJECT_DIR"))  # noqa: F821
env.Append(LINKFLAGS=["-nostartfiles", f"-Wl,-Map={os.path.join(build, 'firmware.map')}"])  # noqa: F821
