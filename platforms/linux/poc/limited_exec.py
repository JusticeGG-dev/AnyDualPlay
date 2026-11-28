# SPDX-License-Identifier: Apache-2.0
"""Apply inherited per-process limits before exec; not a hostile-code sandbox."""
import os
import resource
import sys

memory_mib = int(sys.argv[1])
resource.setrlimit(resource.RLIMIT_AS, (memory_mib * 1024**2,) * 2)
resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
resource.setrlimit(resource.RLIMIT_NOFILE, (128, 128))
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
os.execvp(sys.argv[2], sys.argv[2:])
